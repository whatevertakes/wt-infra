# wt-infra

WhateverTakes standard research-node environment: Ansible playbooks, a staged `bootstrap.sh`, and operator guides for Ubuntu 24.04 native, headless-capable security-research machines.

**What this release is:** a reviewed, opt-in software baseline that each owner applies to their own Ubuntu machine, plus manual guides for the steps that must stay under owner control (personal logins, Tailscale enrollment, rootless Docker, KVM, Drive).
**What it is not:** an unattended full-node installer, a hardware qualification, or a validated multi-node cluster. See [Verified vs. not yet verified](#verified-vs-not-yet-verified).

## Standard environment

| Area | How it is set up | Effect |
|---|---|---|
| OS | Ubuntu 24.04 native; every playbook refuses other releases | One supported target |
| Accounts | Your personal admin account stays as is; `./bootstrap.sh apply` creates the `wt-agent` system account (`/var/lib/wt-agent`, nologin) only if absent | Research jobs run under a separate identity without your credentials |
| Storage | `/srv/wt` (root:wt-agent 0750). Admin-managed: `infra harnesses tools images`. Root-only 0700: `backups`. wt-agent-writable: `projects workspace datasets artifacts checkpoints state logs tmp` | Separates admin tooling, agent work and backups; no recursive chown; symlinks refused |
| Baseline | `baseline-apply`: masks sleep/suspend/hibernate targets, disables unattended-upgrades automatic reboot | Long runs are not interrupted by sleep or surprise reboots |
| Base packages | `packages-apply`: `ca-certificates curl git jq python3-venv` | CLI prerequisites |
| Research toolchain | `research-apply`: `build-essential cmake clang libclang-rt-dev gdb` | Builds, Clang sanitizers (ASan/UBSan), libFuzzer, debugging |
| Monitoring | `monitoring-apply`: prometheus-node-exporter bound to `127.0.0.1:9100`, lm-sensors, htop | Local metrics and sensors; no port exposed |
| Headless | `headless-apply` (separate opt-in): default boot target `multi-user.target`, kernel `consoleblank=60` via a GRUB drop-in | Runs without a desktop session; an always-connected monitor goes dark after reboot; rollback in [docs/headless.md](docs/headless.md) |
| Tailscale | `tailscale-apply`: Tailscale package from your trusted APT source (pinned 1.104.7 with SHA-256 for offline `.deb`). Enrollment is manual | Private network transport; no keys or ACLs in Git |
| SSH | OpenSSH over Tailscale, owner-managed | Remote shell; host keys verified out of band |
| Herdr | `herdr-apply` (no sudo): pinned Herdr 0.9.5 in `~/.local/bin`, checksum verified, never overwrites a different binary | Agent panes and sessions; Herdr Machines for later multi-node use |
| Codex | Each person installs Codex CLI and runs `codex login` under their own account | No shared AI credentials |
| Rootless Docker | Manual guide for `wt-agent` in [docs/team-node.md](docs/team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account) | Containers without root; existing rootful Docker left untouched |
| QEMU/KVM | Install QEMU yourself; `kvm-apply` adds you and `wt-agent` to the existing `kvm` group | Hardware-accelerated disposable guests |
| Google Drive | Optional personal rclone mount ([docs/headless.md](docs/headless.md)) | Off-node copies of results; research never depends on it |
| Backup | `tools/local-copy.sh backup SRC NEW_DEST` and `restore` | Private local file copy; not off-host disaster recovery |
| Research harness | [examples/local-harness/](examples/local-harness/) | Benign build/fuzz smoke tests in a rootless, network-none container |

## Install on your machine

Prerequisites: Ubuntu 24.04, your own admin account with sudo, a console or other recovery path, and a backup of anything important.

```sh
git clone https://github.com/whatevertakes/wt-infra.git ~/Projects/wt-infra
cd ~/Projects/wt-infra
sudo apt install pipx
pipx install --python /usr/bin/python3 'ansible-core>=2.21,<2.22'
export PATH="$HOME/.local/bin:$PATH"

./bootstrap.sh audit                                               # read-only preflight
./bootstrap.sh check && ./bootstrap.sh apply                       # wt-agent + /srv/wt
./bootstrap.sh packages-check && ./bootstrap.sh packages-apply
./bootstrap.sh baseline-check && ./bootstrap.sh baseline-apply
./bootstrap.sh research-check && ./bootstrap.sh research-apply
./bootstrap.sh monitoring-check && ./bootstrap.sh monitoring-apply
./bootstrap.sh tailscale-check && ./bootstrap.sh tailscale-apply
./bootstrap.sh herdr-check && ./bootstrap.sh herdr-apply
./bootstrap.sh verify
```

Read each `*-check` diff before its `*-apply` and stop on any error; apply steps ask for your sudo password interactively. Then, by hand:

1. Tailscale: `sudo systemctl enable --now tailscaled`, then `sudo tailscale up` with your own account in the team Tailnet; confirm your node identity with the Tailnet admin.
2. Codex and Herdr: `codex login` and `codex login status` as yourself; run `~/.local/bin/herdr` once to finish its onboarding.
3. Rootless Docker for `wt-agent`: follow [the manual guide](docs/team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account) block by block.
4. KVM: `sudo apt install qemu-system-x86 qemu-utils`, then `./bootstrap.sh kvm-check -e wt_kvm_admin_user="$USER"` and `kvm-apply` with the same option; log out and in, then `test -r /dev/kvm && test -w /dev/kvm && echo KVM_OK`.
5. Optional: headless boot (`headless-check` / `headless-apply`) after remote access works; personal Drive per [docs/headless.md](docs/headless.md).

Full runbook with failure handling: [docs/team-node-handoff.md](docs/team-node-handoff.md). Command details: [docs/team-node.md](docs/team-node.md).

## Start personal research

- Keep approved targets and work in `/srv/wt/projects` and `/srv/wt/workspace` (owned by `wt-agent`); keep results in `/srv/wt/artifacts` and `/srv/wt/checkpoints`.
- Build and fuzz untrusted code inside a **rootless Docker container with `--network none` and memory/PID limits**, or a **no-network KVM guest**, never directly on the host. Examples: [examples/local-harness/README.md](examples/local-harness/README.md).
- Drive agents from Herdr panes with Codex under your own login. Only research targets you are authorized to test.
- During long runs watch `sensors`, `htop`, `curl -s 127.0.0.1:9100/metrics`, and `journalctl -k`.

## Connect team nodes later

When a second machine is installed and both owners agree: exchange Tailnet identity and SSH host-key fingerprint privately and verify them, then in Herdr run `herdr machine add SSH_TARGET --label NODE_LABEL` and check `herdr machine status NODE_LABEL --json`. Never connect to a peer just because it is visible on the Tailnet. See [the authorized-pair procedure](docs/team-node-handoff.md#register-and-test-an-authorized-pair) and [docs/herdr-integration.md](docs/herdr-integration.md).

## Verified vs. not yet verified

Software deployment is separate from hardware and distributed-operation qualification.

**Verified (scoped):**
- Clean network-disabled Ubuntu 24.04 guests: storage, baseline, headless, base/research packages, monitoring, Herdr and Tailscale package steps applied, every repeat `changed=0`; a guest reboot brought up the headless target, node exporter and tailscaled.
- Manual rootless Docker guide executed verbatim for a system `wt-agent`, survived a reboot, rootful Docker state unchanged.
- Reference node: KVM-accelerated no-network guest; rootless container with CPU/memory/PID limits and network none; libFuzzer/ASan/UBSan smoke in a guest; local Herdr agent task, result, follow-up and client detach/reattach.
- Reference hardware: 30-minute CPU and mixed CPU/RAM, 16 GiB memtester, short fio, 30-minute GPU-only gpu-burn (0 errors), 24-hour sampled stability observation.

**Not yet verified (future operational work, not blocking this release):** real multi-node Herdr delivery and remote SSH, Tailscale enrollment between team nodes, network throughput, combined full-load and long-duration stress, off-host backup and restore, Herdr server restart recovery, Codex automatic resumption, Claude CLI authentication, guarantees against hostile code.

More: [STATUS.md](STATUS.md), [BLOCKERS.md](BLOCKERS.md), [docs/reference-node-observation-review.md](docs/reference-node-observation-review.md).

## Rules

Never commit tokens, private keys, AI or Tailscale credentials, raw research logs, private host inventories or personal data.
