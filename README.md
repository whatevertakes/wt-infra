# wt-infra

WhateverTakes 표준 보안 연구 환경. 네이티브 Ubuntu 24.04 LTS 기반 연구 서버를 위한 Ansible 플레이북, 단계별 설치 스크립트(`bootstrap.sh`), 운영 가이드를 제공한다.

**제공 범위:** 팀원 각자의 PC에 검토된 표준 소프트웨어 환경을 선택적으로 적용하는 자동화와 개인 로그인, Tailscale 등록, Rootless Docker, KVM, Drive 수동 설정 가이드.

**범위 제외:** 완전 무인 설치, 하드웨어 전체 적격성 보장, 검증된 분산 클러스터. [검증 범위](#verified-vs-not-yet-verified)를 참고한다.

## 시작하기 전에

이 가이드는 네이티브 Ubuntu 24.04 연구 서버를 처음 설치하는 팀원이 위에서 아래로 따라가는 순서다. 기존 설치자는 [업데이트 경로](#update-existing-node)로 이동한다. 각 서버의 실제 소유자와 세 대의 구성은 확인 전이며, CJW/PHS/KHW는 예시다.

- **[AI AUTO]** 사전 허가된 범위의 상태 검사, 설정 변경, Ansible 실행과 검증.
- **[HUMAN CLI]** 최초 sudo 인증, 개인 로그인 시작, 복구 콘솔이 필요한 명령.
- **[HUMAN MANUAL]** 브라우저 로그인·MFA, Tailscale 관리 콘솔의 역할·장치·정책·태그 설정.

개인 인증정보는 공유하지 않는다. 공동 관리자나 선택적 wt-agent에 `NOPASSWD: ALL`을 부여하면 호스트 root와 동등하다. 노드 소유자가 동의한 전용 환경에서만 사용하며, 신뢰할 수 없는 대상은 별도로 검증된 실행 경계에서 다룬다. 실제 팀 노드와 다중 노드 연결은 아직 전체 인수 전이다.

<a id="install-on-your-machine-ai-first"></a>
<a id="install-on-your-machine"></a>

## 팀원 설치 가이드 (AI-first)

**전체 흐름:** 개인 인증 → GitHub·Codex → 레포 다운로드와 개인화 → Ansible·Herdr → Tailscale SSH → 표준 환경 → 공통 Tailnet·팀 계정·정책 → 교차 SSH → Herdr Machines → 공동 인수.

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
```

올바른 계정으로 아직 로그인하지 않은 경우에만 다음을 실행한다.

```sh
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

이미 인증된 계정이면 `codex login status`로 확인한다. 인증이 필요한 경우에만 아래를 실행한다.

```sh
codex login
codex login status
```

개인 ChatGPT 계정으로 인증한다. 로그인 코드, 토큰, 인증 파일을 AI 채팅이나 Git에 붙여넣지 않는다.

### STEP 2. [HUMAN CLI / AI AUTO] 레포 다운로드, 개인화 및 Herdr 설치

**2-1. [HUMAN CLI]** 연구 서버의 기존 개인 계정에서 저장소를 다운로드한다. 이미 체크아웃이 있으면 복제를 건너뛰고 해당 경로와 기존 변경 사항을 확인한 뒤 이어간다.

```sh
mkdir -p ~/Projects
if [ ! -e ~/Projects/wt-infra ]; then
  git clone https://github.com/whatevertakes/wt-infra.git ~/Projects/wt-infra
fi
cd ~/Projects/wt-infra
git status --short
git rev-parse HEAD
```

**2-2. [HUMAN CLI]** 복제한 저장소에서 개인화 초기화를 한 번 실행한다. 본인 이니셜과 `server` 역할을 선택하고 자동 감지된 기존 Linux 계정과 장치 정보를 확인한다.

```sh
./bootstrap.sh init
./bootstrap.sh identity
./bootstrap.sh identity-audit
```

설정은 `~/.config/wt-infra/identity.json`에 저장되며 인증정보는 저장하지 않는다. 재실행 시 기존 설정을 보존하고 다른 신원이나 역할은 거부한다. 초기화는 이름·SSH·Herdr 라벨을 제안하지만 hostname, SSH 설정, 계정, Tailscale 태그나 정책을 변경하지 않는다. 상태 출력은 실제 원격 접속 검증이 아니다.

**2-3. [HUMAN CLI / AI AUTO]** Ansible과 Herdr를 준비한다.

```sh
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
> 사전 허가된 범위에서 check 결과를 검토하고 필요한 apply와 검증을 진행해라. 비밀번호 입력과 개인 인증은 내가 직접 한다. 기존 개인 파일, 인증정보, 서비스, SSH 연결을 보존해라.
>
> 격리 우회나 별도 확인이 필요한 재부팅, 접근 정책 변경을 하지 마라. 실제 검증 결과와 남은 한계를 구분하여 보고해라.

### STEP 5. [AI AUTO / HUMAN CLI] 나머지 표준 연구 환경 구축

Codex의 도움을 받아 일반 Herdr 셸 pane에서 아래 명령을 **한 번에 하나씩** 실행한다. 각 check 결과를 검토한 뒤 사전 허가된 범위에서 해당 apply를 실행한다. sudo 비밀번호는 터미널에서 직접 입력하며 AI 채팅에는 입력하지 않는다.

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

### STEP 6. [AI AUTO / HUMAN CLI] 연구 실행 환경 및 개인 노드 검증

1. **Rootless Docker:** [wt-agent 수동 설정 가이드](docs/team-node.md#manual-rootless-docker-setup-for-a-dedicated-service-account)를 명령 블록 단위로 진행한다.
2. **KVM:** `sudo apt install qemu-system-x86 qemu-utils` 실행 후 `./bootstrap.sh kvm-check -e wt_kvm_admin_user="$USER"`로 검토하고 승인 후 `./bootstrap.sh kvm-apply -e wt_kvm_admin_user="$USER"`를 실행한다. 로그아웃 후 다시 로그인한다(필요하면 Herdr도 새 세션으로 시작). `test -r /dev/kvm && test -w /dev/kvm && echo KVM_OK`로 개인 계정 권한을 확인하고 서비스 계정 권한 및 실제 게스트 실행도 별도 검증한다.
3. **선택 설정:** 원격 접속 확인 후 헤드리스(`headless-check` / `headless-apply`)와 개인 Google Drive 마운트([가이드](docs/headless.md))를 설정할 수 있다. 작업을 저장하고 실행 중인 연구를 종료한 후 안전한 유지보수 시간에 수동 재부팅한다.
4. **최종 검증:** `./bootstrap.sh verify`를 다시 실행하고 SSH 연결, Codex 로그인, Rootless Docker 컨테이너, KVM 게스트, 재부팅 후 서비스를 실제 확인한다. verify 성공만으로 격리 보장이나 전체 설치 완료를 입증할 수 없다.

상세 장애 대응: [팀원 설치 Runbook](docs/team-node-handoff.md), [명령어 상세 가이드](docs/team-node.md). 이 AI-first 설치 순서는 새 팀원 노드에서 처음부터 끝까지 아직 검증하지 않았다.

<a id="connect-team-nodes-later"></a>

### STEP 7. [HUMAN MANUAL / AI AUTO] 공통 Tailnet과 실제 장치 확인

**담당: Tailnet Owner와 각 장치 소유자. 위치: 브라우저 관리 콘솔.** [Users](https://login.tailscale.com/admin/users)에서 기존 네 팀원의 현재 역할을 확인하고 합의된 목표 Owner 1명·Admin 3명으로 조정한다. 기존 사용자를 다시 초대하지 않는다. [Machines](https://login.tailscale.com/admin/machines)에서 승인된 노트북과 실제 연구 서버 세 대의 소유자·접속 상태를 확인한다. 각 장치의 메뉴에서 해당 소유자 이니셜을 사용해 표의 Tailscale 장치 이름을 지정하고, [DNS](https://login.tailscale.com/admin/dns)에서 MagicDNS를 확인한다. 실패 시 기존 설정을 유지하고 관리자가 상태를 확인한다.

**[AI AUTO]** 아래 명명 규칙과 실제 등록 장치를 대조한다. 실제 서버 소유자는 콘솔과 소유자에게 확인한다.

| 팀원 | 이니셜 | 노트북 | 서버(소유 시) | 공동 관리자 |
| --- | --- | --- | --- | --- |
| 최지웅 | cjw | wt-client-cjw | wt-node-cjw | wt-cjw |
| 박현석 | phs | wt-client-phs | wt-node-phs | wt-phs |
| 김호원 | khw | wt-client-khw | wt-node-khw | wt-khw |
| 이주언 | lje | wt-client-lje | wt-node-lje | wt-lje |

서버 태그는 `tag:wt-node-{initial}`, 서버 발신 계정은 `wt-link-{initial}`, 서비스 계정은 `wt-agent`다. Tailscale 장치 이름, OS hostname, Linux 사용자명과 Herdr 라벨은 서로 다르다. 실제 IP·사용자 ID·인증 상태 파일은 비공개로 관리한다.

<a id="step-8-team-accounts"></a>

### STEP 8. [HUMAN CLI / AI AUTO] 공동 관리자와 실행 계정

**담당: 각 서버 소유자와 AI. 위치: 각 연구 서버의 기존 관리자 계정.** 소유자가 로컬 복구 콘솔을 확보하고 전용 노드 사용 및 네 명의 관리자 신원을 확인한다. 기존 동일 이름 계정과 홈의 소유자를 검토한다. `wt-cjw`, `wt-phs`, `wt-khw`, `wt-lje`는 각각 독립된 공동 관리자이며 `wt-link-*`에는 기본 관리자 권한을 부여하지 않는다. 기존 개인 계정은 유지한다.

**[AI AUTO]** 서버마다 변경안을 확인한다. 원격 대상에서 sudo 비밀번호가 필요하면 명령 앞에 `WT_ASK_BECOME_PASS=1`을 붙인다.

```sh
cd ~/Projects/wt-infra
./bootstrap.sh team-check -e wt_dedicated_node_consent=true -e wt_confirm_team_identities=true
```

내용과 동의를 확인한 뒤 적용한다. **[HUMAN CLI]** 필요한 최초 sudo 인증은 소유자가 직접 입력한다.

```sh
./bootstrap.sh team-apply -e wt_dedicated_node_consent=true -e wt_confirm_team_identities=true
```

이 규칙은 네 관리자에게 비밀번호 없는 전체 sudo를 부여한다. `wt-agent`에도 별도 동의한 경우에만 두 명령에 `-e wt_agent_root=true`를 추가한다. `wt-agent`는 nologin 서비스 계정이며 Herdr·Codex의 실제 개인 실행 계정과 다르다. 검증 실패 시 적용을 중단하고 [백업·복구 절차](docs/team-integration.md#기존-노드-적용)를 따른다. 기존 다른 sudoers 규칙은 자동 제거되지 않는다.

계정별 Full Access는 기본 활성화하지 않는 **실험적 선택 기능**이다. 개인 홈이 아닌 별도 승인된 연구 계정에서만 [AI CLI 프로필 가이드](docs/ai-cli-profile.md)에 따라 audit/check/apply/restore를 사용한다. 실제 세션별 전파는 별도 검증한다.

### STEP 9. [HUMAN MANUAL / HUMAN CLI] 정책과 서버 태그 적용

**담당: Tailnet 정책 관리자. 위치: 브라우저 [Access controls](https://login.tailscale.com/admin/acls).** 기존 정책을 비공개로 백업하고, 실제 사용자·승인된 노트북·서버 태그와 Linux 계정 매핑을 확인한다. [정책 예시](examples/team/tailnet-policy.example.json)는 가상 값이므로 그대로 업로드하거나 기존 정책 전체를 덮어쓰지 않는다. 필요한 허용 규칙과 테스트만 병합하고 기존의 더 넓은 ACL·grant 및 SSH 규칙과의 충돌을 검토한다. TCP 22 네트워크 허용과 Tailscale SSH 규칙이 모두 필요하다. 서버 간 방향은 별도로 승인한다.

정책 편집기에서 허용·거부 테스트를 통과한 뒤 저장하고 [Machines](https://login.tailscale.com/admin/machines)에서 실제 서버에 해당 태그를 부여한다. 노트북은 개인 사용자 신원을 유지한다. 태그는 기존 사용자 소유권을 대체하므로 `autogroup:self`에 의존한 연결이 끊길 수 있다. 실패하면 확보한 로컬 콘솔에서 복구하고 이전 정책과 장치 신원을 확인한다. 자세한 [정책 검증·복구](docs/team-integration.md#step-79-정책-예시를-현재-tailnet에-맞게-병합)를 따른다.

**[HUMAN CLI] 담당: 각 서버 소유자. 위치: 해당 서버 로컬 콘솔.** STEP 3에서 이미 Tailscale SSH를 켰다면 이 명령을 건너뛴다. 아직 켜지 않은 서버에서만 정책과 복구 경로를 확인한 뒤 실행한다. 이 명령은 기존 Tailscale SSH 연결을 끊을 수 있다.

```sh
sudo tailscale set --ssh
tailscale status
```

기존에 설정된 장치도 동일 명령을 원격 연결에서 반복하지 않는다. 별도의 OpenSSH 서버 설치나 인터넷 SSH 포트 공개는 필요 없다.

### STEP 10. [HUMAN CLI / AI AUTO] 팀 교차 SSH 검증

**담당: 각 팀원. 위치: 승인된 본인 노트북.** Linux·macOS 또는 WSL처럼 Bash와 Python 3을 사용할 수 있는 환경에서 각자 저장소와 별도 개인화 설정을 준비한다. Windows에서 WSL을 쓰는 경우 해당 환경의 Tailscale 연결을 먼저 확인한다. 이미 체크아웃이 있으면 복제하지 않는다. 서버에 만든 설정이나 인증정보를 복사하지 않는다.

```sh
mkdir -p ~/Projects
if [ ! -e ~/Projects/wt-infra ]; then
  git clone https://github.com/whatevertakes/wt-infra.git ~/Projects/wt-infra
fi
cd ~/Projects/wt-infra
./bootstrap.sh init
```

본인 이니셜과 `client` 역할을 선택한다. 복제나 로그인에 실패하면 본인의 GitHub 접근을 확인한다. 해당 도구를 사용할 수 없는 노트북은 각자 `wt-{본인이니셜}`과 실제 서버 이름으로 직접 접속한다.

실제 서버 소유자를 확인한 후 개인화된 접속·SSH config 제안을 출력한다. `cjw`, `phs`, `khw`, `lje` 중 실제 서버 소유자의 이니셜을 입력한다.

```sh
printf '서버 소유자 이니셜: '
read -r WT_SERVER_INITIAL
./bootstrap.sh identity --target "$WT_SERVER_INITIAL"
```

출력된 `ssh wt-...@wt-node-...` 명령을 실행하고 원격에서 `whoami`와 `sudo -n id -u`를 확인한다. 마지막 명령은 `0`을 출력해야 한다. `~/.ssh/config`에 별칭을 추가한다면 기존 항목부터 확인한다. 각 팀원은 실제 서버 세 대에 반복한다. **[AI AUTO]** 4×3 결과와 승인된 서버 간 `wt-link-*` 방향은 별도로 비공개 기록하고, 다른 사용자·root·wt-agent 및 미승인 장치의 예상 거부도 확인한다. 실패 시 DNS, `tailscale status`, 정책, 태그와 계정을 확인한다. [연결 매트릭스와 복구](docs/team-integration.md#step-10-ssh-별칭과-교차-검증)를 참고한다.

### STEP 11. [HUMAN CLI / AI AUTO] Herdr Machines 연결

**담당: 각 계정 소유자. 위치: 각자의 클라이언트와 원격 공동 관리자 계정.** 먼저 STEP 10의 SSH가 성공해야 한다. 원격의 자신의 공동 관리자 계정에서 다음을 확인한다.

```sh
whoami
printf '%s\n' "$HOME"
export PATH="$HOME/.local/bin:$PATH"
command -v herdr
codex --version
codex login status
```

Herdr가 없다면 해당 계정에 접근 가능한 wt-infra 체크아웃을 준비하고 그 경로에서 `./bootstrap.sh herdr-check`를 검토한 뒤 `./bootstrap.sh herdr-apply`를 실행한다. 원격 계정에 필요한 GitHub·Codex 인증은 본인이 완료한다. 타인 홈이나 인증 파일은 복사하지 않는다. `codex login status`가 실패하면 본인이 `codex login`을 시작하고 브라우저 인증을 완료한다.

클라이언트에 Herdr가 설치되어 있어야 한다. `herdr --version`으로 확인하고 없다면 해당 클라이언트의 [공식 설치 안내](https://herdr.dev/tui/docs/install/)를 따른다. 클라이언트에서 STEP 10의 `./bootstrap.sh identity --target ...` 출력 중 `herdr machine add ... --label ...` 명령을 실행한다. Herdr가 원격 설치나 교체를 제안하면 기존 바이너리와 세션을 확인한다. 등록한 라벨을 입력해 상태를 확인한다.

```sh
herdr machine list --json
printf '등록한 Herdr 라벨: '
read -r WT_MACHINE_LABEL
herdr machine status "$WT_MACHINE_LABEL" --json
herdr --machine "$WT_MACHINE_LABEL" agent list
```

**[AI AUTO]** 원격에서 새로 확인한 테스트 전용 에이전트에 무해한 고유 표식을 요청하고 결과·후속 지시·분리 후 재접속을 확인한다. 명령 예시는 [Herdr 인수 시험](docs/team-integration.md#step-11-herdr-machines-원격-인수-시험)을 따른다. timeout은 전달 실패 확정이 아니므로 원격 상태와 부작용을 확인하기 전 재전송하지 않는다. Tailscale SSH와 Herdr Machines의 실제 호환성은 아직 미검증이다. 자동 작업 큐나 분산 스케줄러는 제공하지 않는다.

### STEP 12. [AI AUTO / HUMAN CLI / HUMAN MANUAL] 최종 인수 및 인계

**[AI AUTO]** 각 노드에서 `./bootstrap.sh verify`와 실제 Rootless Docker 컨테이너, KVM 가속 게스트, CPU·RAM·SSD·GPU 상태를 확인한다. 패키지 설치 또는 verify 성공만으로 전체 환경이나 격리가 증명되지는 않는다. **[HUMAN CLI]** 재부팅이 필요하면 작업을 보존하고 합의된 유지보수 시간에 실행한다. **[HUMAN MANUAL]** 관리자와 팀원은 다음 공동 인수 결과를 확인한다.

- [ ] Tailnet의 역할·장치·서버 소유자, 정책 백업과 허용·거부 테스트.
- [ ] 네 팀원 × 세 서버 SSH 및 공동 관리자 sudo; 승인된 서버 간 연결의 별도 매트릭스.
- [ ] Herdr Machines 원격 목록·무해한 작업·후속 지시·연결 단절 후 재접속.
- [ ] 재부팅 후 접근과 서비스, Rootless Docker·KVM 실제 실행.
- [ ] 별도 승인된 유지보수 시간에 CPU·RAM·SSD·GPU·네트워크의 최대 지속 혼합 부하와 온도·스왑·관리 응답성 측정.

미실행 항목은 PASS로 기록하지 않는다. 증거와 실제 장치 정보는 비공개로 인계한다. 실패 시 [운영·복구 가이드](docs/team-integration.md)와 [BLOCKERS.md](BLOCKERS.md)를 확인한다.

<a id="update-existing-node"></a>

## 기존 설치 노드 업데이트

**[HUMAN CLI] 실행 위치: 기존 연구 서버의 개인 관리자 계정.** 먼저 진행 중인 세션과 로컬 변경을 보존한다. `git status --short`에 변경이 있으면 먼저 따로 보존하고, 브랜치 전환이나 pull이 실패하면 중단해 확인한다.

```sh
cd ~/Projects/wt-infra
git status --short
git switch main
git pull --ff-only
./bootstrap.sh init
./bootstrap.sh identity
./bootstrap.sh audit
./bootstrap.sh verify
```

이미 초기화한 경우 기존 설정을 유지한다. 사용자 또는 역할이 다르면 덮어쓰지 않으므로 로컬 설정을 확인한다. 기존 Herdr·Tailscale·인증을 다시 설치하거나 등록하지 않고 STEP 7부터 진행한다. 필요한 변경만 check 후 apply하며 팀 계정 적용과 원복은 [STEP 8](#step-8-team-accounts)을 따른다.

<a id="start-personal-research"></a>

## 개인 연구 시작

- 승인된 연구 대상과 작업 파일은 `/srv/wt/projects`, `/srv/wt/workspace` (wt-agent 소유), 결과는 `/srv/wt/artifacts`, 체크포인트는 `/srv/wt/checkpoints`에 보관한다.
- 신뢰할 수 없는 코드는 호스트에서 직접 빌드하거나 퍼징하지 않는다. 별도로 검증된 실행 경계에서만 실행한다. `--network none`과 자원 제한을 적용한 Rootless Docker 또는 네트워크 없는 KVM은 검증이 필요한 구성 요소다. [실행 예제](examples/local-harness/README.md). 이 구성만으로 악성 코드에 대한 격리가 보장되지는 않는다.
- 개인 계정으로 로그인한 Codex를 Herdr pane에서 사용한다. 허가된 대상만 연구한다.
- 장시간 연구 중 `sensors`, `htop`, `curl -s 127.0.0.1:9100/metrics`, `journalctl -k`로 상태를 확인한다.

<a id="standard-environment"></a>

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
