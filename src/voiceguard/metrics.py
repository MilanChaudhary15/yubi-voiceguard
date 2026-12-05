from collections import Counter


def summarize(results: list[dict], rejected: int = 0, duplicates: int = 0) -> dict:
    by_rule, by_severity = Counter(), Counter()
    for result in results:
        for finding in result["findings"]:
            by_rule[finding["rule_id"]] += 1
            by_severity[finding["severity"]] += 1
    flagged = sum(result["status"] == "FLAGGED" for result in results)
    return {
        "accepted_calls": len(results),
        "rejected_records": rejected,
        "duplicate_call_ids": duplicates,
        "flagged_calls": flagged,
        "clean_calls": len(results) - flagged,
        "findings_by_rule": dict(sorted(by_rule.items())),
        "findings_by_severity": dict(sorted(by_severity.items())),
    }
