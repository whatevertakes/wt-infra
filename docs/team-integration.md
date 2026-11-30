# 팀 통합과 마이그레이션

**미완성 초안:** 계정 플레이북은 격리된 Ubuntu에서 적용·멱등성·롤백 시험을 거치지 않았다. 해당 검증이 끝나기 전 실제 노드에 적용하지 않는다. 이 문서는 설치 설계이며 실제 팀 적용의 증거가 아니다. 개인 인증과 기존 세션은 유지한다. 서버 세 대의 소유자는 Machines와 소유자에게 확인한다. CJW/PHS/KHW는 예시일 뿐이다.

## 신원과 권한

각 팀원의 노트북은 `wt-client-{cjw,phs,khw,lje}`, 소유 서버는 `wt-node-{initial}`, 태그는 `tag:wt-node-{initial}`이다. Tailscale 장치 이름, OS hostname, Linux 사용자명, Herdr 라벨은 서로 별개다. SSH 별칭은 대상 소유자의 `cjw`, `phs`, `khw`, `lje`다. 서버마다 네 공동 관리자 `wt-cjw`, `wt-phs`, `wt-khw`, `wt-lje`를 둔다. 기존 개인 계정은 유지한다. `wt-link-{initial}`은 발신 서버 신원이며 기본 관리자 권한이 없다. `wt-agent`는 nologin 서비스 계정이며 Herdr나 Codex가 그 계정으로 실행된다는 의미가 아니다. 실제 실행 중인 프로세스의 UID, HOME, 인증 위치를 확인한다.

팀 관리자 NOPASSWD와 선택적 wt-agent NOPASSWD는 호스트 root와 동등하며 다른 사용자의 비밀에도 접근할 수 있다. 네 관리자 모두와 노드 소유자가 동의한 전용 노드에서만 사용한다. 신뢰할 수 없는 대상은 별도로 검증한 실행 경계에서 다룬다. 같은 호스트에서 root를 가진 프로세스는 하네스 규칙으로 격리되지 않는다.

## 기존 노드 적용

**[HUMAN CLI]** 노드 소유자가 콘솔을 확보하고 자신의 기존 관리자 계정에서 실행한다. 기존 세션은 종료하지 않는다. 저장소에 로컬 변경이 있으면 먼저 보존한다.

```bash
cd ~/Projects/wt-infra
git status --short
git pull --ff-only
./bootstrap.sh audit
./bootstrap.sh team-check -e wt_dedicated_node_consent=true
./bootstrap.sh team-apply -e wt_dedicated_node_consent=true
```

격리 테스트를 완료하고 기존 동일 이름 계정의 소유자와 용도를 확인한 다음 체크 결과를 검토하고 apply한다. wt-agent에 별도 root 권한을 승인할 때만 두 명령에 `-e wt_agent_root=true`를 추가한다. 이 옵션을 나중에 생략해도 기존 파일은 자동 제거되지 않는다. 원복은 콘솔에서 `sudo rm /etc/sudoers.d/91-wt-agent` 또는 팀 규칙에 대해 `sudo rm /etc/sudoers.d/90-wt-team` 후 `sudo visudo -c`다. 계정과 홈은 삭제하지 않는다. 기존 개인 실행 계정에는 자동으로 새 권한이 부여되지 않는다.

**[AI AUTO]** 적용 후 각 실제 실행 계정에서 `id`, `sudo -n id -u`, `command -v codex`, `command -v herdr`를 확인한다. 결과 `0`은 그 계정의 root 접근을 뜻한다. `sudo -n` 실패나 기존 sudoers의 추가 권한은 별도 조사한다. 기존 사용자·그룹·인증 파일을 변경하지 않는다. 서비스 계정의 nologin은 `sudo -u wt-agent` 같은 명시적 실행을 막지 않는다.

## Tailnet

**[HUMAN MANUAL]** Tailnet Owner가 [Users](https://login.tailscale.com/admin/users)에서 4명의 현재 역할을 확인하고 합의 후 Owner 1명, Admin 3명으로 조정한다. 기존 팀원을 다시 초대하지 않는다. [Machines](https://login.tailscale.com/admin/machines)에서 실제 서버 소유자, 장치 등록과 승인, 이름을 확인한다. [DNS](https://login.tailscale.com/admin/dns)에서 MagicDNS를 확인한다. 변경 실패 시 기존 설정을 복원하고 콘솔로 복구한다. 완료 후 AI에 상태 검사를 요청한다.

**[HUMAN MANUAL]** 정책 관리자는 [Access controls](https://login.tailscale.com/admin/acls)에서 기존 정책을 비공개로 백업하고 실제 사용자 ID, 승인된 원본 장치, 서버 태그, 각 개인의 Linux 로그인 계정과 서버 발신 계정을 검토한다. 네트워크 TCP 22 허용과 별도의 SSH 규칙이 모두 필요하다. 기존 정책과 중복 허용이 있으면 거부 테스트가 무효가 될 수 있다. 공식 정책 편집기의 검증과 허용·거부 테스트를 통과한 뒤 저장하고 Machines에서 서버 태그를 지정한다. 태그는 기존 사용자 소유 신원을 대체하므로 로컬 콘솔과 이전 정책을 확보한다. 실패 시 정책과 태그를 복원하고 기존 접근을 확인한 뒤 AI 검증을 재개한다. 개인 노트북에는 서버 태그를 부여하지 않는다. 실제 이메일·IP·정책 백업은 공개 Git에 넣지 않는다. [Tailscale SSH](https://tailscale.com/docs/features/tailscale-ssh), [정책 문법](https://tailscale.com/docs/reference/syntax/policy-file).

**[HUMAN CLI]** 각 노드의 기존 관리자 계정에서, 정책과 콘솔 복구 준비 후 `sudo tailscale set --ssh`를 실행한다. 각 팀원은 자신의 사용자 신원 노트북에서 `ssh wt-본인이니셜@실제서버이름`으로 각 노드에 접속해 `whoami`와 `sudo -n id -u`를 확인한다. 개인별 다른 계정, root, wt-agent 직접 로그인과 승인되지 않은 장치에 대한 거부도 확인한다. 네 명 × 세 서버 12회 및 승인된 서버 간 방향별 결과는 비공개 기록에 남긴다. 미실행은 미검증이다.

## Herdr와 AI CLI

각 개인 계정의 독립 HOME과 인증을 사용한다. Herdr는 계정별 세션을 관리한다. 원격 계정에 Herdr와 해당 사용자의 CLI 인증을 따로 준비하고 `herdr machine add wt-cjw@실제서버이름 --label wt-node-소유자-cjw`, `herdr machine status wt-node-소유자-cjw --json`을 실행한다. 자세한 절차와 timeout 중복 방지는 [Herdr 안내](herdr-integration.md) 및 [공식 문서](https://herdr.dev/tui/docs/connecting-machines/)를 따른다. Tailscale SSH 포워딩과 재접속은 실제 노드에서 아직 미검증이다. timeout 이후 상태와 결과를 확인하기 전에 재전송하지 않는다.

AI CLI Full Access 정책은 아직 자동 배포되지 않는다. 설치 버전의 설정 우선순위와 Herdr 신규·재개·원격·서브에이전트 유효 설정을 검증하기 전에는 적용 완료라고 보지 않는다. 기존 개인 설정, 모델, 인증 및 제품 안전 정책을 보존한다.

## 최종 검증

**[AI AUTO]** 기존 `./bootstrap.sh verify`와 실제 rootless Docker 실행, KVM 가속 게스트, CPU/RAM/SSD/GPU/네트워크/온도/스왑 및 응답성을 확인한다. 최대 지속 혼합 부하는 별도의 승인된 유지보수 시간에 독립 감시와 장치별 중단 한계를 정한 후 평가한다. 재부팅 후 접근과 서비스를 확인한다. 완료하지 않은 항목은 PASS로 기록하지 않는다.
