# Tasks: GitHub Trending Discord Scheduler

**Input**: Design documents from `specs/001-trend-discord-scheduler/`
**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅

**Organization**: 유저 스토리 순서로 구성 — 각 단계가 독립적으로 테스트/배포 가능.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 병렬 실행 가능 (다른 파일, 의존성 없음)
- **[Story]**: 해당 유저 스토리 (US1, US2, US3)

---

## Phase 1: Setup

**Purpose**: 프로젝트 파일 뼈대 생성

- [ ] T001 Create empty `trend_notifier.py` and `.github/workflows/` directory at repository root

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 모든 유저 스토리가 의존하는 핵심 함수 — 먼저 완료되어야 함

- [ ] T002 Implement `fetch_trending_repos()` in `trend_notifier.py` — `urllib.request`로 `https://github.com/trending` 페이지를 가져오고 `html.parser` 서브클래스(`TrendingParser`)로 `article.Box-row` 단위를 파싱하여 `[{owner, name, url, stars, stars_today, language, description}]` 리스트를 반환; 파싱 실패 시 `RuntimeError` 발생

---

## Phase 3: US1 — 매일 트렌딩 알림 수신 (P1)

**Story Goal**: 스크립트를 실행하면 GitHub 트렌딩 상위 10개 레포가 Discord 채널에 전송된다.

**Independent Test**: `DISCORD_WEBHOOK_URL`을 설정하고 `python trend_notifier.py` 실행 → Discord 채널에 embed 메시지 수신 확인

- [ ] T003 [US1] Implement `build_discord_payload(repos: list[dict]) -> dict` in `trend_notifier.py` — 레포 목록을 Discord embed JSON으로 변환; embed title `"🔥 GitHub Trending — {오늘 날짜}"`, 레포당 1개 field (`name: "N. owner/repo ⭐ stars (▲stars_today) · language"`, `value: "description\n🔗 url"`), field value는 1024자 이하로 자르기
- [ ] T004 [US1] Implement `send_discord(payload: dict, webhook_url: str) -> None` in `trend_notifier.py` — `urllib.request.urlopen`으로 webhook URL에 JSON POST; HTTP 오류 시 `stderr`에 상태 코드 출력 후 `SystemExit(1)`
- [ ] T005 [US1] Implement `main()` in `trend_notifier.py` — 환경 변수 `DISCORD_WEBHOOK_URL` 읽기 (없으면 `stderr` 출력 후 `SystemExit(1)`), `fetch_trending_repos()` 호출, `build_discord_payload()` 호출, `send_discord()` 호출; 각 단계 성공/실패를 `print()`로 로깅; `if __name__ == "__main__": main()` 진입점 추가

---

## Phase 4: US2 — README 기반 프로젝트 요약 포함 (P2)

**Story Goal**: Discord 메시지의 각 레포 항목에 README 첫 단락 기반 2~3문장 요약이 포함된다.

**Independent Test**: `fetch_readme("microsoft", "vscode")` 호출 → 비어있지 않은 텍스트 반환 확인; `summarize_readme(text)` 호출 → 300자 이하 요약 반환 확인

- [ ] T006 [P] [US2] Implement `fetch_readme(owner: str, repo: str) -> str` in `trend_notifier.py` — `https://api.github.com/repos/{owner}/{repo}/readme`에 GET 요청 (`Authorization: token {GITHUB_TOKEN}` 헤더 포함, 환경 변수 없으면 헤더 생략), 응답 JSON의 `content` 필드를 `base64.b64decode`로 디코딩하여 UTF-8 문자열 반환; 오류(404, 네트워크 실패 등) 시 빈 문자열 반환
- [ ] T007 [P] [US2] Implement `summarize_readme(text: str) -> str` in `trend_notifier.py` — `re`로 이미지/뱃지 줄(`^\s*!\[`), HTML 태그 줄(`^\s*<`), Markdown 헤더 줄(`^\s*#`) 제거; 남은 비어있지 않은 첫 단락 추출; 최대 300자로 자르기; 텍스트가 없으면 `""` 반환
- [ ] T008 [US2] Update `fetch_trending_repos()` and `main()` in `trend_notifier.py` to call `fetch_readme()` and `summarize_readme()` for each repo and add `readme_summary` key to each repo dict; update `build_discord_payload()` to append summary to field value (summary가 비면 `"(요약 없음)"` 표시)

---

## Phase 5: US3 — GitHub Actions 스케줄 설정 (P3)

**Story Goal**: 레포에 push하면 GitHub Actions가 매일 UTC 00:00 (KST 09:00)에 자동 실행된다.

**Independent Test**: GitHub Actions 탭에서 `workflow_dispatch`로 수동 실행 → 워크플로우 성공 및 Discord 알림 수신 확인

- [ ] T009 [US3] Create `.github/workflows/trend-notifier.yml` — `on.schedule.cron: '0 0 * * *'`, `on.workflow_dispatch`, `jobs.notify.runs-on: ubuntu-latest`, `steps: actions/checkout@v4` + `python trend_notifier.py` 실행 step (env: `DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}`, `GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}`)

---

## Phase 6: Polish

**Purpose**: 문서화 및 견고성 개선

- [ ] T010 Create `README.md` at repository root — 프로젝트 설명, 사전 준비(Discord 웹훅 생성 방법), GitHub Secrets 등록 방법(`DISCORD_WEBHOOK_URL`), `workflow_dispatch`로 수동 실행하는 방법, 로컬 실행 방법(`DISCORD_WEBHOOK_URL=... python trend_notifier.py`)
- [ ] T011 Add timeout and retry-once logic to `fetch_trending_repos()` and `fetch_readme()` in `trend_notifier.py` — `urllib.request.urlopen`에 `timeout=10` 추가; GitHub trending 파싱 결과가 0개이면 `stderr`에 "파싱 실패 — GitHub 페이지 구조가 변경됐을 수 있습니다" 출력 후 `SystemExit(1)`

---

## Dependencies (실행 순서)

```
T001 → T002 → T003 → T004 → T005   (US1 완성 — MVP)
              ↓
         T006, T007  →  T008         (US2 완성, T006·T007 병렬 가능)
              ↓
            T009                     (US3 완성)
              ↓
         T010, T011                  (Polish, 병렬 가능)
```

## 병렬 실행 예시

**US2 단계**: T006과 T007은 서로 다른 함수를 별도로 구현하므로 동시에 작업 가능.
**Polish 단계**: T010(README)과 T011(에러 처리)은 다른 파일/위치를 수정하므로 동시에 작업 가능.

## Implementation Strategy

**MVP (US1만)**: T001 → T002 → T003 → T004 → T005
- 결과: `python trend_notifier.py` 실행 시 Discord에 트렌딩 레포 목록 전송

**Full (US1 + US2 + US3)**: 모든 태스크 완료
- 결과: 매일 KST 09:00 자동 실행, 각 레포 README 요약 포함
