# Implementation Plan: GitHub Trending Discord Scheduler

**Branch**: `001-trend-discord-scheduler` | **Date**: 2026-07-12 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/001-trend-discord-scheduler/spec.md`

## Summary

GitHub Trending 페이지를 스크래핑하여 상위 10개 레포지토리 정보와 README 요약을 Discord 웹훅으로 매일 자동 전송하는 단일 Python 스크립트. GitHub Actions의 cron schedule로 자동 실행. 외부 라이브러리 없음, 상태 저장 없음.

## Technical Context

**Language/Version**: Python 3.12 (ubuntu-latest에 기본 설치)
**Primary Dependencies**: stdlib only (`urllib.request`, `html.parser`, `json`, `re`, `base64`, `datetime`)
**Storage**: N/A (완전 stateless — 실행할 때마다 새로 수집)
**Testing**: 수동 `workflow_dispatch` 트리거 + 로컬 `python trend_notifier.py`
**Target Platform**: GitHub Actions ubuntu-latest runner
**Project Type**: 자동화 스크립트 (단일 파일)
**Performance Goals**: 전체 실행 60초 이내 (10개 레포 순차 처리)
**Constraints**: pip install 없음, 단일 스크립트, stateless
**Scale/Scope**: 1일 1회, 레포 10개/회

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

- [x] **I. Simplicity First** — 단일 스크립트, stdlib only, 프레임워크 없음. 이보다 단순할 수 없음.
- [x] **II. Working Software** — 스크립트 + 워크플로우만 있으면 즉시 실행 가능 상태.
- [x] **III. Easy to Use** — GitHub Secrets에 Discord 웹훅 URL 1개만 설정하면 동작.

## Project Structure

### Documentation (this feature)

```text
specs/001-trend-discord-scheduler/
├── spec.md
├── plan.md          ← 이 파일
├── research.md
└── data-model.md
```

### Source Code (repository root)

```text
trend_notifier.py               ← 단일 실행 스크립트 (전체 로직 포함)
.github/
└── workflows/
    └── trend-notifier.yml      ← GitHub Actions 스케줄 워크플로우
README.md                       ← 설정 방법 (Secrets 등록 안내)
```

**Structure Decision**: 단일 스크립트 구조. 사용자가 명시적으로 "하나의 스크립트가 하나로 동작"을 요구. `src/` 패키지 구조 불필요.

---

## Phase 0: Research

→ 완료. 상세 내용: [research.md](research.md)

핵심 결정 사항:
- **언어**: Python 3 stdlib only
- **스크래핑**: `html.parser` + `article.Box-row` 파싱
- **README**: GitHub API v3 `/repos/{owner}/{repo}/readme`
- **요약**: Markdown 첫 의미 있는 단락 추출 (API 키 불필요)
- **Discord**: 단일 Embed + 10개 fields
- **스케줄**: `cron: '0 0 * * *'` (KST 09:00)

---

## Phase 1: Design

### 스크립트 구조 (`trend_notifier.py`)

단일 파일 내 함수 단위 구성:

```
fetch_trending_repos()      → list[dict]
  GitHub trending 페이지 스크래핑
  반환: [{name, owner, url, stars, stars_today, language, description}, ...]

fetch_readme(owner, repo)   → str
  GitHub API로 README 조회 (base64 디코딩)
  실패 시 빈 문자열 반환

summarize_readme(text)      → str
  뱃지/이미지/헤더 제거 후 첫 의미 있는 단락 추출
  최대 300자

build_discord_payload(repos) → dict
  Discord embed JSON 구성

send_discord(payload, webhook_url) → None
  urllib로 POST 전송

main()
  환경 변수에서 DISCORD_WEBHOOK_URL 읽기
  위 함수를 순서대로 호출
  에러 로깅 (print to stderr)
```

### GitHub Actions 워크플로우 (`.github/workflows/trend-notifier.yml`)

```yaml
name: GitHub Trending Notifier

on:
  schedule:
    - cron: '0 0 * * *'   # 매일 UTC 00:00 = KST 09:00
  workflow_dispatch:         # 수동 실행 허용

jobs:
  notify:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run notifier
        env:
          DISCORD_WEBHOOK_URL: ${{ secrets.DISCORD_WEBHOOK_URL }}
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python trend_notifier.py
```

### 환경 변수 (GitHub Secrets)

| 변수명 | 필수 | 설명 |
|--------|------|------|
| `DISCORD_WEBHOOK_URL` | 필수 | Discord 채널 웹훅 URL |
| `GITHUB_TOKEN` | 자동 제공 | GitHub API 인증 (Actions에서 자동 주입) |

### Discord 메시지 포맷

```
🔥 GitHub Trending - 2026-07-12

1. owner/repo ⭐ 12,345 (▲234 today) · Python
   레포 설명 (원본)
   요약 텍스트 (README 첫 단락, 최대 300자)
   🔗 https://github.com/owner/repo

2. ...
```

### 오류 처리 전략

- README 조회 실패 → "요약 없음"으로 표시, 나머지 레포 정상 처리
- GitHub trending 스크래핑 실패 → stderr 출력 후 exit(1) (Actions에서 실패로 기록)
- Discord 전송 실패 → stderr 출력 후 exit(1)
- 개별 레포 처리 오류 → 해당 레포 건너뜀, 계속 진행

---

## Data Model

→ [data-model.md](data-model.md) 참조

---

## Complexity Tracking

> 모든 Constitution Check 통과 — 복잡성 정당화 항목 없음.
