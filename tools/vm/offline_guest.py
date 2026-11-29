#!/usr/bin/env python3
"""After observer review, test committed repo in a new isolated Ubuntu TCG guest."""
import argparse
import datetime
import fcntl
import glob
import hashlib
import os
import re
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[2]
ASSETS = Path.home() / 'wt-validation/vm/ubuntu24'
sys.path.insert(0, str(REPO / 'tools/step10'))
from common import require_completed_observation

GUEST = r'''#!/bin/bash
exec > /dev/ttyS0 2>&1
set -u
printf '\nWT_VM_TEST_BEGIN\n'
mkdir -p /opt/wt-offline /opt/wt-ansible
tar -xf /mnt/wtseed/repo.tar -C /opt/wt-offline || exit 1
tar -xf /mnt/wtseed/ansible.tar -C /opt/wt-ansible || exit 1
cd /opt/wt-offline
export ANSIBLE_CONFIG=/opt/wt-offline/ansible.cfg
if [ "${1:-full}" = packages-install ] || [ "${1:-full}" = full-offline ]; then
 # Disposable guest only: replace sources, not host settings, with the signed
 # Ubuntu repository on the read-only second virtual CD. Never disable APT auth.
 mkdir -p /mnt/wtapt /opt/wt-original-apt-sources
 if [ -L /etc/apt/sources.list.d ] || [ ! -d /etc/apt/sources.list.d ]; then echo 'WT_APT_SOURCE_DIR_UNSAFE'; exit 1; fi
 mapfile -t apt_devices < <(blkid -t LABEL=WTAPT -o device)
 if [ "${#apt_devices[@]}" -ne 1 ]; then echo 'WT_APT_MEDIA_AMBIGUOUS'; exit 1; fi
 mount -o ro "${apt_devices[0]}" /mnt/wtapt || exit 1
 for source in /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources; do
  if [ -L "$source" ]; then echo 'WT_APT_SOURCE_SYMLINK'; exit 1; fi
  if [ -e "$source" ] && [ ! -f "$source" ]; then echo 'WT_APT_SOURCE_NOT_REGULAR'; exit 1; fi
  if [ -f "$source" ]; then mv -- "$source" /opt/wt-original-apt-sources/ || exit 1; fi
 done
 cp /mnt/wtseed/wt-offline.list /etc/apt/sources.list.d/wt-offline.list || exit 1
 for source in /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources; do
  if [ -e "$source" ] || [ -L "$source" ]; then
   [ "$source" = /etc/apt/sources.list.d/wt-offline.list ] || exit 1
  fi
 done
 printf 'Acquire::By-Hash "false";\nAcquire::CompressionTypes::Order { "uncompressed"; };\nAcquire::IndexTargets::deb::CNF::DefaultEnabled "false";\nAcquire::Languages "none";\nAcquire::IndexTargets::deb::DEP-11::DefaultEnabled "false";\nAcquire::IndexTargets::deb::DEP-11-icons-small::DefaultEnabled "false";\nAcquire::IndexTargets::deb::DEP-11-icons::DefaultEnabled "false";\nAcquire::IndexTargets::deb::DEP-11-icons-hidpi::DefaultEnabled "false";\n' > /etc/apt/apt.conf.d/99wt-offline
 echo 'WT_APT_UPDATE_BEGIN'
 LC_ALL=C timeout 180s apt-get -o APT::Update::Error-Mode=any update
 rc=$?
 echo "WT_APT_UPDATE_EXIT=$rc"
 echo 'WT_APT_UPDATE_END'
 [ "$rc" -eq 0 ] || exit 1
fi
run() {
 label="$1"; shift
 /opt/wt-ansible/bin/python /opt/wt-ansible/bin/ansible-playbook "$@" > "/tmp/$label.log" 2>&1
 rc=$?
 echo "WT_${label}_EXIT=$rc"
 grep -E 'PLAY RECAP|localhost[[:space:]]+:' "/tmp/$label.log" || true
 case "$label" in
  verify|storage_repeat|baseline_repeat|headless_repeat|monitoring_check|monitoring_apply|monitoring_repeat|tailscale_check|tailscale_apply|tailscale_repeat|packages_audit|research_audit|packages_check|packages_apply|packages_repeat|research_check|research_apply|research_repeat)
   echo "WT_${label}_LOG_BEGIN"; cat "/tmp/$label.log"; echo "WT_${label}_LOG_END" ;;
  *) if [ "$rc" -ne 0 ]; then tail -35 "/tmp/$label.log"; fi ;;
 esac
 return "$rc"
}
if [ "${1:-full}" = full ] || [ "${1:-full}" = full-offline ]; then
run audit playbooks/node-preflight.yml || exit 1
run storage_check playbooks/node-storage.yml --check --diff -e wt_apply_storage=true || exit 1
run storage_apply playbooks/node-storage.yml -e wt_apply_storage=true || exit 1
run storage_repeat playbooks/node-storage.yml -e wt_apply_storage=true || exit 1
run baseline_check playbooks/configure.yml --check --diff -e wt_apply_base=true || exit 1
run baseline_apply playbooks/configure.yml -e wt_apply_base=true || exit 1
run baseline_repeat playbooks/configure.yml -e wt_apply_base=true || exit 1
if [ -f /mnt/wtseed/test-headless ]; then
 run headless_check playbooks/headless.yml --check --diff -e wt_apply_headless=true || exit 1
 run headless_apply playbooks/headless.yml -e wt_apply_headless=true || exit 1
 run headless_repeat playbooks/headless.yml -e wt_apply_headless=true || exit 1
fi
fi
run packages_audit playbooks/node-packages.yml -e wt_apply_packages=true --skip-tags wt_packages_install || exit 1
run research_audit playbooks/research-packages.yml -e wt_apply_research_packages=true --skip-tags wt_research_install || exit 1
if [ "${1:-full}" = packages-install ] || [ "${1:-full}" = full-offline ]; then
 # Stop immediately on failure: no later apply should run after a failed check.
 run packages_check playbooks/node-packages.yml --check --diff -e wt_apply_packages=true || exit 1
 run packages_apply playbooks/node-packages.yml -e wt_apply_packages=true || exit 1
 run packages_repeat playbooks/node-packages.yml -e wt_apply_packages=true || exit 1
 run research_check playbooks/research-packages.yml --check --diff -e wt_apply_research_packages=true || exit 1
 run research_apply playbooks/research-packages.yml -e wt_apply_research_packages=true || exit 1
 run research_repeat playbooks/research-packages.yml -e wt_apply_research_packages=true || exit 1
 if [ -f /mnt/wtseed/tailscale-release.deb ]; then
  run tailscale_check playbooks/tailscale-package.yml --check --diff -e wt_apply_tailscale_package=true -e wt_tailscale_offline_deb=/mnt/wtseed/tailscale-release.deb || exit 1
  run tailscale_apply playbooks/tailscale-package.yml -e wt_apply_tailscale_package=true -e wt_tailscale_offline_deb=/mnt/wtseed/tailscale-release.deb || exit 1
  run tailscale_repeat playbooks/tailscale-package.yml -e wt_apply_tailscale_package=true -e wt_tailscale_offline_deb=/mnt/wtseed/tailscale-release.deb || exit 1
 fi
 if [ -f /mnt/wtseed/test-monitoring ]; then
  run monitoring_check playbooks/monitoring.yml --check --diff -e wt_apply_monitoring=true || exit 1
  run monitoring_apply playbooks/monitoring.yml -e wt_apply_monitoring=true || exit 1
  run monitoring_repeat playbooks/monitoring.yml -e wt_apply_monitoring=true || exit 1
 fi
fi
# Package names and dependencies, not credentials; serial evidence must remain private.
# Capture the complete installed package set so an offline dependency resolver can
# use the guest's real starting state rather than the host's package database.
echo 'WT_DPKG_STATUS_BEGIN'
dpkg-query -W -f='${binary:Package}\t${Version}\t${Architecture}\t${db:Status-Abbrev}\t${Depends}\t${Pre-Depends}\n'
echo "WT_DPKG_STATUS_EXIT=$?"
echo 'WT_DPKG_STATUS_END'
if [ "${1:-full}" = packages-only ]; then
 # Exact local package status is needed for offline dependency resolution. Output
 # belongs only in the private per-run serial file; never commit guest evidence.
 echo 'WT_DPKG_RAW_GZIP_BASE64_BEGIN'
 (set -o pipefail; gzip -c /var/lib/dpkg/status | base64 -w76)
 echo "WT_DPKG_RAW_GZIP_BASE64_EXIT=$?"
 echo 'WT_DPKG_RAW_GZIP_BASE64_END'
 echo 'WT_DPKG_ARCH_BEGIN'
 dpkg --print-architecture
 echo "WT_DPKG_ARCH_EXIT=$?"
 dpkg --print-foreign-architectures
 echo "WT_DPKG_FOREIGN_ARCH_EXIT=$?"
 echo 'WT_DPKG_ARCH_END'
 # Sources can contain sensitive URLs. Do not print auth.conf, keys or secrets;
 # never share this serial file without reviewing and redacting source contents.
 echo 'WT_APT_SOURCES_BEGIN'
 for source in /etc/apt/sources.list /etc/apt/sources.list.d/*.list /etc/apt/sources.list.d/*.sources; do
  if [ -f "$source" ] && [ ! -L "$source" ]; then
   printf 'WT_APT_SOURCE_FILE=%s\n' "$source"
   cat -- "$source"
   echo "WT_APT_SOURCE_EXIT=$?"
  fi
 done
 echo 'WT_APT_SOURCES_END'
fi
packages=(ca-certificates curl git jq python3-venv build-essential cmake clang libclang-rt-dev gdb)
echo 'WT_APT_POLICY_BEGIN'
apt-cache policy "${packages[@]}"
echo "WT_APT_POLICY_EXIT=$?"
echo 'WT_APT_POLICY_END'
# Simulate only: no package installation, cache refresh, or network download.
echo 'WT_APT_SIMULATE_BEGIN'
LC_ALL=C timeout 60s apt-get --simulate --no-download --no-install-recommends install "${packages[@]}"
echo "WT_APT_SIMULATE_EXIT=$?"
echo 'WT_APT_SIMULATE_END'
if [ -f /mnt/wtseed/herdr-release ]; then
 getent passwd ubuntu >/dev/null || exit 1
 for phase in check apply repeat; do
  args=()
  if [ "$phase" = check ]; then args=(--check --diff); fi
  runuser -u ubuntu -- env HOME=/home/ubuntu ANSIBLE_CONFIG=/opt/wt-offline/ansible.cfg \
   /opt/wt-ansible/bin/python /opt/wt-ansible/bin/ansible-playbook playbooks/herdr-user.yml \
   "${args[@]}" -e wt_apply_herdr=true -e wt_herdr_offline_artifact=/mnt/wtseed/herdr-release > "/tmp/herdr_${phase}.log" 2>&1
  rc=$?
  echo "WT_herdr_${phase}_EXIT=$rc"
  echo "WT_herdr_${phase}_LOG_BEGIN"; cat "/tmp/herdr_${phase}.log"; echo "WT_herdr_${phase}_LOG_END"
  [ "$rc" -eq 0 ] || exit 1
 done
fi
if [ "${1:-full}" = full ] || [ "${1:-full}" = full-offline ]; then run verify playbooks/node-verify.yml || exit 1; fi
printf 'WT_VM_TEST_END\n'
'''

def run(args, **kw):
    return subprocess.run(args, check=True, **kw)

def tctl():
    for hw in glob.glob('/sys/class/hwmon/hwmon*'):
        try:
            if Path(hw, 'name').read_text().strip() == 'k10temp':
                for label in Path(hw).glob('temp*_label'):
                    if label.read_text().strip() == 'Tctl':
                        return label.with_name(label.name.replace('_label', '_input'))
        except OSError:
            pass
    raise RuntimeError('Tctl sensor missing; no load test started')

def assert_no_load():
    # The flock below coordinates only instances of this runner. Other QEMU or
    # stress processes do not take it, so check both before and after ISO prep.
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            name = (process / 'comm').read_text().strip()
        except OSError:
            continue
        if name.startswith('qemu-system') or name in ('stress-ng', 'memtester', 'fio'):
            raise RuntimeError('an existing VM or load test is active; do not overlap')

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--observation', type=Path, required=True)
    p.add_argument('--observation-reviewed', action='store_true')
    modes = p.add_mutually_exclusive_group()
    modes.add_argument('--packages-only', action='store_true', help='audit offline package inventory only; do not install packages or apply node roles')
    modes.add_argument('--offline-repo', type=Path, help='verified signed Ubuntu file repository to install packages in the disposable guest')
    p.add_argument('--full-offline', action='store_true', help='with --offline-repo also run storage, baseline and post-check in the same disposable guest')
    p.add_argument('--headless', action='store_true', help='also test opt-in headless target in this guest, no reboot')
    p.add_argument('--monitoring', action='store_true', help='also test monitoring inside the disposable guest')
    p.add_argument('--herdr-offline', type=Path, help='also test non-root Herdr install from pinned local artifact')
    p.add_argument('--tailscale-offline', type=Path, help='also test pinned Tailscale package without enrollment')
    p.add_argument('--repo-reviewed', action='store_true', help='confirm repository indexes and complete deb bundle were verified before the VM test')
    p.add_argument('--evidence-parent', type=Path, required=True, help='existing local evidence directory')
    a = p.parse_args()
    if (a.headless or a.herdr_offline or a.monitoring or a.tailscale_offline) and not a.full_offline:
        raise ValueError('--headless, --monitoring, --herdr-offline and --tailscale-offline require --full-offline')
    if a.full_offline and not a.offline_repo:
        raise ValueError('--full-offline requires --offline-repo')
    require_completed_observation(a.observation, a.observation_reviewed)
    sources = []
    if a.offline_repo:
        if not a.repo_reviewed:
            raise ValueError('signed indexes and complete package bundle must be reviewed before VM test')
        repo = a.offline_repo.resolve(strict=True)
        if not repo.is_dir():
            raise ValueError('offline repository must be a directory')
        repo_bytes = 0
        for entry in repo.rglob('*'):
            info = entry.lstat()
            if not (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)):
                raise ValueError('offline repository must contain only directories and regular files')
            if stat.S_ISREG(info.st_mode):
                repo_bytes += info.st_size
                if repo_bytes > 2 * 1024**3:
                    raise ValueError('offline repository exceeds the 2 GiB limit')
        dists = repo / 'dists'
        if not dists.is_dir():
            raise ValueError('offline repository dists directory missing')
        for suite in sorted(dists.iterdir()):
            if not suite.is_dir() or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', suite.name):
                raise ValueError('invalid suite name in offline repository')
            inrelease = suite / 'InRelease'
            if not inrelease.is_file():
                raise ValueError(f'signed InRelease missing for {suite.name}')
            run(['gpgv', '--keyring', '/usr/share/keyrings/ubuntu-archive-keyring.gpg', str(inrelease)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            components = []
            for component in sorted(suite.iterdir()):
                if not component.is_dir():
                    continue
                if not re.fullmatch(r'[a-z0-9][a-z0-9-]*', component.name):
                    raise ValueError('invalid repository component')
                if (component / 'binary-amd64/Packages').is_file():
                    components.append(component.name)
            if not components:
                raise ValueError(f'no amd64 Packages index for {suite.name}')
            sources.append('deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg arch=amd64] file:/mnt/wtapt ' + suite.name + ' ' + ' '.join(components))
        if not sources:
            raise ValueError('offline repository has no suites')
    if not a.evidence_parent.is_dir():
        raise ValueError('evidence parent must exist')
    if shutil.disk_usage(a.evidence_parent).free < 20 * 1024**3:
        raise RuntimeError('less than 20 GiB free in evidence filesystem')
    # Advisory lock is held through VM exit; it coordinates this runner only.
    lock_fd = os.open(a.evidence_parent / '.wt-clean-guest.lock',
                      os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(lock_fd)
        raise RuntimeError('another instance of this runner holds the evidence lock')
    assert_no_load()
    sensor = tctl()
    if not 0 < int(sensor.read_text()) < 90000:
        raise RuntimeError('temperature not within limits')
    image = ASSETS / 'ubuntu-24.04-server-cloudimg-amd64.img'
    checksum = ASSETS / 'SHA256SUMS'
    run(['gpgv', '--keyring', '/usr/share/keyrings/ubuntu-cloudimage-keyring.gpg', str(ASSETS / 'SHA256SUMS.gpg'), str(checksum)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    matches = [line.split()[0] for line in checksum.read_text().splitlines() if line.split() and line.split()[-1].lstrip('*') == image.name]
    if len(matches) != 1:
        raise RuntimeError('signed checksum missing or ambiguous')
    digest = hashlib.sha256()
    with image.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(chunk)
    if digest.hexdigest() != matches[0]:
        raise RuntimeError('Ubuntu image checksum mismatch')
    commit = subprocess.check_output(['git', '-C', str(REPO), 'rev-parse', 'HEAD'], text=True).strip()
    import tempfile
    output = Path(tempfile.mkdtemp(prefix='wt-clean-guest-', dir=a.evidence_parent))
    os.chmod(output, 0o700)
    print('Evidence directory:', output, flush=True)
    (output / 'commit.txt').write_text(commit + '\n')
    guest_mode = ('full-offline' if a.full_offline else 'packages-install') if a.offline_repo else ('packages-only' if a.packages_only else 'full')
    (output / 'mode.txt').write_text(guest_mode + '\n')
    seed = output / 'seed'; seed.mkdir()
    with (seed / 'repo.tar').open('wb') as f:
        run(['git', '-C', str(REPO), 'archive', commit], stdout=f)
    shutil.copyfile(ASSETS / 'seed-enhanced/ansible.tar', seed / 'ansible.tar')
    (seed / 'guest-test.sh').write_text(GUEST)
    if a.headless:
        (seed / 'test-headless').write_text('explicit test\n')
    if a.monitoring:
        (seed / 'test-monitoring').write_text('explicit test\n')
    if a.herdr_offline:
        artifact = a.herdr_offline.resolve(strict=True)
        if a.herdr_offline.is_symlink() or not artifact.is_file():
            raise ValueError('Herdr artifact must be a regular file and not a symlink')
        release = subprocess.check_output(['git', '-C', str(REPO), 'show', commit + ':vars/herdr-release.yml'], text=True)
        asset = re.search(r'(?ms)^  x86_64:\s*\n    suffix:.*?\n    sha256: ([a-f0-9]{64})\s*$', release)
        if not asset:
            raise ValueError('pinned x86-64 Herdr checksum not found in committed release vars')
        sha = hashlib.sha256()
        with artifact.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                sha.update(chunk)
        if sha.hexdigest() != asset.group(1):
            raise ValueError('Herdr artifact does not match committed pinned checksum')
        shutil.copyfile(artifact, seed / 'herdr-release')
        os.chmod(seed / 'herdr-release', 0o644)
    if a.tailscale_offline:
        artifact = a.tailscale_offline.resolve(strict=True)
        if a.tailscale_offline.is_symlink() or not artifact.is_file():
            raise ValueError('Tailscale artifact must be a regular file and not a symlink')
        release = subprocess.check_output(['git', '-C', str(REPO), 'show', commit + ':vars/tailscale-release.yml'], text=True)
        asset = re.search(r'(?m)^wt_tailscale_sha256_amd64: ([a-f0-9]{64})$', release)
        if not asset:
            raise ValueError('pinned Tailscale checksum not found in committed release vars')
        sha = hashlib.sha256()
        with artifact.open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                sha.update(chunk)
        if sha.hexdigest() != asset.group(1):
            raise ValueError('Tailscale artifact does not match committed pinned checksum')
        shutil.copyfile(artifact, seed / 'tailscale-release.deb')
        os.chmod(seed / 'tailscale-release.deb', 0o644)
    (seed / 'meta-data').write_text('instance-id: wt-' + output.name + '\nlocal-hostname: wt-vm-test\n')
    if sources:
        (seed / 'wt-offline.list').write_text('\n'.join(sources) + '\n')
    (seed / 'user-data').write_text('#cloud-config\nnetwork:\n  config: disabled\nruncmd:\n  - |\n    mkdir -p /mnt/wtseed\n    set -- $(blkid -t LABEL=cidata -o device)\n    if [ "$#" -ne 1 ]; then echo WT_SEED_MEDIA_AMBIGUOUS > /dev/ttyS0; exit 1; fi\n    mount -o ro "$1" /mnt/wtseed || exit 1\n    bash /mnt/wtseed/guest-test.sh ' + guest_mode + '\n    poweroff\n')
    run(['xorriso', '-as', 'mkisofs', '-quiet', '-output', str(output/'seed.iso'), '-volid', 'cidata', '-joliet', '-rock', str(seed)])
    run(['qemu-img', 'create', '-f', 'qcow2', '-F', 'qcow2', '-b', str(image.resolve()), str(output/'guest.qcow2'), '12G'], stdout=subprocess.DEVNULL)
    shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', output/'vars.fd')
    if a.offline_repo:
        run(['xorriso', '-as', 'mkisofs', '-quiet', '-output', str(output/'packages.iso'), '-volid', 'WTAPT', '-joliet', '-rock', str(repo)], timeout=300)
        if shutil.disk_usage(output).free < 10 * 1024**3:
            raise RuntimeError('free disk space below 10 GiB after repository ISO creation')
        digest = hashlib.sha256()
        with (output / 'packages.iso').open('rb') as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b''):
                digest.update(chunk)
        (output / 'packages-iso.sha256').write_text(digest.hexdigest() + '  packages.iso\n')
    cmd = ['qemu-system-x86_64', '-machine', 'q35,accel=tcg', '-cpu', 'max', '-smp', '2', '-m', '2048', '-nic', 'none', '-display', 'none', '-monitor', 'none', '-serial', 'file:' + str(output/'serial.log'), '-no-reboot', '-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd', '-drive', 'if=pflash,format=raw,file=' + str(output/'vars.fd'), '-drive', 'if=virtio,format=qcow2,file=' + str(output/'guest.qcow2'), '-cdrom', str(output/'seed.iso')]
    if a.offline_repo:
        cmd += ['-drive', 'if=ide,index=3,file=' + str(output/'packages.iso') + ',media=cdrom,readonly=on']
    assert_no_load()  # Recheck after the potentially lengthy repository ISO build.
    with (output/'qemu-error.log').open('w') as errors, (output/'samples.csv').open('w', buffering=1) as samples:
        samples.write('timestamp,tctl_millic,memavailable_kib,swapused_kib,free_bytes\n')
        child = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=errors, start_new_session=True)
        started = time.monotonic(); reason = ''
        try:
            while child.poll() is None:
                temp = int(sensor.read_text())
                mem = {line.split(':',1)[0]: int(line.split(':',1)[1].strip().split()[0]) for line in Path('/proc/meminfo').read_text().splitlines() if line.split(':',1)[0] in ('MemAvailable', 'SwapTotal', 'SwapFree')}
                swap = mem['SwapTotal'] - mem['SwapFree']
                free = shutil.disk_usage(output).free
                samples.write(f'{datetime.datetime.now().astimezone().isoformat()},{temp},{mem["MemAvailable"]},{swap},{free}\n')
                if not 0 < temp < 90000: reason = 'temperature invalid or >= 90 C'
                elif mem['MemAvailable'] < 3 * 1048576: reason = 'available memory below 3 GiB'
                elif swap > 512 * 1024: reason = 'swap use above 512 MiB'
                elif free < 10 * 1024**3: reason = 'free disk space below 10 GiB'
                elif time.monotonic() - started > 1800: reason = '30 minute timeout'
                if reason: break
                time.sleep(2)
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                try: child.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid, signal.SIGKILL); child.wait()
        status = {'exit_code': child.returncode, 'reason': reason or 'none'}
        (output/'host-result.txt').write_text(str(status) + '\n')
    serial = (output/'serial.log').read_text(errors='replace') if (output/'serial.log').exists() else ''
    labels = ['packages_audit', 'research_audit']
    if guest_mode in ('full', 'full-offline'):
        labels += ['audit','storage_check','storage_apply','storage_repeat','baseline_check','baseline_apply','baseline_repeat','verify']
    if a.headless:
        labels += ['headless_check', 'headless_apply', 'headless_repeat']
    if a.herdr_offline:
        labels += ['herdr_check', 'herdr_apply', 'herdr_repeat']
    if a.monitoring:
        labels += ['monitoring_check', 'monitoring_apply', 'monitoring_repeat']
    if a.tailscale_offline:
        labels += ['tailscale_check', 'tailscale_apply', 'tailscale_repeat']
    evidence = ['WT_DPKG_STATUS_BEGIN', 'WT_DPKG_STATUS_EXIT=0', 'WT_DPKG_STATUS_END',
                'WT_APT_POLICY_BEGIN', 'WT_APT_POLICY_EXIT=0', 'WT_APT_POLICY_END',
                'WT_APT_SIMULATE_BEGIN', 'WT_APT_SIMULATE_EXIT=', 'WT_APT_SIMULATE_END']
    if a.offline_repo:
        labels += ['packages_check', 'packages_apply', 'packages_repeat', 'research_check', 'research_apply', 'research_repeat']
        evidence += ['WT_APT_UPDATE_EXIT=0']
    if a.packages_only:
        evidence += ['WT_DPKG_RAW_GZIP_BASE64_BEGIN', 'WT_DPKG_RAW_GZIP_BASE64_EXIT=0',
                     'WT_DPKG_RAW_GZIP_BASE64_END', 'WT_DPKG_ARCH_BEGIN', 'WT_DPKG_ARCH_EXIT=0',
                     'WT_DPKG_FOREIGN_ARCH_EXIT=0', 'WT_DPKG_ARCH_END',
                     'WT_APT_SOURCES_BEGIN', 'WT_APT_SOURCES_END']
    if child.returncode or reason or 'WT_VM_TEST_END' not in serial or any('WT_' + label + '_EXIT=0' not in serial for label in labels) or any(marker not in serial for marker in evidence):
        raise RuntimeError('guest did not complete all scoped checks; inspect retained logs')
    if a.offline_repo:
        repeats = ['packages_repeat', 'research_repeat']
        if a.full_offline:
            repeats += ['storage_repeat', 'baseline_repeat']
        if a.headless:
            repeats += ['headless_repeat']
        if a.herdr_offline:
            repeats += ['herdr_repeat']
        if a.monitoring:
            repeats += ['monitoring_repeat']
        if a.tailscale_offline:
            repeats += ['tailscale_repeat']
        for repeat in repeats:
            match = re.search(r'WT_' + repeat + r'_LOG_BEGIN(.*?)WT_' + repeat + r'_LOG_END', serial, re.S)
            if not match or not re.search(r'localhost\s*:\s*ok=\d+\s+changed=0\b.*failed=0\b', match.group(1)):
                raise RuntimeError(f'{repeat} did not report changed=0 and failed=0')
    if a.offline_repo:
        print('Offline scoped check/apply/repeat completed with changed=0 on repeat. Review logs and each verify result; this is not a full-node PASS.')
    elif a.packages_only:
        print('Guest package audits completed; package installation was not tested. Review simulation output.')
    else:
        print('Guest commands completed. Package checks were audits only; inspect repeat changed counts and verify results; no full-node PASS is implied.')

if __name__ == '__main__':
    try: main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc))
