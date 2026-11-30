# 팀 통합과 마이그레이션

**검증 범위:** 계정 플레이북은 격리된 Ubuntu 컨테이너에서 최초·반복 적용 및 실패 복원을 시험했다. 물리 노드와 재부팅 후 검증은 아직 하지 않았다. 이 문서는 실제 팀 적용의 증거가 아니다. 개인 인증과 기존 세션은 유지한다. 서버 세 대의 소유자는 Machines와 소유자에게 확인한다. CJW/PHS/KHW는 예시일 뿐이다.

## 공통 개인화

**[HUMAN CLI]** 각 사용자는 자신의 장치에서 `./bootstrap.sh init`을 한 번 실행하여 이니셜과 server/client 역할을 확인한다. 자동 감지한 OS·기존 계정·하드웨어·설치 및 인증 상태는 로컬 화면에서만 확인한다. **[AI AUTO]** 이후 `./bootstrap.sh identity --target 서버이니셜`로 개인 계정, 대상 SSH alias와 Herdr 라벨 제안을 생성하고, `./bootstrap.sh identity-audit`으로 상태를 확인한다. 설정은 비밀을 포함하지 않는 사용자별 `~/.config/wt-infra/identity.json`이고 반복 실행 시 보존된다. 이 설정은 실제 장치와 중앙 정책을 변경하지 않는다. 서버 보유자는 실사 후 선택한다. 변경이 필요하면 해당 로컬 파일을 백업하고 검토한다.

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
./bootstrap.sh team-check -e wt_dedicated_node_consent=true -e wt_confirm_team_identities=true
./bootstrap.sh team-apply -e wt_dedicated_node_consent=true -e wt_confirm_team_identities=true
```

격리 테스트를 완료하고 기존 동일 이름 계정의 소유자와 용도를 확인한 다음 체크 결과를 검토하고 apply한다. 자동 판단은 컨트롤러의 로컬 sudo를 기준으로 하므로 원격 노드의 상태와 다를 수 있다. 원격 sudo 인증이 필요하면 각 명령 앞에 `WT_ASK_BECOME_PASS=1`을, 대상이 NOPASSWD면 `WT_ASK_BECOME_PASS=0`을 붙인다. wt-agent에 별도 root 권한을 승인할 때만 두 명령에 `-e wt_agent_root=true`를 추가한다. 이 옵션을 나중에 생략해도 기존 파일은 자동 제거되지 않는다. 업데이트 전에 기존 파일을 비공개로 백업한다. 원복 시 기존 파일이 있었다면 해당 백업을 `visudo -cf`로 검증한 후 root:root 0440으로 복원하고, 새로 생성된 파일만 `sudo rm`으로 제거한다. 마지막으로 `sudo visudo -c`와 기존 관리자 접속을 확인한다. 기존 다른 sudoers 규칙은 제거하지 않으므로 파일 제거가 권한 철회를 보장하지 않는다. 각 계정의 `sudo -n -l`과 실제 `sudo -n id -u`로 확인하고 기존 규칙도 별도로 검토한다. 계정과 홈은 삭제하지 않는다. 기존 개인 실행 계정에는 자동으로 새 권한이 부여되지 않는다.

**[AI AUTO]** 적용 후 각 실제 실행 계정에서 `id`, `sudo -n id -u`, `command -v codex`, `command -v herdr`를 확인한다. 결과 `0`은 그 계정의 root 접근을 뜻한다. `sudo -n` 실패나 기존 sudoers의 추가 권한은 별도 조사한다. 기존 사용자·그룹·인증 파일을 변경하지 않는다. 서비스 계정의 nologin은 `sudo -u wt-agent` 같은 명시적 실행을 막지 않는다.

## Tailnet

**[HUMAN MANUAL]** Tailnet Owner가 [Users](https://login.tailscale.com/admin/users)에서 4명의 현재 역할을 확인하고 합의 후 Owner 1명, Admin 3명으로 조정한다. 기존 팀원을 다시 초대하지 않는다. [Machines](https://login.tailscale.com/admin/machines)에서 실제 서버 소유자, 장치 등록과 승인, 이름을 확인한다. [DNS](https://login.tailscale.com/admin/dns)에서 MagicDNS를 확인한다. 변경 실패 시 기존 설정을 복원하고 콘솔로 복구한다. 완료 후 AI에 상태 검사를 요청한다.

**[HUMAN MANUAL]** 정책 관리자는 [Access controls](https://login.tailscale.com/admin/acls)에서 기존 정책을 비공개로 백업하고 실제 사용자 ID, 승인된 원본 장치, 서버 태그, 각 개인의 Linux 로그인 계정과 서버 발신 계정을 검토한다. 네트워크 TCP 22 허용과 별도의 SSH 규칙이 모두 필요하다. 기존 정책과 중복 허용이 있으면 거부 테스트가 무효가 될 수 있다. 공식 정책 편집기의 검증과 허용·거부 테스트를 통과한 뒤 저장하고 Machines에서 서버 태그를 지정한다. 태그는 기존 사용자 소유 신원을 대체하므로 로컬 콘솔과 이전 정책을 확보한다. 실패 시 정책과 태그를 복원하고 기존 접근을 확인한 뒤 AI 검증을 재개한다. 개인 노트북에는 서버 태그를 부여하지 않는다. 실제 이메일·IP·정책 백업은 공개 Git에 넣지 않는다. [Tailscale SSH](https://tailscale.com/docs/features/tailscale-ssh), [정책 문법](https://tailscale.com/docs/reference/syntax/policy-file).

**[HUMAN CLI]** 각 노드의 기존 관리자 계정에서, 정책과 콘솔 복구 준비 후 `sudo tailscale set --ssh`를 실행한다. 각 팀원은 자신의 사용자 신원 노트북에서 `ssh wt-본인이니셜@실제서버이름`으로 각 노드에 접속해 `whoami`와 `sudo -n id -u`를 확인한다. 개인별 다른 계정, root, wt-agent 직접 로그인과 승인되지 않은 장치에 대한 거부도 확인한다. 네 명 × 세 서버 12회 및 승인된 서버 간 방향별 결과는 비공개 기록에 남긴다. 미실행은 미검증이다.

## Herdr와 AI CLI

각 개인 계정의 독립 HOME과 인증을 사용한다. Herdr는 계정별 세션을 관리한다. 원격 계정에 Herdr와 해당 사용자의 CLI 인증을 따로 준비하고 `herdr machine add wt-cjw@실제서버이름 --label wt-node-소유자-cjw`, `herdr machine status wt-node-소유자-cjw --json`을 실행한다. 자세한 절차와 timeout 중복 방지는 [Herdr 안내](herdr-integration.md) 및 [공식 문서](https://herdr.dev/tui/docs/connecting-machines/)를 따른다. Tailscale SSH 포워딩과 재접속은 실제 노드에서 아직 미검증이다. timeout 이후 상태와 결과를 확인하기 전에 재전송하지 않는다.

AI CLI Full Access는 계정별 명시적 동의 후 [프로필 안내](ai-cli-profile.md)의 audit/check/apply/restore로 설정할 수 있다. 설치 버전의 설정 우선순위와 Herdr 신규·재개·원격·서브에이전트 유효 설정은 별도 검증해야 한다. 기존 개인 설정, 모델, 인증 및 제품 안전 정책을 보존한다.

## 최종 검증

**[AI AUTO]** 기존 `./bootstrap.sh verify`와 실제 rootless Docker 실행, KVM 가속 게스트, CPU/RAM/SSD/GPU/네트워크/온도/스왑 및 응답성을 확인한다. 최대 지속 혼합 부하는 별도의 승인된 유지보수 시간에 독립 감시와 장치별 중단 한계를 정한 후 평가한다. 재부팅 후 접근과 서비스를 확인한다. 완료하지 않은 항목은 PASS로 기록하지 않는다.

## STEP 7–9. 정책 예시를 현재 Tailnet에 맞게 병합

[정책 예시](../examples/team/tailnet-policy.example.json)는 **가상 ID와 가상 IP를 사용한 참고 파일이며 실제 정책 전체가 아니다. 그대로 업로드하거나 기존 정책을 대체하지 않는다.** 현재 정책, 기기 소유권 및 장치 승인이 확인되지 않았다. 예시는 네 서버 후보의 태그와 모든 서로 다른 서버 간 방향을 보여 준다. 실제 세 서버만 선택하고 승인되지 않은 서버 간 `acls`, `ssh`, `sshTests` 항목을 제거한다. 서버 간 연결을 승인하지 않았다면 서버 발신 규칙 전체를 제거한다. 예시의 `*.invalid` ID와 `100.64.100.*` 주소는 실제 정보를 뜻하지 않는다.

**[HUMAN MANUAL] 담당: Tailnet Owner 또는 정책 관리자. 위치: 브라우저 [Access controls](https://login.tailscale.com/admin/acls).** 기존 전체 HuJSON을 비공개 장소에 백업하고 복구 담당자·로컬 콘솔과 변경 시간을 확보한다. 현재 정책의 기존 `tagOwners`, `hosts`, `acls` 또는 `grants`, `ssh`, `tests`, `sshTests`에 필요한 항목만 병합한다. 사용자별 ID를 각자의 `wt-*`에 1:1로 넣고, 승인한 개인 소유 노트북의 실제 Tailnet IP만 `hosts`에 비공개로 기록한다. 서버 이름과 소유권을 확인하여 해당 태그만 남긴다. SSH `action: check`는 사용자 재인증이 필요하며 기본 유효 기간은 공식 정책에 따른다. 서버 태그에서 시작하는 SSH는 `check`를 지원하지 않으므로 예시에서는 `accept`를 사용한다. 태그를 부여할 권한은 신뢰한 관리자에게만 둔다.

예시는 네트워크 ACL의 기기 IP 제한과 SSH 규칙의 사용자 ID/계정 제한을 함께 사용한다. 사용자 ID 규칙 하나만으로 특정 노트북만 허용되지 않는다. **기존의 더 넓은 ACL 또는 grant가 있으면 IP 제한을 우회할 수 있으며, 다른 SSH 규칙이 타인 계정이나 root 로그인을 허용할 수도 있다.** 기존 허용 규칙은 합집합으로 작동하고 SSH `check`가 겹치는 `accept`보다 우선한다. 필요한 기존 접근을 유지하면서 모든 다른 규칙과 회귀 테스트를 검토한다. 승인되지 않은 기기의 네트워크 거부와 사용자별 다른 계정·root·wt-agent SSH 거부를 반드시 시험한다. 예시의 `tests`와 `sshTests`는 정책 편집기 서버 검증에서 실행되며, 로컬 JSON 구조 검사만으로 실제 정책의 유효성이나 기기별 접근이 증명되지는 않는다.

**[HUMAN MANUAL] 담당: 정책 관리자. 위치: Access controls의 정책 편집기.** 교체한 전체 정책과 테스트를 검증하고 저장한다. 실패 시 기존 정책을 유지하고 오류 및 더 넓은 규칙의 충돌을 해결한다. 적용 후 [Machines](https://login.tailscale.com/admin/machines)에서 실제 서버에 해당 태그를 지정하고, 각 노트북의 사용자 소유 신원과 승인 상태가 유지되는지 확인한다. 태그는 장치의 사용자 소유 신원을 대체한다. 기존 `autogroup:self` 경로가 끊길 수 있다. 성공 기준은 정책 저장만이 아니라 정책 테스트와 실제 접근 매트릭스 통과다. 실패하면 콘솔에서 백업 정책을 복원하고 서버의 실제 소유 신원을 확인·필요 시 재인증한다. 태그만 제거하면 이전 사용자 소유권이 자동 복구된다고 가정하지 않는다. 이후 AI에게 장치 상태와 매트릭스 검증을 시작하게 한다.

**[HUMAN CLI] 담당: 각 서버 소유자. 위치: 서버 로컬 콘솔.** 중앙 정책 준비 후 아래를 실행한다. `tailscale set --ssh`는 기존 Tailscale SSH 연결을 멈출 수 있으므로 원격 셸만 있는 상태에서 실행하지 않는다.

```bash
sudo tailscale set --ssh
tailscale status
```

기대 결과는 노드가 공통 Tailnet에 연결되고 다음 단계의 해당 계정 SSH가 성공하는 것이다. 실패하면 로컬 콘솔에서 `sudo systemctl status tailscaled --no-pager`, `tailscale status`를 확인하고 관리자에게 정책 복원을 요청한다. `--ssh=false`도 기존 연결을 끊을 수 있으므로 콘솔에서만 복구 절차로 사용한다. 상태 출력은 IP와 사용자 정보를 포함할 수 있으므로 공개하지 않는다.

## STEP 10. SSH 별칭과 교차 검증

**[HUMAN CLI] 담당: 각 팀원. 위치: 각자 승인된 노트북.** 아래는 CJW 본인이 PHS 소유 서버에 접속하는 예시다. 실제 보유자를 확인해 `phs`를 바꾸며 각 팀원은 자신의 `wt-*` 계정을 사용한다. 서버 세 대의 별칭을 각각 생성한다. 기존 `~/.ssh/config`와 동일 `Host` 항목을 검토하고 덮어쓰지 않는다. SSH 설정은 선택사항이다.

```sshconfig
Host phs
    HostName wt-node-phs
    User wt-cjw
    ServerAliveInterval 30
    ServerAliveCountMax 3
    ForwardAgent no
```

```bash
ssh -G phs | grep -E '^(hostname|user|forwardagent) '
ssh phs 'id; hostname; sudo -n id -u'
```

기대 결과는 실제 목적지와 `wt-cjw`, 그리고 마지막 줄 `0`이다. `ssh -G`는 평가 결과만 보여 주며 연결 검증이 아니다. 실패 시 `tailscale status`, `tailscale ping wt-node-phs`, `ssh -v phs`로 DNS, 연결, 정책과 계정을 구분한다. `tailscale ping` 실패만으로 SSH가 불가능하다고 결론 내리지 않는다. 호스트 키 변경은 관리자가 확인하기 전 무시하지 않는다. 그 후 각자의 다른 두 서버에 반복하고 아래 매트릭스에 기록한다.

| 팀원 / 서버 | 실제 서버 A | 실제 서버 B | 실제 서버 C |
| --- | --- | --- | --- |
| CJW / wt-cjw | 미검증 | 미검증 | 미검증 |
| PHS / wt-phs | 미검증 | 미검증 | 미검증 |
| KHW / wt-khw | 미검증 | 미검증 | 미검증 |
| LJE / wt-lje | 미검증 | 미검증 | 미검증 |

각 칸에 실제 이름, 시각, 원격 `whoami`, hostname, `sudo -n id -u`, 결과를 팀 내부에 보관한다. 승인된 서버 간 연결은 별도 표로 각 출발 태그 → 목적 태그 → `wt-link-출발자` 방향을 기록한다. 실제 대상은 각 3대 확인 후 정한다. 승인되지 않은 연결과 다른 사용자 계정, root, wt-agent 거부 및 기존 관리자 접근을 확인한다. 전체 sudo는 개인 홈을 기술적으로 보호하지 않는다.

## STEP 11. Herdr Machines 원격 인수 시험

**[HUMAN CLI] 담당: 각 개인 계정 소유자. 위치: 노트북 및 자신의 원격 계정.** 먼저 SSH로 원격 로그인하여 `whoami`, `printf '%s\n' "$HOME"`, `herdr --version`, `codex --version`, `codex login status`를 확인한다. 원격 계정의 Herdr는 해당 계정으로 기존 `herdr-apply` 절차를 사용하며 인증은 본인이 한다. 서로의 인증 파일은 복사하지 않는다. Herdr는 각 원격 계정의 세션과 프로세스를 별도로 관리한다. 다음은 CJW→PHS 예시다.

```bash
herdr machine --help
herdr machine add wt-cjw@wt-node-phs --label wt-node-phs-cjw
herdr machine list --json
herdr machine status wt-node-phs-cjw --json
herdr --machine wt-node-phs-cjw agent list
```

`machine add`는 대화형으로 원격 설치나 교체를 제안할 수 있다. 기존 바이너리, 세션 및 인증을 확인하고 교체는 별도 검토한다. 연결 실패 시 일반 SSH와 계정·버전·경로를 확인한다. `herdr machine reconnect wt-node-phs-cjw`로 터미널에서 인증을 갱신하고 다시 status를 확인한다. Tailscale SSH 인증과 Herdr API 포워딩은 실제 환경에서 아직 검증되지 않았다. 공식 [Machines](https://herdr.dev/tui/docs/connecting-machines/) 문서와 설치된 버전의 `--help`를 함께 따른다.

**[AI AUTO]** 원격 대상에서 새로 조회한 테스트 전용 idle/done 에이전트 ID를 사용하여 무해한 고유 표식만 요청한다. `TEST_AGENT`를 실제 ID로 치환한다. 기존 팀원 pane을 재사용하지 않는다.

```bash
herdr --machine wt-node-phs-cjw agent get TEST_AGENT
herdr --machine wt-node-phs-cjw agent prompt TEST_AGENT '도구를 사용하지 말고 WT-REMOTE-TEST-001만 출력해.' --wait --timeout 120000
herdr --machine wt-node-phs-cjw agent read TEST_AGENT --source recent --lines 40
```

고유 표식이 출력된 것을 확인한 후 별도 표식으로 후속 지시를 보내고, 분리·재접속 후 세션과 결과를 확인한다. timeout이나 연결 단절은 전달 실패를 뜻하지 않는다. 원격 상태와 결과 및 부작용을 먼저 조사하고 자동 재전송하지 않는다. `done`만으로 정확히 한 번 실행되었다고 추정하지 않는다. 작업 ID와 결과를 비공개로 보관한다. 작업 큐, 자동 재개 및 분산 스케줄러는 제공하지 않는다.

## STEP 12. 공동 인수 체크리스트

- [ ] 공통 Tailnet 4명, Owner 1명 + Admin 3명과 노트북·서버의 실제 소유자 확인.
- [ ] 정책 백업, 실제 승인 장치와 사용자 매핑, 정책 테스트 및 기존 접근 회귀 확인.
- [ ] 4×3 공동 관리자 접속과 비대화형 root, 예상 거부 및 기존 개인 관리자 연결 확인.
- [ ] 승인된 서버 간 방향별 `wt-link-*` 접속 및 해당 계정 권한 확인.
- [ ] Herdr 각 사용자 로컬 세션, 원격 목록·작업·후속 지시·재접속과 timeout 확인.
- [ ] Rootless Docker 실제 실행, KVM 가속 게스트, CPU·RAM·스토리지·GPU 상태와 재부팅 후 서비스 확인.
- [ ] 승인된 별도 유지보수 시간에 CPU·RAM·SSD·GPU·네트워크의 최대 지속 혼합 부하, 온도·스왑·관리 응답성을 독립 감시로 검증.
