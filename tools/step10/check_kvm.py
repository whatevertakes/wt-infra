#!/usr/bin/env python3
"""Run a bounded no-disk, no-network QEMU KVM initialization check."""
import argparse
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import time

from common import require_completed_observation


def qmp_request(stream, payload):
    stream.write((json.dumps(payload) + '\n').encode())
    stream.flush()
    while True:
        line = stream.readline()
        if not line:
            raise RuntimeError('QMP closed before response')
        item = json.loads(line)
        if 'error' in item:
            raise RuntimeError('QMP rejected request: ' + str(item['error']))
        if 'return' in item:
            return item['return']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--observation', type=Path, required=True)
    parser.add_argument('--observation-reviewed', action='store_true')
    args = parser.parse_args()
    require_completed_observation(args.observation, args.observation_reviewed)
    if not os.access('/dev/kvm', os.R_OK | os.W_OK):
        raise RuntimeError('BLOCKED: current user cannot read and write /dev/kvm')
    # Private runtime directory; QEMU has no disk, network, display or host shares.
    with tempfile.TemporaryDirectory(prefix='wt-kvm-check-') as directory:
        sock = str(Path(directory) / 'qmp.sock')
        cmd = ['qemu-system-x86_64', '-machine', 'accel=kvm', '-m', '256', '-smp', '1',
               '-nodefaults', '-display', 'none', '-serial', 'none', '-monitor', 'none',
               '-nic', 'none', '-no-reboot', '-S', '-qmp', 'unix:' + sock + ',server=on,wait=off']
        process = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 10
            while not Path(sock).exists():
                if process.poll() is not None:
                    raise RuntimeError('QEMU exited before QMP became available')
                if time.monotonic() >= deadline:
                    raise RuntimeError('QMP startup timed out')
                time.sleep(.1)
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
                client.settimeout(5)
                client.connect(sock)
                with client.makefile('rwb', buffering=0) as stream:
                    greeting = json.loads(stream.readline())
                    if 'QMP' not in greeting:
                        raise RuntimeError('invalid QMP greeting')
                    qmp_request(stream, {'execute': 'qmp_capabilities'})
                    result = qmp_request(stream, {'execute': 'query-kvm'})
                    if not result.get('enabled'):
                        raise RuntimeError('QMP reports KVM disabled')
                    print(json.dumps({'status': 'KVM_INITIALIZED', 'qmp': result,
                                      'scope': 'paused no-disk machine; no guest boot or provisioning validated'}))
        finally:
            if process.poll() is None:
                process.terminate()
            try:
                process.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate(timeout=5)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc))
