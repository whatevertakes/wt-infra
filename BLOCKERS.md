# Remaining validation and access

- Full Load qualification is incomplete. Safe long-duration GPU and whole-system testing needs suitable load tools, independent fail-closed monitoring and device-specific thresholds. Network throughput also requires an authorized peer.
- Real team-node deployment and Herdr Machines integration require the participating owners, individually authenticated accounts and verified SSH identities. Existing users, data and Docker configuration require review before changes.
- Rootless Docker has worked on the reference node and in scoped disposable guests. Docker CE enabled rootful units in a guest; the manual procedure and existing-state preservation have not been validated end to end on an actual team node.
- KVM acceleration was exercised on the reference node, but group membership and required services have not been rechecked after the latest host reboot or device recreation.
- Local fixture backup/restore was exercised; off-host backup, restoration and a real Drive outage remain unverified.
- The reference SSD reported healthy overall status but its self-test log returned Invalid Field. A separate FAT unclean-unmount warning remains unresolved. Neither was repaired automatically.

See [the handoff](HANDOFF.md), [node review](docs/reference-node-observation-review.md), and [team-node guide](docs/team-node-handoff.md). Never put machine-specific raw logs or credentials in the repository.
- Team ownership, machine inventory and current tailnet policy require live administrator confirmation. The integration documentation is not evidence of deployment.
- The current reference node now has noninteractive root sudo for choijiwng and wt-agent. Team account automation was tested in a disposable Ubuntu container; real team-node application, reboot and effective AI CLI session behavior remain open.
