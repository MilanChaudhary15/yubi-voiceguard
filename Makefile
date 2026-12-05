.PHONY: run test benchmark
run:
	PYTHONPATH=src python -m voiceguard.cli --input data/sample_calls.jsonl --output reports/audit.jsonl --workers 4

test:
	PYTHONPATH=src python -m unittest discover -s tests -v

benchmark:
	PYTHONPATH=src python scripts/benchmark.py --calls 100000 --workers 4
