# Infrastructure status

This release provides a partial, opt-in Ubuntu 24.04 node bootstrap and an operator guide. It is not an unattended full-node installer or a hardware qualification.

- Storage, baseline, packages, monitoring, user Herdr and Tailscale package steps had scoped apply/repeat tests in disposable TCG guests; a subset was reboot-tested. Real user authentication and complete team-node installation remain open.
- On the reference node two account contexts initialized KVM, and a no-network accelerated guest completed a benign task. Reboot persistence and comprehensive isolation remain unverified.
- Rootless Docker ran on the reference node and on disposable guest accounts, including a guest reboot. The Docker CE package enabled a rootful daemon in the guest; manual setup must preserve the owner's existing state. The end-to-end team-node procedure remains unverified.
- Local Herdr agent delivery, result and follow-up were exercised. Machines and remote agent commands are available; no authorized remote machine was tested.
- CPU and RAM tests and short SSD tests ran, but long-duration maximum GPU, SSD, mixed workload, network throughput and management responsiveness under load are not qualified.
- Personal Drive service and local backup have limited reference tests; off-host restore, outage independence and real-node integration remain open.

See [the operator guide](docs/team-node-handoff.md), [handoff](HANDOFF.md), [blockers](BLOCKERS.md), and [reference node review](docs/reference-node-observation-review.md).
