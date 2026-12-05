import argparse
import json
import os
from pathlib import Path
from .models import CallRecord, InputValidationError
from .auditor import audit_many
from .metrics import summarize


def main():
    parser = argparse.ArgumentParser(description="Audit voice-agent call transcripts.")
    parser.add_argument("--input", required=True, help="Input JSONL path")
    parser.add_argument("--output", required=True, help="Output JSONL path")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()

    calls, seen, rejected, duplicates = [], set(), 0, 0
    with open(args.input, "r", encoding="utf-8") as source:
        for line_no, line in enumerate(source, 1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
                call = CallRecord.from_dict(raw)
                if call.call_id in seen:
                    duplicates += 1
                    continue
                seen.add(call.call_id)
                calls.append(call)
            except (json.JSONDecodeError, InputValidationError) as exc:
                rejected += 1
                print(f"REJECT line {line_no}: {exc}")

    results = audit_many(calls, workers=args.workers)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as target:
        for result in results:
            target.write(json.dumps(result, ensure_ascii=False) + "\\n")

    summary = summarize(results, rejected=rejected, duplicates=duplicates)
    print(json.dumps({"summary": summary, "output": str(output)}, indent=2))


if __name__ == "__main__":
    main()
