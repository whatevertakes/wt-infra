# Handoff

Start with `~/wt-validation/overnight/REPORT.md`, then inspect timestamped CPU, overnight sequence and stability directories. The local transient user services `wt-cpu-validation-30m`, `wt-validation-continue`, `wt-stability-observe-24h` and `wt-validation-report` and `wt-validation-ssd-mixed` may be running or may have been collected after completion. Inspect logs and result files before starting any load; never duplicate a running test.

The first sequence completed CPU but memtester reduced its allocation to 3962 MiB, then stopped on SMART exit 4. A second sequence accepted only the observed self-test-log Invalid Field warning after checking health, completed bounded file-based fio on the identity-checked Ubuntu filesystem, and started the mixed CPU/memory test. It records PARTIAL pending evidence review and stops on its monitored limits. The retained test file is not a backup. The 24-hour observer and report updater do not trigger other tests; they are transient and do not survive reboot.

Read `BLOCKERS.md` before attempting sudo, credentials, Herdr control, VM changes or provisioning. Local sensitive SMART/journal output must not be committed. Check branch and remote state before further Git operations. Draft PR #4 tracks the branch; it is not ready for merge.

Ubuntu clean-node evidence: `~/wt-validation/vm/ubuntu24/events.log` and `*-serial.log`. The original TCG no-network VM passed storage apply/repeat but revealed a post-check missing-HOME error. A fix is committed and passed the clean and snapshot-restored TCG guest tests, with storage and baseline repeat applies reporting `changed=0`. The scoped summary is in `~/wt-validation/vm/ubuntu24/REPORT.md`. This does not exercise KVM. Do not start duplicate VMs.

Herdr context: a prior new session verified genuine pane context, but a later command runner again lacked `HERDR_ENV` despite the visible TUI being inside Herdr. Every future command process must check `HERDR_ENV=1` and read `herdr --skill` before control. Never fabricate it, stop the shared daemon, or remove writer locks.

## Resume instructions for a new agent

The user's task is to continue STEP 10 validation, build Herdr-based STEP 11 orchestration, build the isolated research harness for STEP 12, and complete reproducible team-node provisioning. Preserve all existing work and user permissions. Read `STATUS.md`, `TASKS.md`, `BLOCKERS.md`, `DECISIONS.md`, `docs/team-node.md`, and the local `~/wt-validation/overnight/REPORT.md`; inspect Git status and active processes before changes. The current branch is `docs/step10-validation-progress` and the draft is PR #4.

The user authorizes only the previously specified exact passwordless sudo commands; confirm the actual list with `sudo -n -l`, and do not expand sudoers, use other root commands, or copy credentials. Do not reboot the host, change BIOS/EFI/firewall, delete data, purchase usage, or terminate existing sessions. Do not claim PASS for work not tested. Maintain local evidence and keep GitHub artifacts free of credentials and machine-specific sensitive identifiers.

The full 16 GiB privileged memtester completed with exit 0, no reported failure, no swap/OOM and maximum sampled 61.4°C; review logs for the full verdict. Rootless CPU throttling, memory and PID limits and network-none configuration were exercised. The 24-hour observer and report updater remain active; the observation began 2026-11-28 01:06 KST and cannot complete before 2026-11-29 01:06 KST. The QEMU TCG clean guest and restored copy passed the scoped account/storage and baseline repeat checks; this does not validate KVM acceleration or full team-node setup.

The user explicitly wants Herdr agent creation, state, messages, task delegation and recovery tested, but only after the command process itself confirms genuine Herdr pane context per the official Herdr skill. Do not fake `HERDR_ENV` or control a focused session from outside Herdr. Review `docs/research-smoke.md` and `examples/local-harness/` before extending the local-only harness. No external target research is authorized.

## 2026-11-28 Herdr follow-up

A new conversation verified `HERDR_ENV=1` and `herdr pane current --current` resolved its own Codex pane. A sibling pane was created with `--no-focus`, and a named Codex agent was started and given a read-only evidence-review task. It transitioned to working and then to blocked because sandbox initialization failed; the visible dialog requests approval to read the local report. The user subsequently approved the read request, and the agent returned its review. Recovery and SSH detach remain unverified. Read `herdr --skill` before control and verify genuine pane context in every new command process.

Direct review confirmed CPU stress-ng 12 passed/0 failed and mixed stress-ng 14 passed/0 failed; privileged memtester reports 16 GiB locked, one loop and exit 0; all three fio jobs report zero errors. System and user service snapshots surrounding CPU load match. These are scoped results, not an overall node PASS; kernel warnings, SMART self-test support and the 24-hour observation remain relevant. The 24-hour observer and report updater were active at the follow-up.

## 2026-11-28 20:26 follow-up

The user approved the Herdr agent read request and the agent returned its local evidence review. Herdr agent creation, task delivery, status and result have thus been exercised locally; SSH detach, recovery and real multi-node behavior remain unverified. `orchestration/` contains a separate local-only SQLite lease/queue prototype; mock-node tests are not a distributed deployment, and its fencing does not stop external side effects. See `docs/orchestration.md`.

At 20:26 KST both 24-hour observer and report updater were active; 1,160 samples recorded no observed service or Drive-mount outages. `tools/review_stability.py` reads existing observation evidence and does not declare PASS. See `docs/step10-followup.md` for deferred KVM, SSH and Drive procedures. The completion marker cannot be expected before 2026-11-29 01:06 KST.

The team package step was added but not applied. An offline checker for existing smoke evidence passed synthetic tests; it does not prove isolation. See `docs/team-node.md` and `docs/research-environment.md`. No new load, VM, container, service interruption or privileged apply was started during this follow-up.

## 2026-11-28 20:49 follow-up

The 24-hour observer and report updater remained active at 20:49 KST; no completed marker yet. New post-observation KVM initialization, authorized SSH and fixed local Drive-path checks are prepared under `tools/step10/`; read `docs/step10-followup.md` for strict scope, preconditions and limits. None of those actual checks has been run.

Herdr's real local agent CLI was exercised with a separate new Codex agent and two consecutive prompts/responses; `integrations/herdr/agent.sh` provides a minimal wrapper. No remote machines were configured or contacted. Use existing Herdr/CLI session features first; the separately preserved SQLite queue prototype is not the production path. Claude authentication, SSH disconnect and recovery remain unverified.

Read-only package audits ran without changes. Opt-in Ubuntu base and research package playbooks have only had syntax and audit tests; no APT apply or clean-node repeat has run. The existing host C compiler and GDB successfully handled a trivial local sanitizer-enabled program; this is not an isolation or fuzzing test. Refer to the committed history and status for the precise scope.

## 2026-11-28 23:44 follow-up

Both observation services were active, with 1,359 samples and no observed sampled service or Drive-mount outages; completion remains pending. Tailscale reports online peers, but their identity and authorization have not been established and no peer was contacted.

`tools/local-copy.sh` now backs up and restores an explicitly selected local directory into a new destination with private permission bits. Temporary fixture backup/restore and refusal checks passed; permissions are intentionally not preserved and this is neither off-host backup nor application-consistent disaster recovery. The pinned Herdr installer now avoids redownload of an existing matching binary, rejects direct installation-path symlinks and restores a verified binary's executable mode; its check and an isolated mode-repair test passed.

A fixed benign local C container build smoke was prepared under `examples/local-harness/`; the running observation marker prevents execution until reviewed. It rejects image-declared volumes and unexpected mounts; mock checks passed, but no actual container or isolation verification was run. The Herdr wrapper can wait for an existing turn without resubmitting; this has not validated disconnect recovery.

## 2026-11-29 01:07 follow-up

The 24-hour observer completed: marker records 86400 monotonic seconds, 1,440 samples, maximum interval 60.085 s, no sampled relevant service or Drive-mount outages, no uptime decrease, and max sampled 82.75 C. This is scoped local observation, not an overall node PASS. Existing user portal failures, three graphics workqueue warnings and an unclean separate FAT filesystem warning remain. The recorded memory-cgroup OOM matches the intentional rootless 32 MiB limit test; no host-wide OOM is established. Remote SSH and actual Drive outage independence remain unverified.

A fresh Ubuntu TCG guest was started with `tools/vm/offline_guest.py` using a unique evidence directory; inspect the running process and logs before starting another. The tool runs storage and baseline apply/repeat and package audits only, not package installation or full provisioning. KVM initialization is blocked by user permissions. A benign local fixture copy/restore and fixed local hash with a fake absent share succeeded; neither is off-host recovery nor actual Drive outage testing.

A separate Herdr test session verified local client detach/reattach and preserved an agent response. Work-in-progress during detach, SSH disconnect, server restart, Claude, and real remote nodes remain unverified. The test session was retained.

## 2026-11-29 actual rootless build

A digest-pinned Docker Official GCC 13.5 image was fetched under the existing rootless service account. Initial build smoke failed because its work tmpfs was noexec; after setting explicit exec only on the bounded work tmpfs, the fixed C program compiled and ran with exit 0. A separate network-none probe observed loopback only, an empty route table, and no administrator home or Docker socket. Inspect recorded limits and evidence under the private service-account directory `/tmp/wt-agent-build-check.20UThbtc/evidence`; stopped test containers and the initial failure are retained. This does not establish hostile-code isolation.

## 2026-11-29 01:20 guest result

Fresh no-network Ubuntu TCG guest `~/wt-validation/vm/ubuntu24/wt-clean-guest-9pxpmplx` completed with host exit 0 and no watchdog stop. Storage apply changed 6, repeat changed 0; baseline apply changed 2, repeat changed 0; base and research package audits returned 0. Verify reported supported OS, storage and service identity PASS, but headless boot, Herdr, Tailscale, Docker and monitoring PARTIAL. The run did not install packages or establish complete node provisioning. A second unique packages-only guest is running to collect the clean guest's package state and offline installation prerequisites; check running processes before starting another.

## 2026-11-29 local VM SSH and package inventory

A dedicated TCG VM, temporary SSH client/host keys and strict private known-hosts were used to execute `true` successfully via QEMU `restrict=on` and a 127.0.0.1-only forwarded port. This is local guest SSH, not a real team peer, Tailscale, KVM or Herdr machine forwarding. Evidence and temporary keys are retained privately under `/tmp/wt-herdr-vm.vBe02quO`; do not commit them.

The separate packages-only clean Ubuntu guest completed with host exit 0. Its audits show python3-venv absent from base requirements and build-essential, clang, cmake, gdb and libclang-rt-dev absent from research requirements. The guest's offline apt simulation returned 100 because candidates were missing; no package installation occurred. Private evidence is in `~/wt-validation/vm/ubuntu24/wt-clean-guest-nwmko40d`. A verified Ubuntu-only dependency bundle is being prepared from its actual dpkg status; never treat another host's package state as the guest's.

## 2026-11-29: usage-limit continuation request

The user asked for automatic resumption whenever the five-hour limit is reached. This has NOT been configured. The installed CLI supports `codex resume` and `codex queue --resume`, but queue's resume can fail even when the command exits successfully; neither establishes a reset-aware scheduler. A previous same-thread resume hit a writer lock, and an unconditional recurring retry could submit duplicate work. Do not stop the existing daemon, remove writer locks, bypass limits, use paid resets or purchase credits. The user clarified that it applies to this conversation and should be extensible to future conversations. Herdr pane status currently does not independently expose the Codex session UUID; safe exact targeting, concurrent-user races and reliable delivery after a reset remain unverified. Use a supported reset-aware mechanism only after verifying detection, reset timing and non-duplication.

The offline package-install guest `wt-clean-guest-hbzrbkwl` is currently running; its first attempt `wt-clean-guest-bzwsquyk` stopped at APT update because optional command-not-found indexes were not in the offline bundle. The runner now disables only that optional index, without disabling package signature/hash verification. Inspect running guest and retained logs before starting another.

## 2026-11-29 offline installation retry

A signed Ubuntu-only file repository was reconstructed and validated locally; 79 package archives matched signed index hashes. The first disposable offline package-install guest failed before installing because optional command-not-found index files were absent; a second failed on optional translation indexes. The runner now disables only those optional indexes (not package signature or checksum validation). A new unique guest `wt-clean-guest-cmwh0q3j` is running and has started authenticated file-only APT update. Check its process and local evidence before starting another VM. The user additionally requested reset-aware automatic continuation for this thread and future use; it is not yet active.

## 2026-11-29: authenticated offline guest package installation

After two failed attempts caused by absent optional APT command-not-found and translation indexes, a unique third network-disabled Ubuntu TCG guest completed the authenticated file-repository APT update and both package playbooks. Base check/apply/repeat each exited 0; apply changed=1, repeat changed=0. Research check/apply/repeat each exited 0; apply changed=1, repeat changed=0. Host result exit 0, no watchdog stop, max sampled 68.75 C, swap 0. The prior failed attempts and final evidence are retained under `~/wt-validation/vm/ubuntu24/wt-clean-guest-{bzwsquyk,hbzrbkwl,cmwh0q3j}`. The bundle used Ubuntu archive-keyring signed metadata and independently verified package hashes; no host packages were installed. This validates selected package steps in a TCG guest, not a full node, KVM, SSH, login, or Tailscale enrollment.

## 2026-11-29 combined guest run

A new no-network, signed-offline-repository TCG guest is running at `~/wt-validation/vm/ubuntu24/wt-clean-guest-89ysh1mx`, using `--full-offline` to apply storage, baseline and both package steps in the same clean guest. Its independent 30-minute watchdog monitors host resources. Inspect process and evidence before starting another VM. Personal logins, Tailscale enrollment, rootless Docker, KVM and full team-node setup are not included.

## 2026-11-29 combined guest result

`~/wt-validation/vm/ubuntu24/wt-clean-guest-89ysh1mx` finished exit 0 without watchdog stop. Storage, baseline, base packages and research packages all ran in the same clean network-disabled TCG guest; each repeated apply reported changed=0 and failed=0. Post-check was PARTIAL for Herdr, headless target, Tailscale, Docker and node exporter; OS, storage and service identity passed. Host sampled max 69.25 C and swap 0. This is not a full team-node or KVM pass.

## 2026-11-29 research and continuation follow-up

`~/wt-validation/vm/ubuntu24/wt-fuzzer-guest-ekmqz032` is a separate no-network TCG overlay of a provisioned test guest. The benign target built with Clang 18.1.3 and libFuzzer/ASan/UBSan, completed 128 runs and exited 0; host max sampled 55.25 C and swap 0. This is not a KVM or hostile-code isolation pass.

`integrations/codex-resume/` contains an opt-in worker for new dedicated CLI jobs, not the current interactive conversation. Real no-tools tests confirmed one completed job is not rerun, same-session follow-up and a transient systemd job; quota gating and interrupted-dispatch tests used synthetic fixtures. Independent review identified remaining session ownership and check-to-send races. Actual limit exhaustion/reset, reboot and Herdr mapping remain unverified; no production auto-resume or persistent service has been enabled.

A separate unique TCG guest `wt-clean-guest-i_w81kgz` is currently testing the offline Herdr release and headless target after storage, baseline and package steps. Inspect process and private evidence before starting another VM.

## 2026-11-29 offline Herdr, headless and fuzzer follow-up

`~/wt-validation/vm/ubuntu24/wt-clean-guest-i_w81kgz` completed exit 0. Storage, baseline, headless, base/research package, and non-root offline Herdr 0.9.5 checks/applies/repeats completed; all six repeats reported changed=0. Headless target was set but not reboot-tested. The root-run general verify's user-Herdr field was PARTIAL despite successful dedicated unprivileged role; Tailscale, Docker and monitoring remained PARTIAL. A new unique `wt-clean-guest-ckd29kz4` guest is currently testing those scoped steps plus monitoring using a signed Ubuntu offline repository; inspect process/evidence before another VM.

## 2026-11-29 13:18 follow-up

`wt-clean-guest-i_w81kgz` completed: storage, baseline, headless, base/research packages and offline unprivileged Herdr each repeated with changed=0. Headless boot was not tested after reboot; the root-run verification sees a different Herdr home and remains PARTIAL. A new unique `wt-clean-guest-ckd29kz4` QEMU guest is currently running the extended monitoring test using a separate signed offline repository; check running processes before another VM.

`integrations/codex-resume/` is an unenabled experiment for new dedicated CLI jobs. Real harmless tests confirmed thread creation, prompt receipt, completion and normal same-thread follow-up, as well as a transient systemd start and completed-job non-reexecution. Quota-reset behavior and reboot recovery are fixture-tested only; session-level external ownership and check-to-send races remain. It is not applied to the current conversation or any research session.

## Current command-runner Herdr context

On 2026-11-29 the current command runner reported `HERDR_ENV` and `HERDR_PANE_ID` unset. `herdr --skill` was reread; no Herdr pane-control commands were issued from this runner. The visible TUI being in Herdr does not establish the command process's context. Start a new conversation in a genuine pane with environment inheritance before resuming Herdr controls; do not fabricate variables or stop existing daemons.

2026-11-29: `~/wt-validation/vm/ubuntu24/wt-clean-guest-ckd29kz4` completed with host exit 0 and no watchdog stop. Storage, baseline, headless, base/research packages, monitoring and offline non-root Herdr check/apply/repeat completed; each repeat reported changed=0. The guest verification reported `node_exporter_http: PASS`; root-run `user_herdr` remains PARTIAL because it checks another user's home. Maximum sampled temperature was 58.75 C. This was a network-disabled TCG guest, not a KVM, reboot, Tailnet enrollment or real-node test. A new unique Tailscale-inclusive guest is running at `~/wt-validation/vm/ubuntu24/wt-clean-guest-pk0x5ku5`; inspect its process and evidence before starting another.

## 2026-11-29 current-session checkpoint

The former Tailscale-inclusive guest `wt-clean-guest-pk0x5ku5` completed with host exit 0: Tailscale package check/apply/repeat succeeded, apply changed=1 and repeat changed=0; version 1.104.7 was installed. This was not Tailnet enrollment or a connectivity test. Prior seven-step evidence is preserved. Check the current guest run and its evidence before starting another VM.

This command runner verified `HERDR_ENV=1`, reread `herdr --skill` and identified its own working Codex pane via `herdr pane current --current`. This is a current-process observation, not permission to reuse the identifier or proof of a Codex thread UUID. Real authorized peers remain unavailable; see `docs/team-node-handoff.md` for a staged onboarding and integration test plan, not a production-ready release.

`docs/reference-node-observation-review.md` records the 24-hour warning analysis and current KVM permission blocker. Do not identify a historical NVMe by its old device number after reboot. The KVM group is empty and the current user cannot open `/dev/kvm`; TCG does not validate KVM.

The existing uncommitted Codex resume experiment passed six unit tests and a new harmless CLI job received its prompt; repeating the completed job did not add an attempt. Private evidence is under `/tmp/wt-resume-check.FcXTJZ0E`. Actual quota reset, external ownership races, pane-to-thread mapping and reboot recovery remain unverified. The experiment is not enabled for operational sessions. Preserve its uncommitted changes for further review; old prepared state compatibility and delivery races must be resolved before use.

A network-disabled TCG overlay of the Tailscale guest subsequently booted into multi-user.target with graphical.target inactive. After boot, tailscaled and node exporter were enabled and active, metrics returned HTTP 200 and the listener was loopback-only. QEMU exited 0, watchdog did not stop it, and max sampled temperature was 60.875 C. Evidence: `~/wt-validation/vm/ubuntu24/reboot-check-20261129/`. This is not authenticated Tailnet connectivity or Docker reboot validation.

The user subsequently granted `choijiwng` a direct `/dev/kvm` ACL; current-process read and write checks passed. The bounded no-disk/no-network QMP test confirmed KVM enabled and present. Before the independent guest started, the device ACL disappeared and access was denied. Guest preparation is retained under `~/wt-validation/vm/ubuntu24/wt-kvm-isolation-t2u65eff`; the guest was not started. The user was asked to restore ACL access. Verify access immediately before continuing; device ACLs can disappear on device recreation.

After the user restored the ACL, a separate disposable KVM Ubuntu guest booted with two vCPUs, 2 GiB RAM and no NIC. Live QMP confirmed KVM enabled/present; the guest saw only loopback, no IPv4 route or selected host home and management sockets, completed a benign hash and shut down normally. Host result exit 0, no watchdog stop; evidence `~/wt-validation/vm/ubuntu24/wt-kvm-isolation-hmjmgdb1/`. The process exited and the overlay is retained as evidence. This does not prove complete escape resistance, resource enforcement or crash recovery. ACL persistence remains unverified.

## Current operating handoff: scope narrowed

Codex quota auto-resume is excluded by the user. Do not develop, validate, install or enable it. Its pre-existing working-tree changes remain untouched; a private copy is `~/wt-validation/checkpoints/codex-resume-excluded-20261129.patch`. The distributed SQLite queue and thin Herdr wrapper remain preserved experiments; native Herdr Machines and SSH are the selected operational transport, and no new bridge or automatic scheduler is requested. The separate team's participation is required for actual authorized multi-node testing.

Reference host snapshot, 2026-11-29: Ubuntu 24.04; `multi-user.target`; sleep/suspend/hibernate targets masked. Docker, tailscaled and loopback-only node exporter system units active and enabled. The `wt-agent` rootless Docker user unit is active and its daemon reports rootless; lingering is enabled. The administrator's rclone Drive user unit is enabled/active and its personal mount present; research must remain independent of the mount. Tailscale SSH preference is enabled; no ordinary OpenSSH service unit was found in this snapshot. Prior remote SSH evidence exists but no currently authorized peer was tested in this turn. Do not infer reachable remote access from preferences alone. `/srv/wt` exists; preserve current contents. Local fixture backup/restore passed previously; off-host backup/restore is not established.

Observed tools: Herdr 0.9.5 (client/server protocol 22), Codex 0.172.0, Ansible Core 2.21.6, Docker 29.10.1, QEMU 8.2.2, Tailscale 1.104.7, GCC 13.3.0, GDB 15.1 and rclone 1.76.0. The user subsequently ran `./bootstrap.sh research-check` and `./bootstrap.sh research-apply`; the reported apply recap was changed=1, failed=0. Clang 18.1.3 was then observed, the research package audit reported changed=0, and a benign local libFuzzer/ASan/UBSan target completed 128 runs with exit 0. Private evidence: `~/wt-validation/fuzzer-host.J26F337w/`. This is a host-owned harmless target, not isolation evidence.

Both `choijiwng` and `wt-agent` are now members of the existing `kvm` group. Fresh group contexts for each independently opened `/dev/kvm` and initialized a paused no-disk, no-network QEMU with QMP KVM enabled/present. A previous accelerated Ubuntu guest also completed the limited isolation smoke. Running login sessions may still have old supplementary groups; use new login contexts. Device recreation and host reboot persistence have not been tested. `playbooks/kvm-access.yml` and `bootstrap.sh kvm-check/kvm-apply` are opt-in and append only to existing accounts and group; clean-node apply/repeat remains untested.

Full-load qualification remains FAIL TO DEMONSTRATE, not PASS: the earlier 12-worker CPU run covered all 12 logical CPUs for 30 minutes, 16 GiB memory passed, and brief bounded SSD jobs succeeded. GPU continuous compute, sustained SSD/network throughput, all-system mixed load, management responsiveness under load and long-duration thermal/power/throttling measurements remain open. GPU/SSD temperature and management-response fail-closed monitoring, a verified GPU load tool, actual card-specific thresholds and an authorized network peer are missing. Do not run a combined load based only on the existing CPU/memory watchdog. See `docs/reference-node-observation-review.md` for warning analysis and device identity limits.

Clean TCG guest `wt-rootless-install-0wcr8ks0` installed signed Docker repository packages and ran rootless Docker with a normal test user and a no-network container. A separate reboot overlay `wt-rootless-reboot-w8p1r0r2` showed that user's service and container functioning after reboot. Docker CE also enabled and started rootful system Docker on that disposable guest. A further guest manually configured a separate nologin system account with checked subordinate IDs and lingering; its rootless service and no-network container succeeded after reboot (`wt-system-reboot-yq89x4dm`), after an earlier readiness check stopped too early. The rootful side effect, automated subordinate-ID allocation and preservation of pre-existing Docker prevent claiming a safe automated team-node Docker installer. See `docs/team-node.md` and private guest evidence. The seven original stages, Tailscale repeat and earlier headless guest reboot evidence remain preserved.

Team deployment entry point is `docs/team-node-handoff.md`, with detailed role and recovery information in `docs/team-node.md` and `docs/headless.md`. Each owner separately handles authentication and approves their node. After identity and SSH host-key verification, Herdr `machine add` and `--machine` agent commands can be used as described in `docs/herdr-integration.md`. Current saved machine list is empty; no unverified peer was contacted. Test remote task delivery, status, result, follow-up and disconnect recovery only on an authorized pair; inspect ambiguous delivery before any retry. Google Drive off-host restoration and real outage independence remain unverified.

## 2026-11-29 20:35 GPU-only result and handover from Codex

The Codex conversation ran out of usage while supervising the GPU run; Claude Code continued. The 30-minute GPU-only gpu-burn finished `reason=none exit=0`, `GPU 0: OK`, max 72 °C, power-capped at 160 W; see `docs/reference-node-observation-review.md`. The pending codex-resume marker/binary changes were committed after the six unit tests passed. Next required verification identified by the Codex deployment review: execute the manual rootless Docker guide (`docs/team-node.md`) verbatim in a disposable guest, compare rootful Docker state before/after, confirm refusal on conflict, and confirm user-service recovery after reboot.

## 2026-11-29 manual Docker guide verbatim test

The five command blocks in `docs/team-node.md` "Manual rootless Docker setup" were extracted from the file and run unchanged in a disposable TCG guest with the storage-role account shape, then reboot-tested. Both runs passed; rootful Docker state was unchanged and the guide's stop conditions trigger on a second attempt. Evidence: `~/wt-validation/vm/ubuntu24/wt-guide-verbatim-7jja3sk3/`, `wt-guide-reboot-45sl736j/`. Still unverified: real team nodes, Tailscale enrollment, authorized multi-node Herdr, actual Codex quota reset, combined CPU+GPU+SSD load.
