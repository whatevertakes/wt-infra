# Scope and acceptance

Initial reference node has UFW, Tailscale, rootful and rootless Docker, KVM/libvirt, a restricted wt-agent account and /srv/wt. The reference smoke tests were performed manually; these playbooks have not yet been executed on the reference node.

v0.1 does not bootstrap a blank node. Audit all nodes first. The configuration playbook requires existing wt-agent and /srv/wt; stop research services during an actual privileged configuration run. It does not install packages, change networking, add privilege, change boot targets, allocate CPU/RAM, or manage Docker/VMs. No automatic application from Git.

Remaining: account/subuid provisioning with collision checks, firewall migration and recovery, rootless lifecycle and actual cgroup limits, VM guest boot and network isolation, backup and restore, monitoring, headless reboot, cross-node connectivity. EFI/RTC repair and held packages are separate maintenance decisions. Keep credentials local and research workloads within authorized targets.

Acceptance: syntax check both playbooks, run audit locally, run configure in check/diff mode, review all proposed changes. Actual apply requires administrator approval; repeat dry run to check idempotency after apply. An audit result is evidence, not an automatic PASS.
