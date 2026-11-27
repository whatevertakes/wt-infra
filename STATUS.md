# WT infrastructure status

Checkpoint: 2026-11-28 KST. Percent completion is not estimated without an agreed denominator; the table reports evidence-based status. Live overnight results: `~/wt-validation/overnight/REPORT.md` on the reference node.

| Area | Status | Evidence / scope |
|---|---|---|
| STEP 01–09 reference baseline | PARTIAL | Basic setup and reboot were previously checked; fresh team-node provisioning, backup restore and all cross-node paths remain open. |
| STEP 10 CPU, RAM, SSD, combined load | RUNNING | CPU 30-minute test running; subsequent tests queued sequentially. No final verdict until evidence review. |
| STEP 10 rootless Docker | PARTIAL | `wt-agent` rootless cgroup CPU/memory/PID values and network-none loopback checked; broader isolation and active enforcement remain. |
| STEP 10 KVM | PARTIAL | Host validation and read-only VM listing succeeded; actual guest boot, network isolation and snapshots untested. |
| STEP 10 AI CLIs | PARTIAL | Codex login observed; Claude logged out; separate inference and service-account authentication untested. |
| STEP 10 24-hour stability | RUNNING | Started 01:06 KST on 2026-11-28; local observation is not a completed 24-hour pass or an SSH/Drive fault-injection test. |
| STEP 11 Herdr | PARTIAL | Stable binary installed and hash checked; session control, collaboration and recovery not locally verified. |
| STEP 12 harness | BLOCKED | No isolated target execution validated; bubblewrap probe failed and no unverified sandbox is treated as safe. |
| Team node automation | PARTIAL | `bootstrap.sh` preflight and service account/storage role prepared; fresh VM and full setup not tested. |

Current changes are on `docs/step10-validation-progress`, with [draft PR #4](https://github.com/whatevertakes/wt-infra/pull/4), not main. See `TASKS.md`, `BLOCKERS.md`, `DECISIONS.md`, `HANDOFF.md` and `OVERNIGHT_REPORT.md`.
