#!/usr/bin/env python3
"""Initialize non-secret, per-user WT identity and render proposed names."""
import argparse
import json
import os
from pathlib import Path
import platform
import pwd
import re
import shutil
import socket
import subprocess
import sys
import tempfile

TEAM = {'cjw': '최지웅', 'phs': '박현석', 'khw': '김호원', 'lje': '이주언'}


def config_path():
    return Path(os.environ.get('WT_IDENTITY_CONFIG', str(Path.home() / '.config/wt-infra/identity.json'))).absolute()


def no_links(path):
    if any(p.is_symlink() for p in [path, *path.parents]):
        raise ValueError('설정 경로에 심볼릭 링크를 사용할 수 없습니다')


def status(command):
    if not shutil.which(command[0]):
        return '미설치'
    try:
        result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=8, check=False)
        return '확인됨' if result.returncode == 0 else '미확인'
    except (OSError, subprocess.TimeoutExpired):
        return '미확인'


def facts():
    try:
        ram_kib = int(Path('/proc/meminfo').read_text().split('MemTotal:')[1].split()[0])
    except (OSError, IndexError, ValueError):
        ram_kib = None
    return {'linux_user': pwd.getpwuid(os.getuid()).pw_name, 'hostname': socket.gethostname(),
            'os': platform.system(), 'architecture': platform.machine(), 'cpu_count': os.cpu_count(), 'ram_kib': ram_kib,
            'root_disk_total_bytes': shutil.disk_usage('/').total,
            'gpu_device_count': len(list(Path('/sys/class/drm').glob('card[0-9]'))),
            'tailscale': status(['tailscale', 'status']), 'codex_auth': status(['codex', 'login', 'status']),
            'herdr': status(['herdr', '--version'])}


def read_identity(path):
    no_links(path)
    data = json.loads(path.read_text())
    if set(data) != {'version', 'initial', 'role', 'linux_user', 'hostname'} or data['version'] != 1:
        raise ValueError('알 수 없는 로컬 설정 형식')
    if data['initial'] not in TEAM or data['role'] not in ('server', 'client'):
        raise ValueError('잘못된 이니셜 또는 역할')
    if data['linux_user'] != pwd.getpwuid(os.getuid()).pw_name:
        raise ValueError('현재 Linux 계정과 설정 소유자가 다릅니다')
    return data


def proposal(data, target=None):
    name = data['initial']
    print(f"팀원: {TEAM[name]} ({name.upper()}) / Linux 계정: {data['linux_user']}")
    print(f"역할: {data['role']} / 현재 OS hostname: {socket.gethostname()}")
    print('장치 이름 제안:', f"wt-{'node' if data['role'] == 'server' else 'client'}-{name}")
    if data['role'] == 'server':
        print('서버 태그 제안:', f'tag:wt-node-{name}')
    print('개인 공동 관리자:', f'wt-{name}', '/ 공통 서비스: wt-agent')
    print('서버 발신 계정:', f'wt-link-{name}')
    print('서버별 SSH 및 Herdr 예시 (실제 소유자와 장치 존재 확인 필요):')
    for destination in ([target] if target else TEAM):
        print(f'  {destination}: ssh wt-{name}@wt-node-{destination} / Herdr label wt-node-{destination}-{name}')
    if target:
        print('SSH config 제안 (기존 설정 검토 후 반영):')
        print(f'Host {target}\n    HostName wt-node-{target}\n    User wt-{name}\n    ForwardAgent no')
        print(f'Herdr: herdr machine add wt-{name}@wt-node-{target} --label wt-node-{target}-{name}')
    print('모든 서버에 wt-cjw, wt-phs, wt-khw, wt-lje를 구성합니다.')
    print('이 출력은 제안이며 실제 hostname, 태그, 정책, 계정 또는 인증을 변경하지 않습니다.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('init', 'show', 'audit'))
    parser.add_argument('--initial', type=str.lower, choices=tuple(TEAM))
    parser.add_argument('--role', choices=('server', 'client'))
    parser.add_argument('--target', type=str.lower, choices=tuple(TEAM), help='confirmed server owner initial')
    args = parser.parse_args()
    if os.geteuid() == 0:
        raise ValueError('각 팀원의 일반 Linux 계정에서 실행하세요')
    path = config_path()
    no_links(path)
    if args.action == 'audit':
        print(json.dumps(facts(), ensure_ascii=False, indent=2))
        print('인증 확인은 명령 성공 여부만 나타내며 실제 원격 접속 검증이 아닙니다.')
        return
    if args.action == 'show':
        proposal(read_identity(path), args.target)
        return
    if path.exists():
        data = read_identity(path)
        if (args.initial and args.initial != data['initial']) or (args.role and args.role != data['role']):
            raise ValueError('기존 초기화와 다릅니다. 설정 파일을 백업하고 수동 검토하세요')
        print('기존 초기화를 보존합니다.')
        proposal(data)
        return
    initial = args.initial or input('본인 이니셜 (CJW/PHS/KHW/LJE): ').strip().lower()
    role = args.role or input('장치 역할 (server/client): ').strip().lower()
    if initial not in TEAM or role not in ('server', 'client'):
        raise ValueError('지원하지 않는 이니셜 또는 장치 역할')
    observed = facts()
    if not re.fullmatch(r'[a-z_][a-z0-9_-]*[$]?', observed['linux_user']):
        raise ValueError('현재 Linux 계정명을 검토하세요')
    print(json.dumps(observed, ensure_ascii=False, indent=2))
    data = {'version': 1, 'initial': initial, 'role': role,
            'linux_user': observed['linux_user'], 'hostname': observed['hostname']}
    proposal(data)
    if not (args.initial and args.role):
        if input('위 신원과 역할이 맞습니까? [y/N] ').strip().lower() not in ('y', 'yes'):
            raise ValueError('초기화를 취소했습니다')
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    no_links(path)
    fd, tmp = tempfile.mkstemp(prefix='.identity-', dir=path.parent)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n')
        # Exclusive creation refuses replacement if another initialization won the race.
        os.link(tmp, path, follow_symlinks=False)
    finally:
        os.unlink(tmp)
    print('초기화 완료: 개인 로컬 설정에 저장했습니다. 인증 정보는 저장하지 않았습니다.')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, EOFError, json.JSONDecodeError) as exc:
        print(f'wt-identity: {exc}', file=sys.stderr)
        sys.exit(1)
