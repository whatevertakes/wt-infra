# Local orchestration prototype

This is an experimental local coordinator for testing task handoff and recovery. Herdr provides terminal sessions, agent recognition and interactive delivery; **it does not run this queue**. The prototype is independent of Herdr and does not start agents, send prompts, execute commands, transfer files, or connect to other machines. A human or future adapter must mediate each action. Do not use this as a production distributed scheduler.

## Record and lifecycle

`orchestration/wt_queue.py` maintains a SQLite database on a local filesystem: task UUID and text, `queued`, `running`, `done` or `failed` state, current worker, attempt count, deadline, checkpoint and result references, and an append-only event history. A claim is atomic under SQLite's immediate write transaction and returns a random lease token; checkpoint, heartbeat and completion require that token and an unexpired lease. Claims recover expired jobs before assigning work. Explicit `recover` also changes expired jobs to queued or failed at the attempt limit. A retry keeps the previous checkpoint reference; use it only if the task's own recovery protocol validates it.

The token fences **queue writes**, not effects outside the queue: expiry does not stop the old worker. Tasks must be idempotent or use application-level fencing for external side effects. Retrying an agent that might still run risks duplicated work. The deadline uses the coordinator machine's wall clock; clock jumps may expire leases early or delay recovery. Keep heartbeats and coordinator clock monitored. No automatic retry of a hung live process, cancellation, agent termination, distributed consensus, authentication, transport, remote storage, log transfer, or exactly-once execution is provided.

## Local manual workflow

Use a dedicated private directory on local disk, with a restrictive umask; database, WAL and claim tokens must not be accessible to other users. Do not put credentials, personal data, raw logs, or secret paths in task text and metadata. Database access is full authority, and tokens supplied as CLI arguments may be visible to other local processes. This prototype is for trusted local test accounts only. Do not place its SQLite database on a shared/network filesystem or hand it to several nodes.

```sh
umask 077
mkdir -p /tmp/wt-local-queue-example
python3 orchestration/wt_queue.py --db /tmp/wt-local-queue-example/jobs.sqlite submit 'Review local test evidence' --max-attempts 2
python3 orchestration/wt_queue.py --db /tmp/wt-local-queue-example/jobs.sqlite claim mock-node-a --lease 60
# Read id and token from the claim JSON; keep token private.
python3 orchestration/wt_queue.py --db /tmp/wt-local-queue-example/jobs.sqlite checkpoint JOB_ID TOKEN 'local checkpoint reference'
python3 orchestration/wt_queue.py --db /tmp/wt-local-queue-example/jobs.sqlite heartbeat JOB_ID TOKEN --lease 60
python3 orchestration/wt_queue.py --db /tmp/wt-local-queue-example/jobs.sqlite complete JOB_ID TOKEN 'local result reference'
python3 orchestration/wt_queue.py --db /tmp/wt-local-queue-example/jobs.sqlite get JOB_ID
```

`fail JOB_ID TOKEN REASON` requeues until the bounded attempt limit, then marks failed. `recover` detects expired leases when no new claims occur. All operations require the same local database path. Event details and result/checkpoint fields are references only; this tool neither checks nor protects their contents. On disconnect, first inspect Herdr and the task's actual process and effects. After lease expiry, recover and reassign only when retry is safe. Do not terminate an existing session as a recovery shortcut.

## Evidence and limits

`python3 orchestration/test_queue.py -v` exercises coordinator restart, a simulated expired lease reassigned from mock node A to B, rejection of the old token, retained checkpoint, bounded failures, and concurrent local claims with one winner. A separate CLI smoke test completed submit, claim, checkpoint, heartbeat, completion and status lookup in a temporary database. These are local-process tests with a temporary database; they do not demonstrate real machines, SSH disconnect or Herdr recovery, authenticated task delivery, artifact access control, load handling, power-loss recovery, or clock-fault tolerance. No production jobs were run. Actual multi-node operation remains unimplemented and unverified; it needs an authenticated coordinator API, per-node identity and authorization, encrypted transport, protected secrets, controlled artifacts, observability, real failure testing, and explicit operational policy before deployment.
