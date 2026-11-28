# Blockers and approvals

- **BLOCKED: Herdr control from current session.** The official agent skill requires `HERDR_ENV=1` before control commands. Current Codex is outside Herdr. Start a separate authorized agent in a Herdr pane for control and keep existing sessions intact.
- **PARTIAL: privileged memtester.** The first unprivileged run locked only 3962 MiB. The approved root 16 GiB repeat completed with exit 0, no reported failure, no swap or OOM and 61.4°C maximum. It used a writable cgroup.kill watchdog, resource thresholds and a systemd runtime limit. Review kernel and service evidence for the overall node verdict.
- **BLOCKED: full KVM guest validation.** Host validation and read-only listing passed. A signed official Ubuntu image is now running under network-disabled QEMU TCG with a snapshot test, but this does not exercise KVM acceleration; direct /dev/kvm access is unavailable to the current user.
- **BLOCKED: Claude inference.** The account reports logged out. Personal authentication belongs to the account owner.
- **BLOCKED: end-to-end team node deployment.** Current role covers only account/storage; firewall, personal auth, remote connectivity, rootless Docker, Herdr and research harness provisioning are not complete. No clean Ubuntu VM test has been performed.
- **BLOCKED: privileged Ansible apply/check on reference host.** The authorized exact sudo commands do not grant Ansible arbitrary become execution; do not bypass this boundary. No playbook apply was performed.
- `sudo -n -l` shows a NOPASSWD bash rule for the service identity. This is broader than a single `id` invocation, though it does not grant root to `wt-agent`; review whether temporary access should be removed when validation is complete. Do not change sudoers autonomously.

- **PARTIAL: SMART self-test log.** The approved full SMART command reports healthy overall status and zero media errors but exits 4 because the NVMe self-test log command reports Invalid Field. The file-based I/O checks completed; device self-test-log support is not verified.
- **PARTIAL: filesystem warning.** During the RAM test the kernel logged an unclean FAT filesystem warning for a separate Windows-disk partition. Its cause was not established. No repair or disk modification was attempted.
- **PARTIAL: end-to-end SSH observation.** A same-node `tailscale ssh` attempt was refused; this is not evidence that SSH from an authorized remote peer is broken, and no peer-to-reference connection was tested in that attempt. Validate from an authorized second node before claiming a 24-hour SSH round trip.
