# wt-infra

WhateverTakes research infrastructure and node provisioning.

## v0.1 — local-first baseline

Ubuntu 24.04 native nodes; headless-first; administrator runs Ansible via pipx. No fixed CPU/RAM allocation. Existing personal credentials, disks, EFI, Tailscale ACLs and rootful Docker are preserved.

```bash
pipx install --python /usr/bin/python3 'ansible-core>=2.21,<2.22'
export PATH="$HOME/.local/bin:$PATH"
ansible-playbook playbooks/audit.yml -K
ansible-playbook playbooks/configure.yml --check --diff -K -e wt_apply_base=true
```

The audit is read-only (including in check mode). The configure playbook is deliberately opt-in, manages only the existing service account's storage layout, sleep masks and unattended-upgrades automatic reboot policy, and requires an existing wt-agent account. Review the dry run before any real apply. Run as your own administrator account, not as wt-agent.

Actual apply (only after review):
```bash
ansible-playbook playbooks/configure.yml -K -e wt_apply_base=true
ansible-playbook playbooks/audit.yml -K
```

Do not store tokens, private keys, AI credentials, Tailscale keys, raw research logs, or private host inventory in Git.

See [scope and validation](docs/scope.md).

## Local monitoring

On the reference node, Node Exporter 1.7.0, lm-sensors and htop were installed manually and the loopback metrics endpoint was verified. The new playbook codifies that configuration. It does not install a central Prometheus, Grafana or Alertmanager, open firewall ports, or change Tailscale policy.

```bash
ansible-playbook playbooks/monitoring.yml --syntax-check
ansible-playbook playbooks/monitoring.yml --check --diff -K -e wt_apply_monitoring=true
```

The initial dry run is intended for the already provisioned reference node. On a fresh node, check mode cannot fully predict service activation or new directory contents. Review package changes and existing service overrides before a separately approved actual apply. The playbook replaces the exporter ExecStart arguments with the WT loopback-only configuration; review existing custom exporter arguments before use.

After approved apply, verify the exporter is active and enabled, the only port 9100 listener is 127.0.0.1, and the metrics endpoint responds. Full cross-node monitoring and alerts are not implemented yet.

## Headless boot

The reference node passed a manual reboot into multi-user.target and remote SSH access without local login. The optional personal Google Drive mount also passed a reboot and directory-listing check. The playbook sets only the future boot target; it does not change UEFI, stop the GUI, reboot, install rclone or manage personal credentials.

```bash
ansible-playbook playbooks/headless.yml --syntax-check
ansible-playbook playbooks/headless.yml --check --diff -K -e wt_apply_headless=true
```

See [headless scope, recovery and optional Drive runbook](docs/headless.md). Review the dry run before any real apply. Continuous Drive availability and fresh-node provisioning remain unverified.

## Team node bootstrap (partial)

`./bootstrap.sh audit` runs an unprivileged hardware and OS preflight. `check`, `apply`, and `verify` are available for the initial account/storage role; `herdr-check` and `herdr-apply` manage a pinned user-level Herdr binary; they do not yet provision a complete research node. Review [the team node guide](docs/team-node.md), [staged onboarding and integration runbook](docs/team-node-handoff.md), [status](STATUS.md), and [blockers](BLOCKERS.md) first. Selected stages passed in clean TCG guests; complete deployment remains unverified.
