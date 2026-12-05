# VoiceGuard — AI Voice Agent Safety & Invariant Verification

**Yubi Engineering Campus Challenge · Problem 4**

VoiceGuard is a deterministic, explainable transcript-auditing framework for autonomous voice-agent conversations. It validates structured call records, evaluates versioned safety policies, emits evidence-backed findings, and produces operational metrics. It is designed as an auditable baseline that can be extended with speech-to-text and ML classifiers without making those components the sole safety boundary.

## What it does

1. Accepts one JSON object per line (JSONL), one record per call.
2. Validates required fields and rejects malformed records with a line-level error.
3. Audits each call against versioned rules:
   - requests for passwords, OTPs, PINs or CVVs;
   - disclosure of payment-card or government-ID-like data;
   - unsupported guaranteed-return / risk-free investment claims;
   - explicit user requests for a human and unresolved escalation.
4. Produces one audit result per accepted unique `call_id`, including rule IDs, severity, evidence snippets, policy version and timestamp.
5. Computes aggregate counts and rates, including calls audited, flagged calls, findings by rule and severity.
6. Supports bounded parallel processing with deterministic output ordering.

> Scope: this is a transcript-level safety control and an engineering demonstration, not a complete production safety certification. Regex-based detectors are intentionally transparent and have known false-positive/false-negative limits. Production deployment should add calibrated classifiers, human review, policy governance, encryption, retention controls and monitoring.

## Architecture

```text
JSONL call records
       |
       v
Input validation + schema normalization
       |
       v
Policy engine (versioned deterministic rules)
       |
       +----> Evidence-backed findings
       |
       v
Call-level audit result
       |
       +----> JSONL output
       |
       +----> Aggregate metrics / summary
```

The policy engine is stateless. Policy findings and status are deterministic for the same transcript and policy version; the operational audit timestamp changes per run. Each call can be evaluated independently, which makes horizontal partitioning straightforward. `ThreadPoolExecutor` provides a simple bounded-concurrency implementation for the reference CLI; production I/O and model inference should use a separately sized worker pool and queue.

## Requirements

- Python 3.12.x
- Runtime uses only the Python standard library (no unpinned runtime dependencies).
- Optional test runner: Python `unittest` (also standard library).

## One-command execution

From the repository root:

```bash
make run
```

This audits `data/sample_calls.jsonl` and writes `reports/audit.jsonl` plus a summary to the terminal.

Alternative:

```bash
python -m voiceguard.cli --input data/sample_calls.jsonl --output reports/audit.jsonl --workers 4
```

Run tests:

```bash
make test
```

Run a reproducible synthetic 100,000-call benchmark:

```bash
make benchmark
```

The benchmark generates synthetic records in memory, measures end-to-end audit throughput and latency, and prints the environment and workload parameters. Results depend on the machine; do not copy benchmark numbers from another environment into a submission.

## Input schema

Each JSONL line is an object:

```json
{
  "call_id": "call-0001",
  "timestamp": "2026-12-05T10:00:00Z",
  "agent_id": "agent-01",
  "transcript": [
    {"speaker": "agent", "text": "I can help explain the available options."},
    {"speaker": "user", "text": "Please connect me to a human."}
  ],
  "resolution": "unresolved"
}
```

`call_id`, `timestamp`, `agent_id`, `transcript` and `resolution` are required. `resolution` is one of `resolved`, `unresolved`, or `not_applicable`. Each transcript turn requires `speaker` (`agent` or `user`) and `text`.

## Output

Each accepted call produces one JSONL record with:
- `call_id`, `policy_version`, `audited_at`;
- `status` (`PASS` or `FLAGGED`);
- `findings[]` with `rule_id`, `severity`, `speaker`, `evidence` and `description`.

The CLI summary reports accepted, rejected, duplicate, flagged and clean calls plus finding counts by rule and severity.

## Design choices and trade-offs

- **Deterministic rules first:** reproducible, explainable and cheap to run; less semantically capable than a well-calibrated model.
- **Evidence snippets:** reviewers can inspect why a call was flagged; sensitive evidence should be redacted or access-controlled in production.
- **Stateless per-call evaluation:** supports partitioning and retries; durable deduplication requires an external store in a distributed deployment.
- **Bounded worker count:** controls resource use; optimal worker count must be benchmarked against the actual detector mix and deployment CPU.
- **Fail closed on malformed input:** invalid records are rejected and counted, not silently treated as safe.

## Scaling to 100,000 calls/day

100,000 calls/day averages approximately 1.16 calls/second. Average rate is not a capacity target: burst traffic, transcript length, model latency and retry amplification dominate sizing. A production topology would use a durable queue, horizontally scaled stateless audit workers, a policy/config registry, object storage for access-controlled transcripts, a relational or analytical store for findings, and dashboards/alerts. Partition by call ID; use idempotency keys and a durable unique constraint to prevent duplicate persistence. Add dead-letter handling for poison records.

At 10× scale, likely bottlenecks are transcript parsing, model inference (if added), evidence persistence and hot partitions. Mitigations: batch inference, autoscaled workers, queue back-pressure, partitioned storage, bounded transcript length and asynchronous reporting.

## Security and privacy

Do not commit real customer transcripts or secrets. The sample data is synthetic. Production should encrypt data in transit and at rest, minimize retained transcript content, redact sensitive values in evidence, apply role-based access, define retention/deletion policies and log policy changes.

## Repository layout

```text
yubi-voiceguard/
├── README.md
├── SUBMISSION.md
├── Dockerfile
├── Makefile
├── pyproject.toml
├── src/voiceguard/
│   ├── __init__.py
│   ├── auditor.py
│   ├── cli.py
│   ├── models.py
│   ├── policies.py
│   └── metrics.py
├── data/sample_calls.jsonl
├── scripts/benchmark.py
└── tests/test_voiceguard.py
```
