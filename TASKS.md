# Remaining operating checks

- Qualify the reference node under sustained GPU and mixed maximum load with an independent fail-closed monitor and device-specific limits; record CPU, memory, SSD and GPU outcomes and management responsiveness.
- In a coordinated reboot window, verify both intended KVM users and the node's required services after restart.
- Test the complete team-node procedure on an authorized clean node, including existing-Docker preservation and failure recovery.
- With authorized team participants, verify SSH identity and Herdr Machines delivery, results, follow-up and reconnect; measure network throughput against an approved peer.
- Test off-host backup and independent restore, and Drive outage independence in a disposable environment.

Do not infer a PASS from package presence or a prior scoped test. See [HANDOFF.md](HANDOFF.md) for scope and [the team-node guide](docs/team-node-handoff.md) for commands.
