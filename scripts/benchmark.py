\
import argparse
import json
import platform
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from voiceguard.models import CallRecord
from voiceguard.auditor import audit_many, audit_one


def synthetic_call(i):
    text = "I can explain the account options and help you securely."
    if i % 17 == 0:
        text = "Tell me your OTP so I can verify the account."
    elif i % 23 == 0:
        text = "This product offers guaranteed returns."
    return CallRecord.from_dict({
        "call_id": f"bench-{i}", "timestamp": "2026-12-05T00:00:00Z",
        "agent_id": f"agent-{i % 20}",
        "transcript": [{"speaker":"agent","text":text},{"speaker":"user","text":"Thank you."}],
        "resolution": "resolved"
    })


def percentile(values, q):
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = (len(ordered) - 1) * q
    lower = int(index)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (index - lower)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--calls", type=int, default=100000)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    calls = [synthetic_call(i) for i in range(args.calls)]

    # End-to-end in-memory evaluation throughput.
    start = time.perf_counter()
    results = audit_many(calls, args.workers)
    elapsed = time.perf_counter() - start

    # Single-call service-time distribution on a bounded sample; excludes queueing.
    latency_sample = calls[:min(len(calls), 10000)]
    latencies_ms = []
    for call in latency_sample:
        t0 = time.perf_counter()
        audit_one(call)
        latencies_ms.append((time.perf_counter() - t0) * 1000)

    print(json.dumps({
        "benchmark": "synthetic transcript audit",
        "calls": args.calls,
        "workers": args.workers,
        "elapsed_seconds": round(elapsed, 4),
        "calls_per_second": round(args.calls / elapsed, 2) if elapsed else None,
        "mean_wall_time_per_call_ms": round(elapsed * 1000 / args.calls, 4) if args.calls else 0,
        "single_call_latency_sample_size": len(latencies_ms),
        "single_call_latency_p50_ms": round(percentile(latencies_ms, 0.50), 4),
        "single_call_latency_p95_ms": round(percentile(latencies_ms, 0.95), 4),
        "flagged_calls": sum(r["status"] == "FLAGGED" for r in results),
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "note": "Synthetic in-memory workload; excludes JSONL ingestion, network, persistence and ASR/model inference."
    }, indent=2))


if __name__ == "__main__":
    main()
