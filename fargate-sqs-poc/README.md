# Fargate + SQS FIFO Parallel-Processing POC

This is a small, standalone proof-of-concept. It does **not** touch any client
code or data. It exists to answer one question with a real, working demo on
AWS, instead of just a theory:

> If we run more than one worker at the same time (on AWS Fargate), can we
> guarantee that each job is processed by exactly one worker, in the right
> order per lane, with no duplicates?

It copies the same shape as the real scheduling system (jobs grouped into
"lanes", lanes must stay in order, different lanes can run at the same time),
but with fake jobs and a tiny amount of code, so it is safe to experiment
with and cheap to run.

## The pieces

| Piece | Folder | What it does |
|---|---|---|
| Producer | `producer/` | A script **you run whenever you want**. Sends a batch of fake jobs into the queue, each tagged with a lane. |
| Queue | (created by CloudFormation) | An AWS SQS **FIFO** queue. Guarantees: jobs in the same lane come out in order; only one worker gets a given job at a time. |
| Workers | `worker/` | Runs **continuously** on 2 separate Fargate tasks. Each one asks the queue for a job, "processes" it (a short simulated delay), and writes the result into MongoDB. |
| Database | (Mongo sidecar, same pattern as the attendance-portal demo) | Stores one row per processed job: which worker handled it, which lane, and when. |
| Viewer | `viewer/` | A script you run to print the results table, so you can check: every job appears exactly once, and jobs within a lane are in the order they were sent. |

## How to prove it worked

1. Run the producer to send e.g. 20 jobs across 3 lanes.
2. Wait about a minute for both workers to drain the queue.
3. Run the viewer.
4. Check:
   - Every job ID appears **exactly once** in the results (no duplicates, nothing missing).
   - Within each lane, the jobs are in the **same order** they were sent.
   - Different lanes' jobs are mixed in time — proof that lanes ran **in parallel**, not one after another.

## What this proves, and what it does not

- **Proves:** SQS FIFO safely hands out jobs to multiple parallel workers,
  with per-lane order and no duplicate delivery — the exact property the real
  system is currently missing.
- **Does not prove:** anything about the real GRDB/LiteKube code itself. That
  code still needs the same pattern applied to it (send a job = `send_message`
  with `MessageGroupId=lane`, worker = `receive_message` → process → `delete_message`).
