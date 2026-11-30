# wt-infra

WhateverTakes 표준 보안 연구 환경. 네이티브 Ubuntu 24.04 LTS 기반 연구 서버를 위한 Ansible 플레이북, 단계별 설치 스크립트(`bootstrap.sh`), 운영 가이드를 제공한다.

**제공 범위:** 팀원 각자의 PC에 검토된 표준 소프트웨어 환경을 선택적으로 적용하는 자동화와 개인 로그인, Tailscale 등록, Rootless Docker, KVM, Drive 수동 설정 가이드.

**범위 제외:** 완전 무인 설치, 하드웨어 전체 적격성 보장, 검증된 분산 클러스터. [검증 범위](#verified-vs-not-yet-verified)를 참고한다.

<a id="standard-environment"></a>

## 공통 개인화 초기화

**[HUMAN CLI]** 각 팀원이 자신의 기존 Linux 계정에서 한 번 실행하고 본인 이니셜과 장치 역할을 선택한다. Linux 계정, OS hostname, CPU·메모리 및 설치·인증 상태는 자동 감지한다. 상태는 명령 성공 여부이며 인증이나 접근의 완전한 검증이 아니다.

```bash
cd ~/Projects/wt-infra
./bootstrap.sh init
./bootstrap.sh identity
./bootstrap.sh identity-audit
```

설정은 `~/.config/wt-infra/identity.json`에 저장되며 인증정보는 저장하지 않는다. 다시 실행해도 기존 설정을 보존하고 충돌은 거부한다. 비대화형 초기화는 `./bootstrap.sh init --initial cjw --role server`처럼 이니셜과 역할을 명시한다. 실제 서버 소유자 확인 후 `./bootstrap.sh identity --target phs`처럼 실행하면 자신의 SSH 설정과 Herdr 등록 명령 제안을 출력한다. 이니셜은 각자 선택한다. 이 명령은 실제 기기 이름이나 태그, SSH 설정, 사용자 및 Tailnet 정책을 변경하지 않는다. 기존 개인 계정과 인증은 그대로 둔다. 이 설정은 공통 플레이북에 개인용 명령을 자동 실행하는 기능은 아니며, 모든 서버의 네 공동 관리자 계정 구성은 별도 team-check/apply 절차를 따른다.

## 팀 통합 및 기존 노드 업데이트

기존 STEP 0~6 이후 [팀 통합·마이그레이션](docs/team-integration.md)에서 공통 Tailnet, 개인별 공동 관리자, 교차 SSH, Herdr Machines 및 검증을 진행한다. **[AI AUTO]** 분석·체크·적용·검증, **[HUMAN CLI]** 최초 sudo 및 콘솔 작업, **[HUMAN MANUAL]** 로그인·관리 콘솔 설정으로 구분한다. 팀 통합 및 AI CLI 고자율 설정은 아직 실제 전체 노드에서 검증되지 않았다.

## 표준 연구 환경

| 영역 | 구성 | 효과 |
|---|---|---|
| OS | 네이티브 Ubuntu 24.04 (다른 버전은 플레이북에서 거부) | 지원 환경 통일 |
| 계정 | 개인 관리자 계정 유지. `./bootstrap.sh apply`로 없는 경우에만 `wt-agent` 시스템 계정 생성 (`/var/lib/wt-agent`, nologin) | 개인 인증과 연구 실행 권한 분리 |
| 저장소 | `/srv/wt` (root:wt-agent 0750). 관리자 관리: `infra harnesses tools images`. root 전용(0700): `backups`. wt-agent 쓰기 가능: `projects workspace datasets artifacts checkpoints state logs tmp` | 관리 도구·연구·백업 분리, 재귀적 chown 및 심볼릭 링크 금지 |
| 기본 설정 | `baseline-apply`: 절전·Suspend·Hibernate 차단, 무인 업데이트 자동 재부팅 비활성화 | 장시간 연구 중단 방지 |
| 기본 패키지 | `packages-apply`: `ca-certificates curl git jq python3-venv` | CLI 기반 |
| 연구 도구 | `research-apply`: `build-essential cmake clang libclang-rt-dev gdb` | 빌드, ASan/UBSan, libFuzzer, 디버깅 |
| 모니터링 | `monitoring-apply`: prometheus-node-exporter (`127.0.0.1:9100`에만 바인딩), lm-sensors, htop | 외부 포트 노출 없이 상태 관찰 |
| 헤드리스 | `headless-apply` (선택): 기본 부팅 대상 `multi-user.target`, GRUB 설정으로 커널 `consoleblank=60` | GUI 없이 운영, 재부팅 후 모니터 화면 절전. [복구 가이드](docs/headless.md) |
| Tailscale | `tailscale-apply`: 신뢰된 APT 소스에서 설치 (오프라인 .deb는 1.104.7 및 SHA-256 고정). 등록은 수동 | 사설망 연결, Git에 키 및 ACL 미보관 |
| SSH | 승인된 Tailnet 등록 후 소유자가 Tailscale SSH 활성화 | 원격 셸, 신원·접근 정책 확인 |
| Herdr | `herdr-apply` (sudo 불필요): `~/.local/bin`에 0.9.5 설치, 체크섬 검증, 다른 바이너리 덮어쓰기 거부 | AI 에이전트·터미널 관리, 향후 Herdr Machines |
| Codex | 개인 계정으로 CLI 설치 및 `codex login` | 인증정보 공유 금지 |
| Rootless Docker | [wt-agent 수동 설정](docs/team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account) | root 권한 없는 컨테이너, 기존 rootful Docker 유지 |
| QEMU/KVM | QEMU 수동 설치, `kvm-apply`로 개인 사용자와 wt-agent를 기존 kvm 그룹에 추가 | 하드웨어 가속 가상 머신 |
| Google Drive | 개인 rclone 마운트 (선택, [가이드](docs/headless.md)) | 노드 외부 결과 복사본, 연구 작업은 Drive에 의존하지 않음 |
| 백업 | `tools/local-copy.sh backup SRC NEW_DEST` 및 `restore` | 로컬 복사 (오프호스트 재해 복구 아님) |
| 연구 하네스 | [examples/local-harness/](examples/local-harness/) | 네트워크 없는 Rootless Docker에서 무해한 예제 빌드·퍼징 기본 시험 |

<a id="install-on-your-machine-ai-first"></a>
<a id="install-on-your-machine"></a>

## 팀원 설치 가이드 (AI-first)

**전체 흐름:** 브라우저 로그인 → GitHub·Codex CLI → wt-infra·Ansible·Herdr → Tailscale SSH → 노트북 원격 접속 → Herdr에서 Codex 실행 → 표준 환경 구축 및 검증.

준비 조건: 네이티브 Ubuntu 24.04 LTS, sudo 권한이 있는 개인 계정, 복구용 콘솔, 중요 데이터 백업, 팀 저장소 및 Tailnet 접근 권한.

모든 작업은 **개인 Ubuntu 계정**에서 진행한다. root나 `wt-agent`로 전체 설치를 실행하지 않는다. 이미 설치·로그인이 정상인 항목은 건너뛰고 기존 설정 변경 전에는 검토한다.

### STEP 0. [HUMAN MANUAL] Firefox에서 개인 계정 로그인

Ubuntu를 부팅하고 Firefox에서 아래 사이트에 로그인한다.

- [ ] [Google 로그인](https://accounts.google.com/)
- [ ] [ChatGPT 로그인](https://chatgpt.com/)
- [ ] [GitHub 로그인](https://github.com/)
- [ ] [wt-infra 저장소](https://github.com/whatevertakes/wt-infra) 접근 확인

브라우저 로그인과 CLI 인증은 별개다.

### STEP 1. [HUMAN CLI / HUMAN MANUAL] GitHub 및 Codex CLI 준비

터미널을 연다. (`Ctrl + Alt + T`)

**1-1. 기본 패키지 설치**

```sh
lsb_release -ds
sudo -v
df -h /
sudo apt update
sudo apt install git curl ca-certificates gh pipx
```

Ubuntu 버전, sudo 권한, 저장 공간을 확인하고 초기 설치 도구를 준비한다.

**1-2. GitHub CLI 인증**

본인의 GitHub 계정으로 인증한다. 이미 올바른 계정으로 로그인했다면 유지한다. 기존 Git credential helper가 있다면 변경 전에 확인한다.

```sh
gh auth status
# 아직 로그인하지 않은 경우:
gh auth login --hostname github.com --git-protocol https --web
gh auth setup-git --hostname github.com
gh auth status
```

**1-3. Codex CLI 설치**

[공식 CLI 설치 가이드](https://learn.chatgpt.com/docs/codex/cli)를 참고한다. 이미 설치했다면 버전만 확인한다. 공식 설치 스크립트를 내려받아 검토한 후 sudo 없이 실행한다.

```sh
installer=$(mktemp)
curl -fsSL https://chatgpt.com/codex/install.sh -o "$installer" && less "$installer"
# 다운로드 및 스크립트 검토가 정상적으로 끝난 경우에만:
sh "$installer"
rm -f "$installer"
export PATH="$HOME/.local/bin:$PATH"
codex --version
```

다운로드 실패 시 실행하지 않는다. 필요하면 설치 프로그램의 PATH 안내를 따른다.

**1-4. Codex 로그인**

```sh
codex login
codex login status
```

개인 ChatGPT 계정으로 인증한다. 로그인 코드, 토큰, 인증 파일을 AI 채팅이나 Git에 붙여넣지 않는다.

### STEP 2. [HUMAN CLI / AI AUTO] wt-infra 다운로드 및 Herdr 설치

```sh
git clone https://github.com/whatevertakes/wt-infra.git ~/Projects/wt-infra
cd ~/Projects/wt-infra
git rev-parse HEAD
pipx install --python /usr/bin/python3 'ansible-core>=2.21,<2.22'
pipx ensurepath
export PATH="$HOME/.local/bin:$PATH"
ansible-playbook --version
./bootstrap.sh audit
./bootstrap.sh verify
./bootstrap.sh herdr-check
```

팀이 승인한 커밋인지 확인하고 사전 검사와 Herdr 설치 계획을 검토한다. 문제가 없다면 적용한다.

```sh
./bootstrap.sh herdr-apply
~/.local/bin/herdr --version
```

별도의 최신 Herdr 설치 명령 대신 기존 체크섬 고정 설치를 사용한다. 초기 `PARTIAL`은 아직 준비되지 않은 항목을 뜻하며 검증 통과가 아니다. check/apply 실패 시 중단하고 원인을 확인한다.

### STEP 3. [HUMAN CLI / HUMAN MANUAL] Tailscale SSH 구축 및 노트북으로 이동

**3-1. Tailscale APT 저장소 준비**

신뢰된 Tailscale APT 소스가 없다면 [Ubuntu 24.04 공식 저장소 안내](https://pkgs.tailscale.com/stable/#ubuntu-noble)에 따라 서명 키와 저장소만 추가한다. 별도 패키지 설치 스크립트는 실행하지 않는다.

기존 Tailscale 저장소 파일이 없는 신규 노드에서만 아래를 실행한다.

```sh
sudo mkdir -p --mode=0755 /usr/share/keyrings
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.noarmor.gpg | sudo tee /usr/share/keyrings/tailscale-archive-keyring.gpg >/dev/null
curl -fsSL https://pkgs.tailscale.com/stable/ubuntu/noble.tailscale-keyring.list | sudo tee /etc/apt/sources.list.d/tailscale.list
sudo apt update
apt-cache policy tailscale
```

기존 저장소는 덮어쓰지 말고 검토한다.

**3-2. 기존 자동화로 설치**

```sh
./bootstrap.sh tailscale-check
```

설치 계획을 검토한 뒤 적용한다.

```sh
./bootstrap.sh tailscale-apply
sudo systemctl enable --now tailscaled
sudo tailscale up
tailscale status
```

브라우저에서 팀이 승인한 개인 계정으로 Tailscale 로그인을 완료한다. 이미 올바른 Tailnet에 등록되어 있다면 유지한다.

**3-3. Tailscale SSH 활성화**

Tailnet 관리자와 장치 신원 및 정책을 확인한다. 승인된 접속 장치와 대상 Ubuntu의 non-root 사용자에 대해 TCP 22 접근 및 Tailscale SSH 규칙이 허용되어야 한다. 설치를 위해 팀 전체 노드의 접근 권한을 확대하지 않는다.

Ubuntu 로컬 콘솔에서 아래 명령을 실행한다. Tailscale SSH 활성화 시 기존 Tailscale IP의 SSH 연결이 끊길 수 있다.

```sh
sudo tailscale set --ssh
echo "ssh $(whoami)@$(tailscale ip -4)"
```

**3-4. 개인 노트북에서 접속**

노트북에 Tailscale을 설치한다.

- [Windows](https://tailscale.com/download/windows)
- [macOS](https://tailscale.com/download/mac)

승인된 Tailnet에 로그인하고 노트북 터미널에 앞 단계에서 출력된 SSH 명령을 입력한다. 대상 호스트의 신원을 확인하고 호스트 키 검증이나 접근 정책을 우회하지 않는다.

Tailscale SSH가 서버 측 인증을 담당하므로 별도 OpenSSH 서버는 필요 없다. [공식 문서](https://tailscale.com/docs/features/tailscale-ssh)를 참고한다.

원격 셸에서 자신의 Ubuntu 노드에 접속했는지 확인한다.

```sh
whoami
hostname
lsb_release -ds
cd ~/Projects/wt-infra
export PATH="$HOME/.local/bin:$PATH"
codex login status
```

**여기부터 노트북으로 원격 작업한다.** 원격 연결 및 로컬 복구 경로 확인 전에는 헤드리스 모드를 적용하지 않는다.

### STEP 4. [HUMAN CLI / AI AUTO] Herdr에서 Codex 실행

노트북 SSH 세션의 저장소 경로에서 Herdr를 실행한다.

```sh
~/.local/bin/herdr
```

개인 계정으로 Herdr 초기 설정을 마치고 Herdr pane에서 실행한다.

```sh
cd ~/Projects/wt-infra
export PATH="$HOME/.local/bin:$PATH"
test "${HERDR_ENV:-}" = 1 && echo HERDR_OK
codex
```

Codex에 아래 프롬프트를 복사하여 입력한다.

> 나는 WhateverTakes 팀원이다.
>
> README.md, docs/team-node.md, docs/team-node-handoff.md를 읽고 현재 시스템 상태를 검사해라. 기존 bootstrap.sh를 사용하여 남은 표준 연구 환경 구축을 단계별로 안내해라.
>
> GitHub, Codex, Ansible, Herdr, Tailscale SSH는 이미 준비했다. 중복 설치하거나 재등록하지 말고 정상 동작 여부를 확인해라.
>
> 각 check 결과와 변경 사항을 설명하고 내 승인을 받은 뒤 apply를 진행해라. 비밀번호 입력과 개인 인증은 내가 직접 한다. 기존 개인 파일, 인증정보, 서비스, SSH 연결을 보존해라.
>
> 명시적 승인 없이 레포 수정, 격리 우회, 재부팅, 접근 정책 변경을 하지 마라. 실제 검증 결과와 남은 한계를 구분하여 보고해라.

### STEP 5. [AI AUTO / HUMAN CLI] 나머지 표준 연구 환경 구축

Codex의 도움을 받아 일반 Herdr 셸 pane에서 아래 명령을 **한 번에 하나씩** 실행한다. 각 check 결과를 검토하고 승인한 뒤 해당 apply를 실행한다. sudo 비밀번호는 터미널에서 직접 입력하며 AI 채팅에는 입력하지 않는다.

```sh
./bootstrap.sh audit
./bootstrap.sh check
./bootstrap.sh apply
./bootstrap.sh packages-check
./bootstrap.sh packages-apply
./bootstrap.sh baseline-check
./bootstrap.sh baseline-apply
./bootstrap.sh research-check
./bootstrap.sh research-apply
./bootstrap.sh monitoring-check
./bootstrap.sh monitoring-apply
./bootstrap.sh verify
```

| 명령 | 효과 |
|---|---|
| `audit` | 시스템 상태 검사 |
| `check / apply` | 연구 계정 및 /srv/wt 구성 |
| `packages-check / packages-apply` | 기본 패키지 |
| `baseline-check / baseline-apply` | 절전 및 자동 재부팅 방지 |
| `research-check / research-apply` | 빌드·퍼징·디버깅 도구 |
| `monitoring-check / monitoring-apply` | 로컬 모니터링 |
| `verify` | 관찰 가능한 설치 상태 확인 |

Herdr와 Tailscale은 STEP 2–3에서 설치했으므로 문제가 발견되지 않는 한 반복하지 않는다. 기존 플레이북과 check/apply 절차를 유지하고 오류 시 중단한다.

### STEP 6. [AI AUTO / HUMAN CLI] 연구 실행 환경 및 최종 검증

1. **Rootless Docker:** [wt-agent 수동 설정 가이드](docs/team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account)를 명령 블록 단위로 진행한다.
2. **KVM:** `sudo apt install qemu-system-x86 qemu-utils` 실행 후 `./bootstrap.sh kvm-check -e wt_kvm_admin_user="$USER"`로 검토하고 승인 후 `./bootstrap.sh kvm-apply -e wt_kvm_admin_user="$USER"`를 실행한다. 로그아웃 후 다시 로그인한다(필요하면 Herdr도 새 세션으로 시작). `test -r /dev/kvm && test -w /dev/kvm && echo KVM_OK`로 개인 계정 권한을 확인하고 서비스 계정 권한 및 실제 게스트 실행도 별도 검증한다.
3. **선택 설정:** 원격 접속 확인 후 헤드리스(`headless-check` / `headless-apply`)와 개인 Google Drive 마운트([가이드](docs/headless.md))를 설정할 수 있다. 작업을 저장하고 실행 중인 연구를 종료한 후 안전한 유지보수 시간에 수동 재부팅한다.
4. **최종 검증:** `./bootstrap.sh verify`를 다시 실행하고 SSH 연결, Codex 로그인, Rootless Docker 컨테이너, KVM 게스트, 재부팅 후 서비스를 실제 확인한다. verify 성공만으로 격리 보장이나 전체 설치 완료를 입증할 수 없다.

상세 장애 대응: [팀원 설치 Runbook](docs/team-node-handoff.md), [명령어 상세 가이드](docs/team-node.md). 이 AI-first 설치 순서는 새 팀원 노드에서 처음부터 끝까지 아직 검증하지 않았다.

<a id="start-personal-research"></a>

## 개인 연구 시작

- 승인된 연구 대상과 작업 파일은 `/srv/wt/projects`, `/srv/wt/workspace` (wt-agent 소유), 결과는 `/srv/wt/artifacts`, 체크포인트는 `/srv/wt/checkpoints`에 보관한다.
- 신뢰할 수 없는 코드는 호스트에서 직접 빌드하거나 퍼징하지 않는다. 별도로 검증된 실행 경계에서만 실행한다. `--network none`과 자원 제한을 적용한 Rootless Docker 또는 네트워크 없는 KVM은 검증이 필요한 구성 요소다. [실행 예제](examples/local-harness/README.md). 이 구성만으로 악성 코드에 대한 격리가 보장되지는 않는다.
- 개인 계정으로 로그인한 Codex를 Herdr pane에서 사용한다. 허가된 대상만 연구한다.
- 장시간 연구 중 `sensors`, `htop`, `curl -s 127.0.0.1:9100/metrics`, `journalctl -k`로 상태를 확인한다.

<a id="connect-team-nodes-later"></a>

## STEP 7–12. 팀 연구 노드 연결

**[AI AUTO]** [팀 통합 절차](docs/team-integration.md)에 따라 계정 및 정책 변경을 점검하고 교차 연결을 검증한다. **[HUMAN MANUAL]** Tailnet 관리자가 사용자 역할, 장치, 정책과 태그를 확인한다. **[HUMAN CLI]** 소유자는 콘솔을 확보하고 최초 인증을 수행한다. 실제 장치 및 서버 소유자를 먼저 확정한다.

계정별 전용 연구 실행 환경은 실험적 선택 기능인 [AI CLI 프로필](docs/ai-cli-profile.md)에서 미리 확인하고 선택적으로 적용한다. 기존 개인 환경은 별도다. Herdr Machines는 팀 계정으로 원격 SSH를 확인한 뒤 등록한다.

Tailnet에 보인다는 이유만으로 접속하지 않는다. [승인된 노드 간 연결 절차](docs/team-node-handoff.md#register-and-test-an-authorized-pair), [Herdr 연동 가이드](docs/herdr-integration.md)를 참고한다. Tailscale SSH를 통한 Herdr Machines 연동은 별도 검증이 필요하다.

<a id="verified-vs-not-yet-verified"></a>

## 검증 범위 및 남은 과제

소프트웨어 배포 검증과 하드웨어 적격성·분산 운영 검증은 별개다.

**검증 완료 (범위 한정)**

- 네트워크를 비활성화한 깨끗한 Ubuntu 24.04 게스트에서 스토리지, 기본 설정, 헤드리스, 기본·연구 패키지, 모니터링, Herdr, Tailscale 패키지 적용 및 반복 적용(`changed=0`). 재부팅 후 헤드리스 대상, node exporter, tailscaled 기동 확인.
- wt-agent 시스템 계정으로 Rootless Docker 수동 가이드 실행 및 재부팅 후 동작 확인, 기존 rootful Docker 상태 유지.
- 기준 노드: 네트워크 없는 KVM 가속 게스트, CPU·메모리·PID 제한 및 네트워크 없는 Rootless Docker 컨테이너, 게스트에서 libFuzzer/ASan/UBSan 기본 시험, 로컬 Herdr 에이전트 작업·결과·후속 지시·클라이언트 분리/재접속.
- 기준 하드웨어: CPU 30분, CPU/RAM 혼합 30분, 16 GiB memtester, 짧은 fio, GPU 단독 30분 gpu-burn(오류 0), 24시간 표본 안정성 관찰.

**미검증 (이번 배포를 막지 않는 향후 운영 과제)**

실제 다중 노드 Herdr 전달 및 원격 SSH 연동, 팀 노드 간 Tailnet 등록, 네트워크 처리량, 전체 자원의 최대 혼합 부하 및 장시간 부하, 오프호스트 백업·복구, Herdr 서버 재시작 복구, Codex 자동 재개, Claude CLI 인증, 악성 코드에 대한 격리 보장.

상세 기록: [STATUS.md](STATUS.md), [BLOCKERS.md](BLOCKERS.md), [기준 노드 관찰 검토](docs/reference-node-observation-review.md).

<a id="rules"></a>

## 운영 수칙

토큰, 개인 키, AI 및 Tailscale 인증정보, 연구 원본 로그, 비공개 호스트 인벤토리, 개인 정보는 Git에 커밋하지 않는다.
