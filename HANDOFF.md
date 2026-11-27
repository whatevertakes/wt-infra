# Handoff

Start with `~/wt-validation/overnight/REPORT.md`, then inspect timestamped CPU, overnight sequence and stability directories. The local transient user services `wt-cpu-validation-30m`, `wt-validation-continue`, `wt-stability-observe-24h` and `wt-validation-report` may be running or may have been collected after completion. Inspect logs and result files before starting any load; never duplicate a running test.

The sequence supervisor waits for a completed successful CPU process, then attempts 16 GiB unprivileged memtester, a bounded file-based fio workload on the identity-checked Ubuntu filesystem, and a mixed CPU/memory test. It records PARTIAL pending evidence review and stops on its monitored limits. The retained test file is not a backup. The 24-hour observer and report updater do not trigger other tests; they are transient and do not survive reboot.

Read `BLOCKERS.md` before attempting sudo, credentials, Herdr control, VM changes or provisioning. Local sensitive SMART/journal output must not be committed. Check branch and remote state before further Git operations. Draft PR #4 tracks the branch; it is not ready for merge.
