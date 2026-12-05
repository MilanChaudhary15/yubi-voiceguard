from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from .models import CallRecord
from .policies import POLICY_VERSION, evaluate


def audit_one(call: CallRecord) -> dict:
    findings = [item.to_dict() for item in evaluate(call)]
    return {
        "call_id": call.call_id,
        "agent_id": call.agent_id,
        "timestamp": call.timestamp,
        "policy_version": POLICY_VERSION,
        "audited_at": datetime.now(timezone.utc).isoformat(),
        "status": "FLAGGED" if findings else "PASS",
        "findings": findings,
    }


def audit_many(calls: list[CallRecord], workers: int = 1) -> list[dict]:
    if workers < 1:
        raise ValueError("workers must be >= 1")
    if workers == 1 or len(calls) < 2:
        return [audit_one(call) for call in calls]
    # executor.map preserves input order, making output deterministic by input position.
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(audit_one, calls))
