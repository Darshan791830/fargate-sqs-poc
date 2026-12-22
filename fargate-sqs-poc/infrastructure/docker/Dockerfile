# Fargate + SQS POC - worker image
#
# This image contains only the worker loop (worker/worker.py). The MongoDB
# database runs as a sidecar container in the same ECS task, reachable at
# localhost:27017 - same pattern as the attendance-portal demo.
#
# Build from the repository root:
#   docker build -f infrastructure/docker/Dockerfile -t fargate-sqs-poc-worker .

FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY worker/worker.py ./worker.py

# No ports to expose - this worker only polls SQS, it does not serve HTTP.
CMD ["python", "worker.py"]
