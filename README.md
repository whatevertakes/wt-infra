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
