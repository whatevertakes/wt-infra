# Tasks

- [x] Verify CPU policy, local and remote Git baseline, and absence of existing 30-minute load.
- [x] Start monitored CPU and 24-hour observation; schedule non-overlapping RAM, SSD, and mixed tests.
- [x] Check approved SMART and KVM host diagnostics; validate rootless cgroup configuration and network-none interface under `wt-agent`.
- [x] Install and checksum Herdr stable as ordinary user; create portable preflight and initial storage role. Test pinned Herdr user installer in an empty directory, repeat it and check refusal to replace a different binary.
- [ ] Review CPU and mixed-load logs, kernel warnings, temperatures and service changes. Review the completed privileged 16 GiB RAM repeat and watchdog; previous unprivileged run locked only 3962 MiB. Review fio results and SMART warning.
- [ ] Complete 24-hour elapsed time and inspect observations, end-to-end SSH and Drive failure independence.
- [x] Validate rootless Docker CPU throttling, memory limit OOM, PID fork denial, network-none configuration and selected host-path absence using a local benign workload.
- [ ] Complete broader container isolation and network-egress validation without contacting external targets.
- [ ] Boot a trusted guest, verify network isolation and snapshot recovery; validate correct authorized KVM access.
- [ ] Validate minimal Codex inference and Claude authentication without copying credentials or incurring extra payments.
- [ ] Run Herdr tests from a legitimately Herdr-managed pane, without touching existing sessions; test local messaging, SSH detach, recovery and overhead.
- [ ] Implement only missing durable distributed task semantics after native Herdr tests; verify on three ready nodes.
- [x] Run a reusable harmless local-input container smoke test as the agent account; see `docs/research-smoke.md`.
- [ ] Establish a verified isolation boundary and select proven fuzzers.
- [ ] Complete all team-node roles and perform fresh Ubuntu VM provisioning, idempotency, recovery and full post-checks.
