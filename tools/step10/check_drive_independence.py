#!/usr/bin/env python3
"""Run one fixed local hashing task while a private fake share path is absent."""
import argparse
import hashlib
from pathlib import Path
import tempfile
from common import require_completed_observation


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--observation', type=Path, required=True)
    p.add_argument('--observation-reviewed', action='store_true')
    p.add_argument('--evidence-parent', type=Path, required=True, help='existing writable local directory')
    a = p.parse_args()
    require_completed_observation(a.observation, a.observation_reviewed)
    # This deliberately never touches the actual Drive service or mount.
    root = Path(tempfile.mkdtemp(prefix='wt-drive-local-', dir=a.evidence_parent))
    fake_share = root / 'absent-fake-share'
    payload = b'WhateverTakes fixed local task\n'
    local_input = root / 'input.txt'
    local_input.write_bytes(payload)
    assert not fake_share.exists()
    expected = hashlib.sha256(payload).hexdigest()
    for phase in ('before', 'during', 'after'):
        if fake_share.exists():
            raise RuntimeError('fake share unexpectedly exists')
        result = root / (phase + '.sha256')
        result.write_text(hashlib.sha256(local_input.read_bytes()).hexdigest() + '\n')
        if result.read_text().strip() != expected:
            raise RuntimeError('local task digest mismatch in ' + phase)
    print('LOCAL_TASK_OK: evidence retained in ' + str(root))
    print('Scope: fixed hashing task only; no real Drive outage or general network isolation was tested')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError) as exc:
        raise SystemExit(str(exc))
