# Reference node validation status

Updated 2026-11-28 KST. This is an in-progress record, not a certification of the node.

## Baseline and active tests

- Repository baseline: `ce8caaa98fd0d2e15547a3827b77b89a912434e1`; local main matched remote main at inspection.
- CPU: `amd-pstate-epp`, `powersave`, `balance_performance`, boost and SMT enabled. 30-minute 12-worker `stress-ng --cpu-method all --verify` started at approximately 01:05 KST. **IN PROGRESS**. An unprivileged supervisor samples Tctl and frequency every 2 seconds and stops the process group at 90°C or on sensor failure. Raw output and summary are under `~/wt-validation/cpu/sustained-*`. Package energy is root-readable only and was not measured.
- 24-hour observation: started approximately 01:06 KST as user unit `wt-stability-observe-24h`. **IN PROGRESS**. It samples local resource and service status and mount presence. Completion requires a full 24 hours and review of the samples and journal; active service status alone does not validate SSH connections or Drive failure isolation. Evidence is under `~/wt-validation/stability/observe-*`.
- Before these tests, two user units had failed: `xdg-desktop-portal-gtk.service` could not open a display and `xdg-desktop-portal.service` timed out. System failed-unit list was empty. Do not attribute these pre-existing failures to the CPU test.
- Codex CLI and Claude Code are installed; Codex reports a ChatGPT login, while Claude reports logged out. Neither a new inference call nor separated service-account authentication was tested here.
- The Drive mount and service were present; an explicit rclone client ID was configured. No credentials were copied or recorded. Long-term availability and restore remain unverified.

## Remaining work

1. Review CPU result, temperature samples, stress output, kernel warnings, and service changes. A partial or interrupted run is not a pass.
2. Sequentially perform the planned RAM, file-based SSD, combined-load, rootless container, and isolated KVM tests with their specified limits. A change of identity or other privilege escalation requires prior user approval; the current user cannot traverse `/srv/wt` or the service user's runtime directory.
3. Complete AI CLI validation under the correct account and review 24-hour evidence. Do not count service status as proof of end-to-end SSH or Drive independence.
4. Record before/after evidence, limitations, recovery and results for each test; only then complete STEP 10 and proceed to orchestration and harness MVPs.

Useful read-only checks: `systemctl --user status wt-cpu-validation-30m`, `systemctl --user status wt-stability-observe-24h`, and inspection of the timestamped local evidence directories. The units use `--collect`, so completed unit state may disappear; use the result files and journal as evidence. Stop a running test with `systemctl --user stop <unit>` if necessary. A stop does not count as a pass. The monitoring service does not schedule further tests or change system policies.
