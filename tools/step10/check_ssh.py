#!/usr/bin/env python3
"""Probe an explicitly authorized peer with an independently verified host key."""
import argparse
from pathlib import Path
import subprocess
from common import require_completed_observation


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--observation', type=Path, required=True)
    p.add_argument('--observation-reviewed', action='store_true')
    p.add_argument('--known-hosts', type=Path, required=True, help='preverified known_hosts file')
    p.add_argument('--authorized-peer', action='store_true')
    p.add_argument('peer', help='verified SSH host or user@host')
    a = p.parse_args()
    require_completed_observation(a.observation, a.observation_reviewed)
    if not a.authorized_peer or a.peer.startswith('-') or any(ch.isspace() for ch in a.peer):
        raise ValueError('require an authorized peer with a valid non-option hostname')
    if not a.known_hosts.is_file():
        raise ValueError('preverified known_hosts file not found')
    args = ['ssh', '-F', '/dev/null', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=10',
            '-o', 'ConnectionAttempts=1', '-o', 'StrictHostKeyChecking=yes',
            '-o', 'UpdateHostKeys=no', '-o', 'GlobalKnownHostsFile=/dev/null',
            '-o', 'UserKnownHostsFile=' + str(a.known_hosts.resolve()), a.peer, 'true']
    completed = subprocess.run(args, stdin=subprocess.DEVNULL, timeout=20)
    if completed.returncode:
        raise RuntimeError('SSH probe failed, exit ' + str(completed.returncode))
    print('SSH_ROUND_TRIP_OK: command true completed; continuous availability not established')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        raise SystemExit(str(exc))
