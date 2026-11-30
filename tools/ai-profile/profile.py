#!/usr/bin/env python3
"""Opt-in per-user AI CLI defaults; never modifies credentials or managed policy."""
import argparse
import copy
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import tomllib

CODEX = {'approval_policy': 'never', 'sandbox_mode': 'danger-full-access'}
CLAUDE = 'bypassPermissions'


def checked(path):
    # Do not redirect privileged or personal writes through symlinks.
    for p in [path, *path.parents]:
        if p.is_symlink():
            raise ValueError(f'symlink refused: {p}')
    if path.exists() and not path.is_file():
        raise ValueError(f'not a regular file: {path}')
    return path.read_bytes() if path.exists() else None


def codex_change(raw):
    original = (raw or b'').decode('utf-8')
    before = tomllib.loads(original)
    # Only rewrite simple top-level single-line assignments; reject unusual forms.
    lines = original.splitlines(keepends=True)
    first_table = next((i for i, line in enumerate(lines) if re.match(r'^\s*\[', line)), len(lines))
    head = lines[:first_table]
    for key in CODEX:
        matches = [i for i, line in enumerate(head) if re.match(r'^\s*' + key + r'\s*=', line)]
        if key in before and len(matches) != 1:
            raise ValueError(f'unsupported TOML format for {key}; edit manually')
        if matches:
            head[matches[0]] = f'{key} = "{CODEX[key]}"\n'
        else:
            head.insert(0, f'{key} = "{CODEX[key]}"\n')
    after_text = ''.join(head + lines[first_table:])
    after = tomllib.loads(after_text)
    expected = copy.deepcopy(before)
    expected.update(CODEX)
    if after != expected:
        raise ValueError('refusing TOML edit: unrelated parsed settings would change')
    return after_text.encode()


def claude_change(raw):
    before = json.loads(raw or b'{}')
    if not isinstance(before, dict) or not isinstance(before.get('permissions', {}), dict):
        raise ValueError('Claude settings/permissions must be objects')
    if before.get('permissions', {}).get('disableBypassPermissionsMode') == 'disable':
        raise ValueError('Claude settings explicitly disable bypass mode')
    after = copy.deepcopy(before)
    after.setdefault('permissions', {})['defaultMode'] = CLAUDE
    if after == before:
        return raw
    return (json.dumps(after, ensure_ascii=False, indent=2) + '\n').encode()


def atomic_write(path, data, mode=0o600):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    checked(path)
    fd, name = tempfile.mkstemp(prefix='.wt-profile-', dir=path.parent)
    try:
        os.fchmod(fd, mode)
        with os.fdopen(fd, 'wb') as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def digest(raw):
    return hashlib.sha256(raw).hexdigest() if raw is not None else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['audit', 'check', 'apply', 'restore'])
    parser.add_argument('--dedicated-node-consent', action='store_true')
    parser.add_argument('--home', type=Path, default=Path.home(), help='target user home (must be owned by current user)')
    args = parser.parse_args()
    home = args.home.absolute()
    if home.is_symlink() or not home.is_dir() or home.stat().st_uid != os.getuid() or os.getuid() == 0:
        raise ValueError('use a real home owned by the current non-root user')
    if args.action in ('apply', 'restore') and not args.dedicated_node_consent:
        raise ValueError('explicit --dedicated-node-consent is required')
    files = {'codex': home / '.codex/config.toml', 'claude': home / '.claude/settings.json'}
    backup = home / '.local/state/wt-ai-profile'
    manifest_path = backup / 'manifest.json'
    if args.action in ('apply', 'restore'):
        # Serialize all mutating invocations before reading current settings.
        checked(manifest_path)
        backup.mkdir(mode=0o700, parents=True, exist_ok=True)
        if stat.S_IMODE(backup.stat().st_mode) & 0o077:
            raise ValueError('backup directory must be private (0700)')
        lock_path = backup / 'lock'
        checked(lock_path)
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        fcntl.flock(lock_fd, fcntl.LOCK_EX)
    current = {k: checked(p) for k, p in files.items()}
    if args.action == 'restore':
        manifest = json.loads(checked(manifest_path) or b'{}')
        if set(manifest) != set(files):
            raise ValueError('no complete backup manifest')
        originals = {}
        for key in files:
            entry = manifest[key]
            if digest(current[key]) not in (entry['applied_sha256'], entry['original_sha256']):
                raise ValueError(f'{key} changed since apply; refusing to overwrite it')
            originals[key] = checked(backup / (key + '.backup')) if entry['existed'] else None
            if digest(originals[key]) != entry['original_sha256']:
                raise ValueError(f'{key} backup is missing or corrupt')
        for key, path in files.items():
            if originals[key] is None:
                path.unlink(missing_ok=True)
            else:
                atomic_write(path, originals[key], manifest[key]['mode'])
        manifest_path.unlink()
        print('restored; previous credentials and settings were not intentionally modified')
        return
    planned = {'codex': codex_change(current['codex']), 'claude': claude_change(current['claude'])}
    for key in files:
        print(f'{key}: {"change" if current[key] != planned[key] else "already configured"}')
    current_codex = tomllib.loads((current['codex'] or b'').decode('utf-8'))
    current_claude = json.loads(current['claude'] or b'{}')
    def state(value, desired):
        return desired if value == desired else ('<unset>' if value is None else '<other>')
    print('Codex approval_policy:', state(current_codex.get('approval_policy'), 'never'), '-> never')
    print('Codex sandbox_mode:', state(current_codex.get('sandbox_mode'), 'danger-full-access'), '-> danger-full-access')
    print('Claude permissions.defaultMode:', state(current_claude.get('permissions', {}).get('defaultMode'), CLAUDE), '-> bypassPermissions')
    print('Effective runtime policy and managed overrides are NOT verified.')
    if os.environ.get('CODEX_HOME') or os.environ.get('CLAUDE_CONFIG_DIR'):
        print('Warning: custom CLI config environment detected; runtime may use another location.')
    if args.action != 'apply' or current == planned:
        return
    if checked(manifest_path) is not None:
        raise ValueError('active backup exists; restore before applying different changes')
    backup.mkdir(mode=0o700, parents=True, exist_ok=True)
    if stat.S_IMODE(backup.stat().st_mode) & 0o077:
        raise ValueError('backup directory must be private (0700)')
    manifest = {}
    for key, path in files.items():
        old = current[key]
        if old is not None:
            atomic_write(backup / (key + '.backup'), old)
        manifest[key] = {'existed': old is not None, 'original_sha256': digest(old),
                         'applied_sha256': digest(planned[key]),
                         'mode': stat.S_IMODE(path.stat().st_mode) if old is not None else 0o600}
    # Persist recovery information before touching either config.
    atomic_write(manifest_path, (json.dumps(manifest) + '\n').encode())
    for key, path in files.items():
        if current[key] != planned[key]:
            atomic_write(path, planned[key], manifest[key]['mode'])
    print('applied; start a new session and verify effective behavior')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, UnicodeError, json.JSONDecodeError, tomllib.TOMLDecodeError) as exc:
        print(f'wt-ai-profile: {exc}', file=sys.stderr)
        sys.exit(1)
