# Tasks

- [x] Verify CPU policy, local and remote Git baseline, and absence of existing 30-minute load.
- [x] Start monitored CPU and 24-hour observation; schedule non-overlapping RAM, SSD, and mixed tests.
- [x] Check approved SMART and KVM host diagnostics; validate rootless cgroup configuration and network-none interface under `wt-agent`.
- [x] Install and checksum Herdr stable as ordinary user; create portable preflight and initial storage role. Test pinned Herdr user installer in an empty directory, repeat it and check refusal to replace a different binary.
- [ ] Review CPU and mixed-load logs, kernel warnings, temperatures and service changes. Review the completed privileged 16 GiB RAM repeat and watchdog; previous unprivileged run locked only 3962 MiB. Review fio results and SMART warning.
- [ ] Complete 24-hour elapsed time and inspect observations, end-to-end SSH from an authorized peer and Drive failure independence. A same-node Tailscale SSH attempt was refused and does not establish remote failure.
- [x] Validate rootless Docker CPU throttling, memory limit OOM, PID fork denial, network-none configuration and selected host-path absence using a local benign workload.
- [ ] Complete broader container isolation and network-egress validation without contacting external targets.
- [x] Review the isolated Ubuntu QEMU TCG guest and snapshot-copy restore evidence for the tested storage and baseline steps.
- [ ] Separately validate authorized KVM acceleration.
- [x] Make one Codex inference under the existing logged-in account; do not copy credentials.
- [ ] Validate Claude authentication and separately assess the Codex sandbox warning; do not purchase additional usage.
- [ ] Continue Herdr tests: native CLI agent creation, two task submissions and results were observed locally; verify SSH detach, recovery and overhead.
- [ ] Extend the local SQLite job/lease prototype only after defining authenticated transport and external-side-effect fencing; validate on three ready nodes. The mock-node tests do not validate a distributed deployment.
- [x] Run a reusable harmless local-input container smoke test as the agent account; see `docs/research-smoke.md`.
- [ ] Establish a verified isolation boundary and select proven fuzzers.
- [x] Validate storage and baseline roles on a fresh Ubuntu TCG guest and a snapshot-restored copy; both repeat applies changed 0.
- [ ] Complete remaining team-node roles and full post-checks.
