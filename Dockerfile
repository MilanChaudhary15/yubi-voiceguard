FROM python:3.12.8-slim
WORKDIR /app
COPY src ./src
COPY data ./data
ENV PYTHONPATH=/app/src
RUN mkdir -p reports
CMD ["python", "-m", "voiceguard.cli", "--input", "data/sample_calls.jsonl", "--output", "reports/audit.jsonl", "--workers", "2"]
