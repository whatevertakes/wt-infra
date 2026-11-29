# Team node: staged onboarding and first integration test

This is a staged operator runbook, not a one-command production release. The operator owns the Ubuntu 24.04 machine, reviews each plan, and keeps an independent recovery path and backups. Existing personal accounts and data must not be copied into the research account or committed to this repository. The package, service and headless changes below can affect an existing system; review `team-node.md` and `headless.md` first. Actual team-node deployment, rootless Docker setup, post-reboot behavior and cross-node Herdr are not yet verified.

## Prepare each machine

1. Obtain the reviewed repository through the team's authorized access channel and check out the exact commit agreed with the operator. Install Ansible Core 2.21 in the operator's user environment as described in `team-node.md`. The owner retains their existing account, credentials and data.
2. From the repository, run `./bootstrap.sh audit` and `./bootstrap.sh verify`. Save their output in a private local location after checking it for sensitive details. A PARTIAL result is not a pass. Confirm available disk space, backup and console access; inspect existing Tailscale, Docker and monitoring services and package sources before changing them.
3. Preview and review each applicable step, then apply it. The commands require interactive become authentication. Check mode on a new node cannot fully predict effects of an account that does not yet exist. Stop on any error and retain output; do not continue blindly.

```sh
./bootstrap.sh check
./bootstrap.sh apply
./bootstrap.sh packages-check
./bootstrap.sh packages-apply
./bootstrap.sh baseline-check
./bootstrap.sh baseline-apply
./bootstrap.sh monitoring-check
./bootstrap.sh monitoring-apply
./bootstrap.sh herdr-check
./bootstrap.sh herdr-apply
./bootstrap.sh verify
```

The baseline masks sleep targets and disables unattended automatic reboot; monitoring changes the node exporter configuration and can restart that service. These actions require the owner's review. The optional research packages use `research-check` and `research-apply`. After the operator and service accounts and the KVM group exist, preview and apply `./bootstrap.sh kvm-check -e wt_kvm_admin_user=LOCAL_USER` and `./bootstrap.sh kvm-apply -e wt_kvm_admin_user=LOCAL_USER`, substituting the existing local administrator name; refresh both user sessions and test access. Headless mode is a separate opt-in: verify recovery console and remote connectivity first, then use `headless-check` and `headless-apply`; do not reboot an active research node. See `headless.md` for rollback.

## Accounts, connectivity and runtime

- Each person installs and signs into Codex under their own account using the supported installation instructions, then runs `codex login` and `codex login status`. Do not share authentication files or tokens. Run `~/.local/bin/herdr` as that user and follow its onboarding; installation alone does not authenticate Codex or create a persistent remote service.
- The Tailscale package step uses an already configured, trusted APT source: `./bootstrap.sh tailscale-check` then `./bootstrap.sh tailscale-apply`. The owner must separately start/enable the daemon if appropriate for that machine and enroll it in the team's approved Tailnet using their own account and the organization's policies. Confirm the resulting identity with the Tailnet administrator before any peer connection. Package installation is not enrollment or node registration. [Tailscale documentation](https://tailscale.com/docs/how-to/quickstart).
- Rootless Docker is not installed by this repository. A clean guest test found that Docker CE packages can enable rootful Docker service and socket even when package hooks do not start them; inspect the existing setup and the boot-time effect before installation. Do not assume suppression of package starts also disables boot activation. Follow the verified [manual rootless Docker setup for `wt-agent`](team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account), which wraps [Docker's rootless setup](https://docs.docker.com/engine/security/rootless/) for the dedicated research user, reviewing existing Docker configuration and subordinate UID/GID allocations first. Do not disable or replace an existing daemon merely to make this test pass. As that user, check `docker context ls`, `docker info`, and `systemctl --user status docker`; ensure the client actually uses the intended rootless socket and server reports rootless mode. Configure user-service persistence only with the owner's approval, and verify it after a real reboot. A running daemon alone does not prove isolation.
- Check `ls -l /dev/kvm`, `id -nG`, and `test -r /dev/kvm && test -w /dev/kvm` as the research user. If access is missing, the administrator must explicitly decide whether to grant the device's group; membership provides access to KVM. Start a fresh login after any group change. Do not infer KVM isolation from a TCG guest.

## Personal Drive and local results

Each person configures their own Google Drive access and keeps OAuth credentials in their own account. Follow the optional personal setup and verification in `headless.md`; do not copy the reference node's rclone configuration. Keep active research and checkpoints on local storage so work does not depend on Drive. The local file backup/restore procedure in `team-node.md` has a small fixture test; it is not an off-host recovery test. The team must agree a private off-host destination and independently test a restore before relying on it.

## Register and test an authorized pair

Registration is currently a manual team record, not an implemented registry. The owner and coordinator exchange the node name, owner, approved purpose, verified Tailnet identity, SSH host-key fingerprint, SSH user, Herdr version, maintenance contact and approval scope through an agreed private channel. Do not include tokens, private keys, personal data, or raw diagnostic logs. The coordinator verifies the fingerprint with the owner independently and records the approved pair and time. Only then configure SSH and Herdr's saved machine profile using Herdr's current documentation and `herdr --skill`; both servers must be compatible. For a verified SSH target, the owner may run `herdr machine add SSH_TARGET --label NODE_LABEL` and complete any interactive checks. Machine add can prepare a remote installation or start a server, so agree those effects with its owner. Verify `herdr machine list --json` and `herdr machine status NODE_LABEL --json` before using `herdr --machine NODE_LABEL agent list`. Remote API forwarding requires a running compatible server. No unknown Tailnet peer is authorized by visibility alone.

In a genuine Herdr pane, check `test "${HERDR_ENV:-}" = 1`, read `herdr --skill`, and discover the authorized remote machine's own live pane/agent IDs. Do not reuse IDs from another server. Use a dedicated test agent and harmless unique marker. Record the initial remote state, submit one prompt, observe status and the marker in the result, then issue one follow-up. On disconnect or timeout, reconnect and inspect the remote agent, its output and actual effects before taking any further action. Never automatically resend an ambiguous submission. Repeat with a deliberately interrupted disposable task only after agreeing the test and recovery method with the remote owner. These steps are a test plan, not evidence of distributed delivery or exactly-once execution.

## Validation, monitoring and recovery

After setup, rerun `./bootstrap.sh verify`, inspect `systemctl status tailscaled prometheus-node-exporter`, the relevant user Docker service and `journalctl` logs locally. The exporter is bound to loopback; remote collection is not configured. The verify playbook's system Docker check does not validate a rootless user daemon. Record individual outcomes and unresolved failures privately. Once a safe reboot window and console recovery are agreed, reboot manually and repeat these checks, verifying network access and the selected boot target from an authorized second device. Do not claim a node is ready for shared research until authenticated peer delivery, isolation and recovery have actually passed.

On failure, preserve output and identify which step changed the system before retrying. Package application can change dependencies; a failed apply is not an automatic rollback. For headless rollback use the previously recorded boot target as described in `headless.md`. Do not delete accounts, data, sockets or agent locks to force recovery. Tailscale reauthentication, machine profiles and access policies belong to their respective owners. Restore from an independently verified backup when required; `tools/local-copy.sh` is only a local file-copy aid, not a disaster-recovery system.
