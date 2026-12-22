"""
Viewer: prints the results table so you can check the POC worked.

Checks it prints:
  1. Total jobs processed, and whether any job_id appears more than once
     (duplicate = the bug we were testing for).
  2. For each lane, whether the jobs came out in the same order they were sent
     (by sequence number).
  3. Which worker handled which jobs, so you can see both workers were used.

Usage:
    python viewer/show_results.py
"""
import os

from pymongo import MongoClient

MONGO_URL = os.environ.get("MONGO_URL", "mongodb://localhost:27017")


def main():
    mongo = MongoClient(MONGO_URL)
    results = list(mongo["pocdb"]["processed_jobs"].find({}, {"_id": 0}).sort("processed_at", 1))

    if not results:
        print("No results yet. Run the producer, wait a minute, then run this again.")
        return

    print(f"Total processed rows: {len(results)}\n")

    # 1. Duplicate check
    seen = {}
    duplicates = []
    for r in results:
        if r["job_id"] in seen:
            duplicates.append(r["job_id"])
        seen[r["job_id"]] = seen.get(r["job_id"], 0) + 1

    if duplicates:
        print(f"FAIL: {len(duplicates)} job(s) were processed more than once:")
        for jid in duplicates:
            print(f"  - {jid}  (processed {seen[jid]} times)")
    else:
        print("PASS: every job was processed exactly once (no duplicates).")

    # 2. Per-lane order check
    print("\nPer-lane order check:")
    lanes = {}
    for r in results:
        lanes.setdefault(r["lane"], []).append(r)

    for lane, rows in sorted(lanes.items()):
        rows_sorted_by_time = sorted(rows, key=lambda r: r["processed_at"])
        sequences = [r["sequence"] for r in rows_sorted_by_time]
        in_order = sequences == sorted(sequences)
        status = "PASS (in order)" if in_order else "FAIL (out of order)"
        print(f"  {lane}: {sequences}  -> {status}")

    # 3. Worker usage
    print("\nWorker usage:")
    by_worker = {}
    for r in results:
        by_worker[r["processed_by"]] = by_worker.get(r["processed_by"], 0) + 1
    for worker, count in sorted(by_worker.items()):
        print(f"  {worker}: {count} jobs")


if __name__ == "__main__":
    main()
