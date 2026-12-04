FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/data /app/policies /app/evidence /app/logs /app/scripts /app/db /app/tests

COPY api/ /app/api/
COPY runner/ /app/runner/
COPY scripts/ /app/scripts/
COPY db/ /app/db/
COPY tests/ /app/tests/

ENV PYTHONUNBUFFERED=1
EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
