# 작업 기록 — PR #9

2026-12-01: PR #9 (`infra/team-research-integration`)에서 전용 연구 노드 팀 계정, Tailscale 정책, Herdr 운영 절차, AI CLI 프로필을 통합 중이다. 실제 팀 Tailnet과 물리 노드 설정은 이 작업에서 변경하지 않는다. 외부 대상 연구는 범위 밖이다.

- 기준 main: `c27063f1c42e7a110cc803c6b5b1303ac641760d`; 초안 커밋 `28aacb92b2aca3aca3462879b58b36b3a9c30ea7`.
- 현재 노드에서 choijiwng과 wt-agent의 `sudo -n` root 실행 성공. sudoers 전체 문법 정상, 관련 파일 root:root 0440 확인. wt-agent rootless Docker는 네트워크 없는 hello-world 실행 성공. 물리 노드 전체 적격성 증거는 아님.
- 기존 플레이북 syntax-check 및 Python 테스트 4개 통과. 전체 Ansible lint 기본 프로필은 기존 위반 15건; 최소 프로필 통과. ShellCheck 기존 경고 수정 중. 격리 Ubuntu의 실제 적용·반복·롤백, 신규 CLI 정책 유효성은 진행 중이다.
- 독립 병렬 작업: 팀 계정 sudoers 안전성·격리 테스트, AI CLI 설정과 테스트, Tailscale/Herdr 문서 및 템플릿. 각 작업 결과 통합 후 전체 회귀 및 코드 검토가 필요하다.
- 남은 공동 인수: 실제 서버 소유자·Tailnet 정책 확인, 네 팀원 × 세 서버 SSH, 승인 서버 간 연결, Herdr Machines, 재부팅과 지속 혼합 부하. 실제 접속 상태 또는 보유자를 추정하지 않는다.
- 중단 후 `git status -sb`, `git diff`, `gh pr view 9`로 변경 및 PR/CI를 확인하고, 완료하지 않은 검증부터 이어간다. 인증정보·실제 IP는 기록하지 않는다.

진행 갱신: 계정 플레이북에 sudoers 전체 선검사, 개별 파일 검증, 실패 시 기존 내용 복원 및 실제 sudo 검사를 추가했다. 격리 Ubuntu 24.04 컨테이너에서 최초·반복 적용, 기존 홈 보존, 5개 실행 계정의 sudo, 링크 계정 거부 및 강제 실패 복원을 확인했다. 재현 스크립트 `tests/team-accounts-container.sh`의 최종 재검증 중이다. 별도 연구 계정의 AI CLI 설정에 audit/check/apply/restore, 비밀을 포함할 수 있는 개인 백업, 잠금 및 충돌 거부를 추가했다. 임시 홈 테스트 6개 및 Codex app-server 설정 읽기 확인; 실제 AI 실행/Claude/Herdr/원격/resume/child 효과는 미검증이다. 정책 예시의 구조 테스트 3개 통과, 실제 콘솔 정책 검증은 미실시. CI에 lint, ShellCheck, Python, 컨테이너 시험을 추가했다. 다음: 전체 재검증, 독립 리뷰 반영, PR #9 push 및 CI 결과 확인. 개인 계정·현행 세션·Tailnet은 변경하지 않았다.

최종 컨테이너 재검증: Ubuntu 24.04/Ansible 2.16에서 명시 동의 거부, 서비스 계정 부재 및 기존 홈 충돌 시 사전 중단, check 모드 비변경, 신규 홈 0700, 최초·재적용, 기존 사용자 파일 보존, sudo 권한 및 충돌 시 복원을 통과했다. 새 플레이북 둘의 기본 ansible-lint 전체 프로필, 저장소 최소 프로필, ShellCheck도 통과했다. 해당 테스트는 물리 노드나 재부팅 검증이 아니다.

2026-12-01 후속: Notion Runbook 5개에 최신 권한·팀 연결·실험 상태를 반영했다. `bootstrap.sh init`, `identity`, `identity-audit`과 개인화 제안 및 단위 테스트를 추가했다. Codex 비대화형 신규·resume과 Herdr pane·에이전트 및 하위 에이전트의 무해한 workspace-write 동작을 확인했다. Full Access 전파 및 Claude 인증은 미검증이며 프로필은 실험적 선택 기능이다. 기존 Ansible lint 15건 중 14건 수정; Herdr 신규 디렉터리 기본 umask를 변경하지 않기 위해 risky-file-permissions 한 건은 남겼다.
