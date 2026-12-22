"""
Producer: sends a batch of fake jobs into the SQS FIFO queue.

Run this whenever you want to trigger a demo. It does NOT run continuously.

Usage:
    python producer/send_jobs.py
    python producer/send_jobs.py --lanes 3 --jobs-per-lane 7
"""
import argparse
import json
import os
import time
import uuid

import boto3

QUEUE_URL = os.environ.get("QUEUE_URL")  # set this before running (see README)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--lanes", type=int, default=3, help="Number of lanes to use")
    parser.add_argument("--jobs-per-lane", type=int, default=6, help="Jobs to send per lane")
    parser.add_argument("--region", default="ap-south-1")
    args = parser.parse_args()

    if not QUEUE_URL:
        raise SystemExit(
            "QUEUE_URL is not set.\n"
            "Run:  set QUEUE_URL=<the queue URL from the stack output>   (Windows cmd)\n"
            "or:   $env:QUEUE_URL=\"<url>\"                               (PowerShell)"
        )

    sqs = boto3.client("sqs", region_name=args.region)

    batch_id = time.strftime("%Y%m%d-%H%M%S")
    total_sent = 0

    for lane_num in range(1, args.lanes + 1):
        lane_id = f"LANE-{lane_num}"
        for seq in range(1, args.jobs_per_lane + 1):
            job_id = f"{batch_id}-{lane_id}-{seq:03d}-{uuid.uuid4().hex[:6]}"
            body = {
                "job_id": job_id,
                "lane": lane_id,
                "sequence": seq,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            }
            # MessageGroupId = lane -> keeps order WITHIN this lane, lets different
            #                          lanes run independently / in parallel
            # MessageDeduplicationId = job_id -> stops SQS accepting the exact same
            #                          job twice if this script is accidentally run again
            sqs.send_message(
                QueueUrl=QUEUE_URL,
                MessageBody=json.dumps(body),
                MessageGroupId=lane_id,
                MessageDeduplicationId=job_id,
            )
            total_sent += 1
            print(f"Sent {job_id}  (lane={lane_id}, sequence={seq})")

    print(f"\nDone. Sent {total_sent} jobs across {args.lanes} lanes.")
    print("Wait about a minute, then run: python viewer/show_results.py")


if __name__ == "__main__":
    main()
