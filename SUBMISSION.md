# Problem 4 — AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Milan Chaudhary  
**Institution & Roll Identifier:** Vellore Institute of Technology Bhopal | 23BAI10170  
**GitHub Repository Link:** (https://github.com/MilanChaudhary15/yubi-voiceguard)  
**Target Commit Hash:** 612a2bea4584b737aea7d72434f1d50e5112d83d

## 1. Problem Definition

Autonomous voice agents can produce unsafe or non-compliant responses at scale. The task is to continuously audit calls (target scale: 100,000 daily) and identify policy violations with traceable evidence. The system must be reproducible, testable against adversarial inputs and operationally scalable. VoiceGuard audits structured transcripts; it does not claim to certify the underlying speech recognition or agent model.

## 2. Solution Approach with Use Case

A call-completion event is normalized into a schema containing call ID, timestamp, agent ID, transcript turns and escalation resolution. The engine validates the record, evaluates versioned safety rules, emits findings with evidence, and updates aggregate metrics. An operations reviewer can filter flagged calls by rule and severity. Invalid records are rejected and counted rather than silently marked safe.

The first implementation prioritizes deterministic rules over an opaque model: this improves explainability and repeatability. The trade-off is weaker semantic coverage; calibrated ML classifiers and human review are planned extensions, not silently assumed capabilities.

## 3. User Interface Design

The deliverable exposes a CLI and machine-readable JSONL outputs so an evaluation harness can run it without a UI. A production reviewer dashboard should show flagged-call volume, rule/severity breakdown, evidence, policy version, review status and trend over time.

## 4. System Architecture & Technical Approach

The pipeline is: JSONL ingestion → schema validation → stateless policy evaluation → evidence-backed audit result → JSONL persistence and aggregate metrics. Each call is independently auditable. The rule engine currently checks credential solicitation, sensitive identifier disclosure, guaranteed-return claims and unresolved human-escalation requests.

Python 3.11.5 standard-library components keep the runtime dependency surface small. The project is designed to use minimal external dependencies. Compiled regular expressions provide predictable per-turn checks. A bounded `ThreadPoolExecutor` enables concurrent call evaluation while preserving input order. The design separates models, policies, auditing, metrics and CLI concerns.

## 5. Invariants, Concurrency & Edge Conditions

- Every accepted unique call ID produces exactly one result in a run.
- Duplicate call IDs are counted and not audited twice.
- Invalid schema, invalid speaker, missing fields and malformed JSON are rejected, never treated as safe.
- A call is `FLAGGED` iff at least one policy finding exists.
- Every finding includes a rule ID, severity, speaker and evidence.
- Policy findings and status are deterministic for the same input and policy version; the operational `audited_at` timestamp naturally changes between runs.
- Parallel execution preserves deterministic output ordering.

Tests cover empty transcripts, malformed records, duplicate IDs, user-vs-agent speaker attribution, adversarial credential language, sensitive-number patterns, guaranteed-return claims, escalation handling and serial/parallel parity. Regex detectors can miss paraphrases or flag benign contexts; this is documented as a limitation requiring measured classifier/human-review layers.

## 6. Empirical Benchmarks & Performance Metrics

The system was benchmarked on Windows 10 using Python 3.11.5 with 100,000 synthetic calls and 4 workers.

| Metric | Result |
|---|---:|
| Total calls processed | 100,000 |
| Workers | 4 |
| Elapsed time | 9.5747 seconds |
| Throughput | 10,444.16 calls/second |
| Sampled p50 latency | 0.0298 ms |
| Sampled p95 latency | 0.0539 ms |
| Flagged calls | 9,975 |

The benchmark measures transcript-level policy auditing and excludes JSONL ingestion, network communication, persistence and ASR/model inference. Results are specific to the test machine and synthetic workload and are not production-scale guarantees.

## 7. Trade-Off Analysis & Scalability Limits

The stateless rule engine favors horizontal scaling and reproducibility over semantic depth. Evidence snippets improve auditability but increase sensitive-data exposure risk; production must redact or tightly control them. In-memory deduplication only covers one process/run. A distributed deployment needs durable idempotency keyed by call ID, a queue with back-pressure, partitioned persistence and dead-letter handling. At 10× volume, model inference, storage writes and transcript size are likely bottlenecks; batch inference, autoscaling, partitioning and asynchronous reporting are proposed mitigations.

## 8. AI Assistance Audit Log

AI assistance: ChatGPT (OpenAI) was used to help structure the design, draft documentation and review implementation ideas. The candidate must update this log to reflect every tool actually used.

During AI-assisted design review, a proposed first-pass credential detector used a broad keyword match for “PIN” and would have flagged benign mentions (for example, explaining a PIN policy) even when the agent did not solicit a secret. I rejected that logic before finalizing the implementation and required an agent-speaker check plus solicitation-context pattern. The regression test `test_user_mention_does_not_trigger_agent_solicitation` verifies speaker attribution; add a dedicated benign-agent-context test before claiming broader precision. This is a design defect caught during review, not a production incident.
