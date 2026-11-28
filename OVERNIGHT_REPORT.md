# Overnight report checkpoint

This file is a stable handoff index, not an assertion that overnight tests have completed. On the reference node, the automatically refreshed report is `~/wt-validation/overnight/REPORT.md`; review the underlying samples and logs for a final verdict. See `STATUS.md` for per-step states and `BLOCKERS.md` for permissions, recovery and remaining approvals.

Changes at this checkpoint: monitored validation services; SMART and KVM host checks; rootless Docker cgroup and network-none observation; user-level Herdr 0.9.5 install with release checksum; portable read-only preflight and initial opt-in storage role. Reference-node observations do not validate a new team machine. No temporary sudoers rules were changed or removed; review the previously configured `wt-agent` bash rule after validation.

Remaining: full 30-minute and 24-hour evidence, RAM/SSD/combined test results, container and VM isolation, AI inference, Herdr session operation, distributed orchestration, research harness, full provisioning automation and a clean-VM test. No numerical completion rate or PASS is asserted for these incomplete areas.

GitHub: branch `docs/step10-validation-progress`; [draft PR #4](https://github.com/whatevertakes/wt-infra/pull/4). The PR is incomplete and is not ready for merge.

Update 2026-11-28 13:15 KST: the privileged 16 GiB memtester repeat completed after locking the full allocation; exit code 0, no reported failure, no swap/OOM and 61.4°C maximum. Short rootless-container tests demonstrated CPU throttling, a memory-limit cgroup OOM, PID-limit fork denial and network-none configuration; see `docs/research-smoke.md` for scope and limitations. The 24-hour observation is still running. Herdr distributed sessions, KVM guest validation and full team-node provisioning remain incomplete.
