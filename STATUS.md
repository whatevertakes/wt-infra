# WT infrastructure status

Checkpoint: 2026-11-28 23:44 KST. Percent completion is not estimated without an agreed denominator; the table reports evidence-based status. Live overnight results: `~/wt-validation/overnight/REPORT.md` on the reference node.

| Area | Status | Evidence / scope |
|---|---|---|
| STEP 01–09 reference baseline | PARTIAL | Basic setup and reboot were previously checked; fresh team-node provisioning and cross-node paths remain open; a local temporary-file backup/restore passed but off-host and application recovery remain untested. |
| STEP 10 CPU, RAM, SSD, combined load | RUNNING | CPU completed at 80.5°C maximum with 12 workers passed; workqueue warnings require review. Initial RAM run examined only 3962 MiB; the privileged repeat locked and tested 16 GiB with exit 0, no reported failures, no swap or OOM. SSD file I/O and mixed test completed. |
| STEP 10 rootless Docker | PARTIAL | `wt-agent` rootless CPU throttling, memory OOM enforcement, PID fork denial and network-none configuration checked; broader isolation and egress testing remain. |
| STEP 10 KVM | PARTIAL | Host validation and read-only VM listing succeeded; isolated Ubuntu guest provisioning and snapshot-copy restore passed for the tested storage and baseline steps under QEMU TCG. KVM-accelerated guest operation remains untested. |
| STEP 10 AI CLIs | PARTIAL | Codex ChatGPT login and one read-only-mode inference returned OK (17,162 reported tokens); Claude logged out; service-account authentication and sandbox enforcement remain untested. |
| STEP 10 24-hour stability | RUNNING | Started 01:06 KST on 2026-11-28; local observation is not a completed 24-hour pass or an SSH/Drive fault-injection test. |
| STEP 11 Herdr | PARTIAL | Stable binary installed and hash checked; user-level Ansible installation tested in fresh and existing directories with repeat idempotency. A genuine Herdr pane created an agent and received its review; a separate agent handled two consecutive tasks using the native CLI wrapper. Remote delivery and recovery remain unverified; the local SQLite prototype is not the operating path. |
| STEP 12 harness | BLOCKED | A reusable benign local-input smoke script was executed under the agent account in a resource-limited rootless network-none container. An offline record checker passed synthetic tests; the complete research boundary remains unverified. |
| Team node automation | PARTIAL | `bootstrap.sh` preflight, service account/storage role and pinned user-level Herdr installer prepared; Herdr fresh-directory and repeat tests passed. Fresh Ubuntu QEMU TCG guest storage check/apply succeeded and repeat reported changed=0. The post-check exposed a missing-HOME bug; the corrected post-check executed without error in a clean guest, including idempotent storage and baseline applies; individual unprovisioned components remain partial. The restored-snapshot retest also passed those same scoped checks. Minimal base and optional research APT steps were added and read-only audits passed; actual installation and full setup are not verified. |

Current changes are on `docs/step10-validation-progress`, with [draft PR #4](https://github.com/whatevertakes/wt-infra/pull/4), not main. See `TASKS.md`, `BLOCKERS.md`, `DECISIONS.md`, `HANDOFF.md` and `OVERNIGHT_REPORT.md`.
