# Infrastructure status

This release provides a partial, opt-in Ubuntu 24.04 node bootstrap and an operator guide. It is not an unattended full-node installer or a hardware qualification.

- Storage, baseline, packages, monitoring, user Herdr and Tailscale package steps had scoped apply/repeat tests in disposable TCG guests; a subset was reboot-tested. Real user authentication and complete team-node installation remain open.
- On the reference node two account contexts initialized KVM, and a no-network accelerated guest completed a benign task. Reboot persistence and comprehensive isolation remain unverified.
- Rootless Docker ran on the reference node. The manual guide in `docs/team-node.md` for the standard `wt-agent` system account was executed verbatim in a disposable TCG guest, survived a reboot, and left the pre-existing rootful Docker state unchanged. Docker CE packages enable a rootful daemon, so Docker remains a reviewed manual step, not a bootstrap stage.
- Local Herdr agent delivery, result and follow-up were exercised. Machines and remote agent commands are available; no authorized remote machine was tested.
- 30-minute CPU (12 workers) and mixed CPU/RAM, 16 GiB memtester, short SSD fio and a 30-minute GPU-only gpu-burn (0 errors, max 72 °C) passed with scoped caveats; a 24-hour sampled observation completed. Combined maximum load, long-duration SSD, network throughput and management responsiveness under load are not qualified.
- Personal Drive service and local backup have limited reference tests; off-host restore, outage independence and real-node integration remain open.

See [the operator guide](docs/team-node-handoff.md), [handoff](HANDOFF.md), [blockers](BLOCKERS.md), and [reference node review](docs/reference-node-observation-review.md).

- Team accounts and optional wt-agent sudo: disposable Ubuntu container first/repeat apply, identity preservation, noninteractive sudo and simulated failure restoration tested. Real team-node application and reboot remain unverified. The AI CLI profile has temporary-home tests and Codex app-server configuration read evidence; effective agent sessions, Claude, Herdr, resume and child propagation remain unverified. Tailnet policy, 4×3 SSH and remote Herdr have not been validated.
