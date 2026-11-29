# Team node bootstrap (partial, not a complete provisioning release)

Run on a freshly installed Ubuntu 24.04 machine after the owner completes personal authentication and reviews the repository. No personal login, disks, Windows partitions, firmware, firewall, Tailscale policy, package holds, or reboot is managed by this entry point. Baseline apply masks sleep targets and disables unattended automatic reboot; monitoring apply installs local monitoring packages. Review each check before apply. Headless boot is separately opt-in with `headless-check` and `headless-apply`. The operator supplies any Ansible privilege authentication interactively; never put credentials in Git.

Install Ansible Core 2.21 in your own user environment (for example via pipx), then from this checkout:

```sh
./bootstrap.sh audit
./bootstrap.sh check
./bootstrap.sh apply
./bootstrap.sh packages-audit
./bootstrap.sh packages-check
./bootstrap.sh packages-apply
./bootstrap.sh baseline-check
./bootstrap.sh baseline-apply
./bootstrap.sh monitoring-check
./bootstrap.sh monitoring-apply
./bootstrap.sh verify
./bootstrap.sh herdr-check
./bootstrap.sh herdr-apply
```

The read-only `packages-audit` reports the selected and missing packages without installing them or using become. The opt-in package step installs only `ca-certificates`, `curl`, `git`, `jq`, and `python3-venv` from the node’s configured APT repositories; it requires an existing APT lists directory, does not request an index refresh, does not auto-install Ansible module dependencies, and suppresses package-hook service starts. It does not install recommended packages. APT may install or upgrade dependencies: inspect the check output and repository configuration before applying. Package versions are not pinned, and this is not a research toolchain. The read-only package audit ran on the reference node with `changed=0`; the install step was subsequently checked, applied and repeated in a clean network-disabled Ubuntu TCG guest using a signed offline repository; repeat reported changed=0. This does not establish full node provisioning.

The optional local research toolchain is a separate step, intended for a disposable guest or otherwise approved environment after the operator reviews isolation. Run `./bootstrap.sh research-audit` for a non-privileged installed-package report, then `research-check` and `research-apply` only with appropriate operator authorization. It selects Ubuntu 24.04's `build-essential`, `cmake`, `clang`, `libclang-rt-dev` and `gdb` for builds, Clang analysis and sanitizer/fuzzer runtime, and debugging. The step requires an existing APT lists directory, does not request an index refresh or auto-install Ansible module dependencies, and uses configured repositories without version pins; review sources, licenses and the complete APT plan, including dependencies. The role neither creates an isolation boundary nor mounts credentials, sets resource limits, enrolls networking, or configures personal accounts. It must not be taken as permission to run untrusted programs on the host. The package step was subsequently checked, applied and repeated in a clean network-disabled Ubuntu TCG guest using a signed offline repository; repeat reported changed=0. LLVM fuzzing, a full node installation and KVM remain untested. The package audit can report installed packages but cannot guarantee that repository candidates are available.

Audit reports detected capabilities. Verify checks the OS, service-account presence, storage root, boot target, selected service states, the pinned user-level Herdr executable checksum, command presence for optional team and research tools, and the loopback metrics endpoint. Command presence does not check login or authorization. These checks do not assert a complete node or prove end-to-end SSH, guest safety or container isolation. Check previews the optional service account and `/srv/wt` storage role. Apply only manages that role: service user/group if absent and directory metadata, with no recursive ownership changes. Existing accounts are not rewritten. A fresh node check cannot simulate ownership after creating a not-yet-existing user; inspect the resulting plan and repeat after provisioning. The Herdr commands install the pinned official release in the invoking non-root user’s `~/.local/bin`, validate its SHA-256 and refuse to overwrite a different existing executable. An existing matching binary is kept without another download; the immediate parent and binary directories are checked for symlinks or non-directories. The operator must ensure other path ancestors are trusted and not concurrently modified. They do not start or control sessions. Fresh-directory and repeat runs have been tested on the reference host, not on a clean node. The fixed `/srv/wt` is the agreed storage layout, not a block-device path. Agent identity is configurable through Ansible variables. Existing administrator-managed and agent-writable paths are checked for symlinks, but do not use this role on untrusted, concurrently modified paths.

**Not implemented by this entry point:** Tailscale enrollment, firewall, Docker/rootless setup, KVM packages and isolation, Herdr session configuration, agent authentication, research harness, reboot validation, or 24-hour validation. The existing opt-in playbooks separately cover parts of the baseline, monitoring and headless mode; read their documentation before applying. Scoped clean-VM checks have been run as described below; end-to-end team node provisioning has not been verified. Do not describe a successful audit or storage role as a fully provisioned node.

## Fresh guest evidence

A network-disabled Ubuntu 24.04 cloud-image guest was booted under QEMU TCG on the reference machine. In the first run, preflight and storage check/apply succeeded and a second apply reported `changed=0`. The original post-check failed because the cloud-init process had no `HOME` environment variable. The post-check and Herdr role now use Ansible's `user_dir` fact; the corrected clean guest executed the post-check successfully and both storage and baseline repeat applies reported `changed=0`. The restored-snapshot retest also completed with both repeated applies at `changed=0` and the post-check command exiting zero. This does not mean all individual node requirements passed. This is evidence for the account/storage role, not full node provisioning or KVM acceleration.

The baseline and audit playbooks accept `wt_agent_user`, `wt_agent_group` (baseline), and `wt_storage_root` overrides. The allowed storage root is a direct child of `/srv` for safety. The initial storage role currently fixes the root at `/srv/wt`; customizing the root requires completing and testing that role first. These entry points do not yet install or configure rootless Docker, enroll Tailscale, authenticate accounts, or provision a complete research node.

See [clean Ubuntu guest validation](validation-vm.md) for the reference test method and its limitations.

## Local backup and restore

For a manually selected, quiescent project directory, `tools/local-copy.sh backup SOURCE NEW_DESTINATION` and `tools/local-copy.sh restore SNAPSHOT NEW_DESTINATION` invoke the installed `rsync` locally. Destination must not exist, its parent must exist, and overlapping paths and sources containing nested mounts are refused. Mount layout must remain trusted and unchanged during the copy; the operator must verify that the source itself and destination parent are local, because the script does not detect a source or destination located on Drive or another remote mount. Existing content is never deleted; a failed copy is retained for inspection. Use a private destination parent and review source content before copying: rsync preserves timestamps and symlinks but copies without preserving permission bits; the restrictive umask makes newly created entries private. It does not encrypt or filter credentials. Do not follow untrusted restored symlinks. This is a file copy, not a database-consistent snapshot, remote/off-host backup, automatic schedule or proof of disaster recovery. Test independent hashes and application consistency for real data. A small temporary-directory backup and restore passed content comparison and existing-destination/overlap refusal checks on the reference node; no personal or research data was copied.

## Combined offline guest validation

On 2026-11-29, one fresh, network-disabled Ubuntu 24.04 TCG guest used the verified signed offline Ubuntu repository to run storage, baseline, base packages and research packages in sequence. All four check/apply/repeat steps exited 0; each repeated apply reported `changed=0` and `failed=0`. Post-check execution exited 0 but reported user Herdr, headless target, Tailscale, Docker and node exporter as PARTIAL. OS, storage and service identity were PASS. The host watchdog reported exit 0, max sampled 69.25 C and no swap use. This is a scoped software-emulated guest result, not a complete team node, KVM test or real connectivity validation.

## Offline Herdr and headless guest validation

On 2026-11-29 a separate Ubuntu TCG guest ran storage, baseline, headless, base/research package and user-level Herdr check/apply/repeat. The headless target was set to `multi-user.target` without reboot; repeat reported changed=0. A checksum-pinned local Herdr 0.9.5 artifact was installed as the guest's unprivileged user, its checksum rechecked before execution, and repeat reported changed=0. The general post-check ran as root and therefore its user-level Herdr field remained PARTIAL; the dedicated unprivileged role logged the version. This does not validate a reboot, Tailscale, Docker, monitoring or a complete team node.

## Tailscale package preparation

`./bootstrap.sh tailscale-audit` reports package presence without privilege or enrollment. `tailscale-check` and `tailscale-apply` are opt-in previews and package installation, respectively, using the operator's configured trusted APT source. The step does not enroll a Tailnet, collect credentials, modify ACLs or request a service start; conventional service-start hooks are suppressed through `policy_rc_d` during APT; package scripts may have other effects. The step refuses masked units, pre-existing administrator service paths on an uninstalled node, and an explicit version change to an existing installation; other package scripts and dependencies can still have effects. Dependencies may change and versions follow the selected source unless explicitly pinned with `wt_tailscale_package`. The audit ran on the reference host with changed=0. Never treat package presence as node registration.

For a network-disabled amd64 guest, `wt_tailscale_offline_deb` selects the pinned 1.104.7 package in `vars/tailscale-release.yml`. The role checks its SHA-256 before APT reads it; dependencies still come from the guest's configured APT source. On the reference node the package hash matched the signed Tailscale repository index, and the repository key matched the key served by the official Tailscale package endpoint. A clean Ubuntu TCG guest (`wt-clean-guest-pk0x5ku5`) completed check, apply and repeat; apply changed=1 and repeat changed=0, with host exit 0 and no watchdog stop. This is package installation and provenance evidence, not account enrollment or remote connectivity. Use only a trusted, non-concurrently-modified artifact path.

On 2026-11-29, a fresh network-disabled Ubuntu TCG guest (`wt-clean-guest-ckd29kz4`) completed storage, baseline, headless, base and research package, monitoring and unprivileged offline Herdr steps. Every repeat apply reported changed=0; the verification reported `node_exporter_http: PASS`, and the host runner exited 0 without a watchdog stop. The headless target was not reboot-tested; this does not validate KVM, Docker, Tailscale enrollment or a real team node.

The later Tailscale-inclusive `wt-clean-guest-pk0x5ku5` run completed with host exit 0; all eight scoped repeat applies reported changed=0. A separate overlay of that guest was booted again without a NIC: `multi-user.target` was active, `graphical.target` inactive, and both `prometheus-node-exporter` and `tailscaled` were enabled and active. Metrics returned HTTP 200 on the loopback-only listener. QEMU exited 0 without a watchdog stop; the network-online wait timed out before the guest continued. This is a TCG reboot and unauthenticated daemon-start check, not Docker installation, KVM, Tailscale enrollment, remote connectivity or a full team-node deployment. Private evidence is under `~/wt-validation/vm/ubuntu24/reboot-check-20261129/`.

## KVM account access

After creating the service account and installing the node's KVM prerequisites, a node owner can preview and apply membership of the existing `kvm` group for both the explicit operator and service user:

```sh
./bootstrap.sh kvm-check -e wt_kvm_admin_user=OPERATOR
./bootstrap.sh kvm-apply -e wt_kvm_admin_user=OPERATOR
```

Replace `OPERATOR` with the local account name. The playbook refuses missing accounts or an absent `kvm` group and appends membership without removing existing supplementary groups. Membership grants the ability to use `/dev/kvm`; it does not grant sudo, and it is not a boundary between guests and their owning host process. Existing sessions need refreshed group membership; check new processes and device ownership with `id -nG`, `getent group kvm`, `ls -l /dev/kvm`, and `test -r /dev/kvm && test -w /dev/kvm`. Verify both accounts and again after a reboot or device recreation. It has been syntax-checked and checked without privilege against existing members on the reference node; clean-node apply and reboot have not yet been validated.
