#!/usr/bin/env python3
"""After observer review, test committed repo in a new isolated Ubuntu TCG guest."""
import argparse
import datetime
import glob
import hashlib
import os
from pathlib import Path
import shutil
import signal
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
run() {
 label="$1"; shift
 /opt/wt-ansible/bin/python /opt/wt-ansible/bin/ansible-playbook "$@" > "/tmp/$label.log" 2>&1
 rc=$?
 echo "WT_${label}_EXIT=$rc"
 grep -E 'PLAY RECAP|localhost[[:space:]]+:' "/tmp/$label.log" || true
 case "$label" in
  verify|packages_audit|research_audit)
   echo "WT_${label}_LOG_BEGIN"; cat "/tmp/$label.log"; echo "WT_${label}_LOG_END" ;;
  *) if [ "$rc" -ne 0 ]; then tail -35 "/tmp/$label.log"; fi ;;
 esac
}
if [ "${1:-full}" = full ]; then
run audit playbooks/node-preflight.yml
run storage_check playbooks/node-storage.yml --check --diff -e wt_apply_storage=true
run storage_apply playbooks/node-storage.yml -e wt_apply_storage=true
run storage_repeat playbooks/node-storage.yml -e wt_apply_storage=true
run baseline_check playbooks/configure.yml --check --diff -e wt_apply_base=true
run baseline_apply playbooks/configure.yml -e wt_apply_base=true
run baseline_repeat playbooks/configure.yml -e wt_apply_base=true
fi
run packages_audit playbooks/node-packages.yml -e wt_apply_packages=true --skip-tags wt_packages_install
run research_audit playbooks/research-packages.yml -e wt_apply_research_packages=true --skip-tags wt_research_install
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
if [ "${1:-full}" = full ]; then run verify playbooks/node-verify.yml; fi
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

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--observation', type=Path, required=True)
    p.add_argument('--observation-reviewed', action='store_true')
    p.add_argument('--packages-only', action='store_true', help='audit offline package inventory only; do not install packages or apply node roles')
    p.add_argument('--evidence-parent', type=Path, required=True, help='existing local evidence directory')
    a = p.parse_args()
    require_completed_observation(a.observation, a.observation_reviewed)
    if not a.evidence_parent.is_dir():
        raise ValueError('evidence parent must exist')
    if shutil.disk_usage(a.evidence_parent).free < 20 * 1024**3:
        raise RuntimeError('less than 20 GiB free in evidence filesystem')
    for process in Path('/proc').iterdir():
        if not process.name.isdigit():
            continue
        try:
            name = (process / 'comm').read_text().strip()
        except OSError:
            continue
        if name.startswith('qemu-system') or name in ('stress-ng', 'memtester', 'fio'):
            raise RuntimeError('an existing VM or load test is active; do not overlap')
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
    (output / 'mode.txt').write_text(('packages-only' if a.packages_only else 'full') + '\n')
    seed = output / 'seed'; seed.mkdir()
    with (seed / 'repo.tar').open('wb') as f:
        run(['git', '-C', str(REPO), 'archive', commit], stdout=f)
    shutil.copyfile(ASSETS / 'seed-enhanced/ansible.tar', seed / 'ansible.tar')
    (seed / 'guest-test.sh').write_text(GUEST)
    (seed / 'meta-data').write_text('instance-id: wt-' + output.name + '\nlocal-hostname: wt-vm-test\n')
    guest_mode = 'packages-only' if a.packages_only else 'full'
    (seed / 'user-data').write_text('#cloud-config\nnetwork:\n  config: disabled\nruncmd:\n  - [ mkdir, -p, /mnt/wtseed ]\n  - [ mount, -o, ro, /dev/sr0, /mnt/wtseed ]\n  - [ bash, /mnt/wtseed/guest-test.sh, ' + guest_mode + ' ]\n  - [ poweroff ]\n')
    run(['xorriso', '-as', 'mkisofs', '-quiet', '-output', str(output/'seed.iso'), '-volid', 'cidata', '-joliet', '-rock', str(seed)])
    run(['qemu-img', 'create', '-f', 'qcow2', '-F', 'qcow2', '-b', str(image.resolve()), str(output/'guest.qcow2'), '12G'], stdout=subprocess.DEVNULL)
    shutil.copyfile('/usr/share/OVMF/OVMF_VARS_4M.fd', output/'vars.fd')
    cmd = ['qemu-system-x86_64', '-machine', 'q35,accel=tcg', '-cpu', 'max', '-smp', '2', '-m', '2048', '-nic', 'none', '-display', 'none', '-monitor', 'none', '-serial', 'file:' + str(output/'serial.log'), '-no-reboot', '-drive', 'if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd', '-drive', 'if=pflash,format=raw,file=' + str(output/'vars.fd'), '-drive', 'if=virtio,format=qcow2,file=' + str(output/'guest.qcow2'), '-cdrom', str(output/'seed.iso')]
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
    if not a.packages_only:
        labels += ['audit','storage_check','storage_apply','storage_repeat','baseline_check','baseline_apply','baseline_repeat','verify']
    evidence = ['WT_DPKG_STATUS_BEGIN', 'WT_DPKG_STATUS_EXIT=0', 'WT_DPKG_STATUS_END',
                'WT_APT_POLICY_BEGIN', 'WT_APT_POLICY_EXIT=0', 'WT_APT_POLICY_END',
                'WT_APT_SIMULATE_BEGIN', 'WT_APT_SIMULATE_EXIT=', 'WT_APT_SIMULATE_END']
    if a.packages_only:
        evidence += ['WT_DPKG_RAW_GZIP_BASE64_BEGIN', 'WT_DPKG_RAW_GZIP_BASE64_EXIT=0',
                     'WT_DPKG_RAW_GZIP_BASE64_END', 'WT_DPKG_ARCH_BEGIN', 'WT_DPKG_ARCH_EXIT=0',
                     'WT_DPKG_FOREIGN_ARCH_EXIT=0', 'WT_DPKG_ARCH_END',
                     'WT_APT_SOURCES_BEGIN', 'WT_APT_SOURCES_END']
    if child.returncode or reason or 'WT_VM_TEST_END' not in serial or any('WT_' + label + '_EXIT=0' not in serial for label in labels) or any(marker not in serial for marker in evidence):
        raise RuntimeError('guest did not complete all scoped checks; inspect retained logs')
    print('Guest commands completed. Package checks were audits only; no package installation was tested. Inspect package simulation exit and output; no full-node PASS is implied.' if a.packages_only else 'Guest commands completed. Package checks were audits only; no package installation was tested. Inspect repeat changed counts and each verify result; no full-node PASS is implied.')

if __name__ == '__main__':
    try: main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc))
