"""
Worker: runs continuously on Fargate.

Loop:
  1. Ask SQS for one message (job).
  2. "Process" it (simulated delay).
  3. Write the result into MongoDB.
  4. Delete the message from the queue (tells SQS: never show this again).
  5. Repeat.

If this worker crashes mid-job, it never reaches step 4, so after the
visibility timeout the message becomes available again for another worker.
That is SQS's built-in safety net - no custom "lease" code needed here.
"""
import json
import os
import random
import socket
import time
from datetime import datetime, timezone

import boto3
from pymongo import MongoClient

QUEUE_URL = os.environ["QUEUE_URL"]
REGION = os.environ.get("AWS_REGION", "ap-south-1")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")
WORKER_ID = os.environ.get("WORKER_ID") or socket.gethostname()

sqs = boto3.client("sqs", region_name=REGION)
mongo = MongoClient(MONGO_URL)
results = mongo["pocdb"]["processed_jobs"]


def process_one_message():
    resp = sqs.receive_message(
        QueueUrl=QUEUE_URL,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=10,          # long polling: waits up to 10s for a message instead of hammering AWS
        VisibilityTimeout=60,        # hidden from other workers for 60s while we "process" it
    )
    messages = resp.get("Messages", [])
    if not messages:
        return False

    msg = messages[0]
    job = json.loads(msg["Body"])

    print(f"[{WORKER_ID}] picked up {job['job_id']} (lane={job['lane']})", flush=True)

    # Simulate real work taking a little time (1-3 seconds)
    time.sleep(random.uniform(1, 3))

    results.insert_one(
        {
            "job_id": job["job_id"],
            "lane": job["lane"],
            "sequence": job["sequence"],
            "sent_at": job["created_at"],
            "processed_by": WORKER_ID,
            "processed_at": datetime.now(timezone.utc).isoformat(),
        }
    )

    # Only delete AFTER the result is safely written. If the worker crashed
    # before this line, the message reappears later and another worker tries it.
    sqs.delete_message(QueueUrl=QUEUE_URL, ReceiptHandle=msg["ReceiptHandle"])
    print(f"[{WORKER_ID}] finished {job['job_id']}", flush=True)
    return True


def main():
    print(f"[{WORKER_ID}] worker started, polling {QUEUE_URL}", flush=True)
    while True:
        try:
            got_one = process_one_message()
            if not got_one:
                time.sleep(2)  # queue was empty, wait a bit before asking again
        except Exception as exc:  # keep the worker alive; log and continue
            print(f"[{WORKER_ID}] ERROR: {exc}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
