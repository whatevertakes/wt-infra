# 전용 연구 계정 AI CLI 프로필 (실험적 선택 기능)

**반드시 개인용 계정과 홈이 분리된 전용 WT 연구 실행 계정에만 적용한다.** 이 설정은 해당 Linux 계정의 모든 프로젝트에 영향을 주므로 기존 개인 홈에는 적용하지 않는다. Codex `approval_policy=never`, `sandbox_mode=danger-full-access`, Claude `permissions.defaultMode=bypassPermissions`는 승인과 샌드박스 제한을 줄인다. root sudo와 결합하면 해당 호스트 전체를 제어한다. 별도 검증된 격리 경계 없이 신뢰하지 않는 연구 대상을 실행하지 않는다. 제품의 관리 정책과 안전 정책은 변경하지 않는다.

**[AI AUTO]** 적용할 각 계정에서 다음 명령으로 현재 설정 요약과 예상 변경을 본다. 개인 인증, 모델 및 다른 설정 값은 출력하지 않는다.

```bash
./bootstrap.sh ai-audit
./bootstrap.sh ai-check
```

**[HUMAN CLI]** 전용 환경임을 소유자와 사용자가 합의한 후 해당 연구 계정에서 한 번 실행한다. `$HOME`을 공유하지 않고 팀원이 자신의 계정으로 각각 실행한다.

```bash
./bootstrap.sh ai-apply -e wt_ai_profile_consent=true
```

기존 설정을 사용자 전용 `~/.local/state/wt-ai-profile/`에 백업하고 원본의 인증·모델 설정을 보존한다. `apply` 반복은 멱등이다. 기존 파일이나 경로가 심볼릭 링크면 거부하며 관리 설정을 덮지 않는다. 원복 전에 기존 설정을 다른 도구가 바꿨으면 덮어쓰기를 거부한다. 원복할 때:

```bash
./bootstrap.sh ai-restore -e wt_ai_profile_consent=true
```

백업도 민감할 수 있으므로 공개하거나 Git에 추가하지 않는다. 실행 도중 중단되면 같은 restore를 시도하고 실패 시 백업 파일을 보존하며 변경 내역을 검토한다. `--home`은 별도 테스트 계정용이며 현 사용자 소유의 실제 디렉터리만 허용한다.

**[AI AUTO]** 새 프로세스와 원격 계정에서 `codex --version`, `claude --version`, `whoami`, `printf '%s\n' "$HOME"`을 확인한다. 설정 파일 존재만으로 유효한 권한이나 자율성을 증명하지 못한다. 각각의 CLI에서 무해한 로컬 임시 파일 생성 명령을 승인 프롬프트 없이 수행하는지 확인하고 결과를 기록한다. Codex의 프로젝트 설정, CLI 인자, 관리 requirements와 Claude의 프로젝트·CLI·관리 설정은 기본값보다 우선하거나 정책을 제한할 수 있다. 관리 정책을 우회하지 않는다.

Herdr는 원격 Linux 사용자 계정과 그 계정의 HOME, Herdr 서버 및 PATH를 사용한다. 그 계정에 설정한 후 새 pane을 시작해 `whoami`와 HOME을 확인하고 새 에이전트에 같은 무해한 시험을 실시한다. 기존 서버 프로세스와 세션을 종료하거나 타인의 인증을 복사하지 않는다. `agent start`와 resume, SSH, 자식 에이전트, 비대화형 실행 및 재부팅 이후의 실제 유효 동작은 각각 확인해야 한다. 기존 실행 중인 세션에 새 설정이 즉시 적용된다고 가정하지 않는다. 향후 CLI는 공식 설정과 검증을 추가하기 전 기본 적용 대상이 아니다.

공식 참고: [Codex 설정](https://developers.openai.com/codex/config-reference/), [Claude 설정 우선순위](https://code.claude.com/docs/en/settings), [Herdr Machines](https://herdr.dev/tui/docs/connecting-machines/). 확인한 설치 버전: Codex 0.172.0, Claude Code 2.1.332, Herdr 0.9.5. 버전 차이가 있으면 도움말과 동작을 다시 확인한다.

2026-12-01 기준 별도 임시 홈에서 설정 적용 및 복원 단위 시험과 Codex 0.172.0 app-server `config/read`의 두 값 읽기를 확인했다. 이는 실제 에이전트 명령 실행, 새 pane, 원격, resume, 하위 에이전트 또는 Claude 동작의 증거가 아니다.

2026-12-01 기준 별도 임시 작업 디렉터리에서 workspace-write Codex 신규·resume·Herdr 신규 pane과 하위 에이전트를 확인했다. 이는 Full Access 프로필의 실제 전파 확인은 아니다. 해당 프로필은 실제 세션 경로와 관리 정책을 확인할 때까지 기본 활성화하지 않는 실험적 선택 기능이다.
