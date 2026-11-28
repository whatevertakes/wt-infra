# Handoff

Start with `~/wt-validation/overnight/REPORT.md`, then inspect timestamped CPU, overnight sequence and stability directories. The local transient user services `wt-cpu-validation-30m`, `wt-validation-continue`, `wt-stability-observe-24h` and `wt-validation-report` and `wt-validation-ssd-mixed` may be running or may have been collected after completion. Inspect logs and result files before starting any load; never duplicate a running test.

The first sequence completed CPU but memtester reduced its allocation to 3962 MiB, then stopped on SMART exit 4. A second sequence accepted only the observed unsupported self-test-log warning after checking health, completed bounded file-based fio on the identity-checked Ubuntu filesystem, and started the mixed CPU/memory test. It records PARTIAL pending evidence review and stops on its monitored limits. The retained test file is not a backup. The 24-hour observer and report updater do not trigger other tests; they are transient and do not survive reboot.

Read `BLOCKERS.md` before attempting sudo, credentials, Herdr control, VM changes or provisioning. Local sensitive SMART/journal output must not be committed. Check branch and remote state before further Git operations. Draft PR #4 tracks the branch; it is not ready for merge.

Ubuntu clean-node evidence: `~/wt-validation/vm/ubuntu24/events.log` and `*-serial.log`. The original TCG no-network VM passed storage apply/repeat but revealed a post-check missing-HOME error. A fix is committed and passed the clean and snapshot-restored TCG guest tests, with storage and baseline repeat applies reporting `changed=0`. The scoped summary is in `~/wt-validation/vm/ubuntu24/REPORT.md`. This does not exercise KVM. Do not start duplicate VMs.

Herdr context: the interactive Codex process is in a Herdr pane, while this thread’s command runner is a previously started shared app-server with no `HERDR_ENV`. Do not fabricate the variable or control a focused session from outside it. The installed CLI advertises `codex resume --no-daemon`; a separate Herdr pane can use the resume picker and then verify the environment. This potential workaround is not yet verified.
