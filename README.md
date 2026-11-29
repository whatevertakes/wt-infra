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
| SSH | Tailscale SSH, owner-enabled after approved Tailnet enrollment | Remote shell; Tailnet identity and access policy verified |
| Herdr | `herdr-apply` (no sudo): pinned Herdr 0.9.5 in `~/.local/bin`, checksum verified, never overwrites a different binary | Agent panes and sessions; Herdr Machines for later multi-node use |
| Codex | Each person installs Codex CLI and runs `codex login` under their own account | No shared AI credentials |
| Rootless Docker | Manual guide for `wt-agent` in [docs/team-node.md](docs/team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account) | Containers without root; existing rootful Docker left untouched |
| QEMU/KVM | Install QEMU yourself; `kvm-apply` adds you and `wt-agent` to the existing `kvm` group | Hardware-accelerated disposable guests |
| Google Drive | Optional personal rclone mount ([docs/headless.md](docs/headless.md)) | Off-node copies of results; research never depends on it |
| Backup | `tools/local-copy.sh backup SRC NEW_DEST` and `restore` | Private local file copy; not off-host disaster recovery |
| Research harness | [examples/local-harness/](examples/local-harness/) | Benign build/fuzz smoke tests in a rootless, network-none container |

## Install on your machine (AI-first)

Prerequisites: native Ubuntu 24.04 LTS, your own administrator account with sudo, a recovery console, a backup of important data, and approved access to the team repository and Tailnet. Run the setup as your **personal Ubuntu user**, not root or `wt-agent`. Skip installations and logins that are already working; review existing settings before changing them.

### 0. Sign in using Firefox

On the Ubuntu desktop, sign in to [Google](https://accounts.google.com/), [ChatGPT](https://chatgpt.com/) and [GitHub](https://github.com/). Confirm that you can open [wt-infra](https://github.com/whatevertakes/wt-infra). Browser login does not authenticate the CLIs automatically.

### 1. Prepare the personal CLI environment

Open a terminal (Ctrl+Alt+T).

```sh
lsb_release -ds
sudo -v
df -h /
sudo apt update
sudo apt install git curl ca-certificates gh pipx
```

Authenticate GitHub as yourself. If already authenticated with the intended account, retain that login. Review any existing Git credential helper before configuring it.

```sh
gh auth status
# If not already authenticated:
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git --hostname github.com
gh auth status
```

Install Codex using the [official CLI instructions](https://learn.chatgpt.com/docs/codex/cli). If already installed, check its version instead. Download and inspect the official installer before executing it as yourself (no sudo).

```sh
installer=$(mktemp)
curl -fsSL https://chatgpt.com/codex/install.sh -o "$installer" && less "$installer"
# After reviewing the downloaded script:
sh "$installer"
rm -f "$installer"
export PATH="$HOME/.local/bin:$PATH"
codex --version
```

Follow the installer's PATH instructions if needed. Sign in to Codex using your own ChatGPT account:

```sh
codex login
codex login status
```

Keep OAuth credentials private; never paste login codes, tokens or authentication files into an AI prompt or the repository.

### 2. Download wt-infra and install its pinned Herdr

```sh
git clone https://github.com/whatevertakes/wt-infra.git ~/Projects/wt-infra
cd ~/Projects/wt-infra
git rev-parse HEAD
pipx install --python /usr/bin/python3 'ansible-core>=2.21,<2.22'
pipx ensurepath
export PATH="$HOME/.local/bin:$PATH"
ansible-playbook --version
./bootstrap.sh audit
./bootstrap.sh verify
./bootstrap.sh herdr-check
```

Confirm the checkout is the team-approved revision, review the audit and Herdr check, then run:

```sh
./bootstrap.sh herdr-apply
~/.local/bin/herdr --version
```

Use this existing checksum-pinned Herdr installer, not a separate upstream install. An initial `PARTIAL` result is not a pass; it is expected for not-yet-configured components. If a check or apply fails, stop and inspect the error.

### 3. Enable Tailscale SSH and move to your laptop

If a trusted Tailscale APT source is not already configured, use the [official Ubuntu 24.04 repository instructions](https://pkgs.tailscale.com/stable/#ubuntu-noble) to add only its signing key and repository; do not run a second package installer. On a fresh node without existing Tailscale source files:

```sh
sudo mkdir -p --mode=0755 /usr/share/keyrings
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg | sudo tee /usr/share/keyrings/tailscale-archive-keyring.gpg >/dev/null
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.tailscale-keyring.list | sudo tee /etc/apt/sources.list.d/tailscale.list
sudo apt update
apt-cache policy tailscale
```

Review existing APT sources instead of overwriting them. Install via the existing playbook:

```sh
./bootstrap.sh tailscale-check
```

After reviewing the plan:

```sh
./bootstrap.sh tailscale-apply
sudo systemctl enable --now tailscaled
sudo tailscale up
tailscale status
```

Complete the browser login with your own approved team identity. If already enrolled in the correct Tailnet, retain that enrollment. Confirm the device identity and Tailnet policy with the administrator: access to TCP 22 and a Tailscale SSH rule must permit your authorized source device and non-root Ubuntu user. Do not broaden the policy to all team machines. From the local console (enabling Tailscale SSH can interrupt an existing SSH connection to the Tailscale IP):

```sh
sudo tailscale set --ssh
echo "ssh $(whoami)@$(tailscale ip -4)"
```

Install Tailscale on your [Windows](https://tailscale.com/download/windows) or [macOS](https://tailscale.com/download/mac) laptop, sign in to the approved Tailnet, and run the printed SSH command in your laptop terminal. Verify the expected host identity and do not bypass host-key or authorization checks. Tailscale SSH manages server-side SSH authentication; a separate OpenSSH server is not required. See [Tailscale SSH](https://tailscale.com/docs/features/tailscale-ssh).

In the remote shell, confirm you are on your own Ubuntu node:

```sh
whoami
hostname
lsb_release -ds
cd ~/Projects/wt-infra
export PATH="$HOME/.local/bin:$PATH"
codex login status
```

Do not proceed to headless mode until the remote connection and local recovery path work.

### 4. Start Herdr and Codex

From the repository in the laptop's SSH session:

```sh
~/.local/bin/herdr
```

Complete Herdr onboarding as your personal user. In a Herdr pane:

```sh
cd ~/Projects/wt-infra
export PATH="$HOME/.local/bin:$PATH"
test "${HERDR_ENV:-}" = 1 && echo HERDR_OK
codex
```

Paste this onboarding prompt into Codex:

> I am a WhateverTakes team member. Read README.md, docs/team-node.md and docs/team-node-handoff.md. Check the current host and guide me through the remaining standard installation using the existing bootstrap.sh commands. GitHub, Codex, Ansible, Herdr and Tailscale SSH were prepared first; verify them rather than reinstalling or re-enrolling them. Run each check, explain the changes and wait for my approval before applying. I enter passwords and complete personal authentication myself. Preserve personal files, credentials, existing services and the working SSH connection. Do not alter the repository, bypass isolation, reboot, or change access policies without explicit approval. Report actual test results and remaining limitations.

### 5. Apply the remaining standard environment

With Codex assisting, run the following **one command at a time** in a normal Herdr shell pane. Read each check result and approve it before its corresponding apply. Apply commands ask for sudo authentication interactively; enter passwords yourself, never in chat.

```sh
./bootstrap.sh audit
./bootstrap.sh check
./bootstrap.sh apply
./bootstrap.sh packages-check
./bootstrap.sh packages-apply
./bootstrap.sh baseline-check
./bootstrap.sh baseline-apply
./bootstrap.sh research-check
./bootstrap.sh research-apply
./bootstrap.sh monitoring-check
./bootstrap.sh monitoring-apply
./bootstrap.sh verify
```

Herdr and Tailscale package installation already ran in steps 2–3; do not repeat them unless a check identifies a problem. Keep the existing playbooks and use their check/apply workflow. Stop on any error.

Then complete the remaining owner-controlled steps:

1. Rootless Docker for `wt-agent`: follow [the manual guide](docs/team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account) block by block.
2. KVM: `sudo apt install qemu-system-x86 qemu-utils`, then `./bootstrap.sh kvm-check -e wt_kvm_admin_user="$USER"` and, after review, `./bootstrap.sh kvm-apply -e wt_kvm_admin_user="$USER"`. Log out and in (use a fresh session, including Herdr if necessary), then `test -r /dev/kvm && test -w /dev/kvm && echo KVM_OK`. Verify service-account access and an actual guest separately.
3. Optional: headless boot (`headless-check` / `headless-apply`) only after remote access works; personal Drive per [docs/headless.md](docs/headless.md). Reboot manually in a safe maintenance window, after saving work and stopping active jobs.
4. Run `./bootstrap.sh verify` again and verify the actual SSH connection, Codex login, rootless container, KVM guest and post-reboot services as applicable. A successful verify command alone is not proof of isolation or complete provisioning.

Full runbook with failure handling: [docs/team-node-handoff.md](docs/team-node-handoff.md). Command details: [docs/team-node.md](docs/team-node.md). This AI-first onboarding order has not yet been validated end to end on a new team node.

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
