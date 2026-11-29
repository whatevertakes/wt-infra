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

## Overnight continuation (2026-11-28)

- `wt-validation-continue` waits for the CPU test to complete successfully before attempting `memtester 16G 1`, then a 30-minute combined CPU/VM load. It refuses to overlap recognized stress, memtester or fio processes, samples Tctl, available memory, swap and OOM kills, and terminates the load on unsafe readings. Local timestamped events and logs are under `~/wt-validation/overnight/`. A nonzero CPU result or RAM failure prevents subsequent loads. An unlocked memtester run is PARTIAL, even if its checks complete.
- SMART access was subsequently authorized and passed on the Ubuntu SSD; file-based fio is scheduled after RAM validation. No fio workload has yet run. No Windows disk was used.
- The authorized `wt-agent` identity was used for rootless Docker checks; CPU, memory and PID cgroup values and a network-none container were observed. KVM guest execution and snapshot tests remain unverified. The subsequently authorized read-only sudo journal commands and `virsh -r` succeeded; no VMs were registered. Raw output is private local evidence under `~/wt-validation/permissions/`. Claude login is absent. The 24-hour service observes status but does not verify SSH round trips or Drive outage isolation.
- Herdr installation and additional design evidence are in [Herdr and research preparation](herdr-and-research-plan.md).

The user subsequently authorized the exact `sudo -n /usr/sbin/memtester 16G 1` command. The scheduled unprivileged memtester is retained for now because its monitor can signal the process group on unsafe readings; a non-root monitor cannot reliably terminate a root-owned test using the listed permissions. An unlocked run is limited evidence. The user subsequently supplied the complete list; no incomplete command was executed.

## Reconciliation at 04:30 KST

This section supersedes earlier running-state descriptions. CPU completed 1800 seconds with 12 workers passed, zero failed, maximum sampled Tctl 80.5°C; system service failures did not change, but the kernel logged NVIDIA/display workqueue warnings and overlayfs fallback notices during the interval, so review remains PARTIAL. The unprivileged memtester request for 16 GiB repeatedly reduced its allocation and locked only 3962 MiB; exit 0 is not a 16 GiB PASS. Its large log is retained.

The original SSD sequence stopped because `smartctl -a` returned exit 4 when the NVMe self-test-log command returned Invalid Field. A subsequent run checked the health result and the observed warning before and after bounded file-based fio. Sequential write/read and random mixed I/O completed; before/after SMART reported 44°C, overall health passed and zero media integrity errors. The self-test log remains unverified. The later 30-minute mixed CPU/RAM load completed with 14 stressors passed, zero failed and exit 0; retain the scoped kernel and service caveats.

The kernel also logged an unclean FAT filesystem warning for a partition on the separate Windows SSD during the RAM interval. Its cause is not established; no filesystem repair was attempted. A harmless local input was processed in a resource-limited, network-none rootless container; see [research smoke test](research-smoke.md) for its limits.
