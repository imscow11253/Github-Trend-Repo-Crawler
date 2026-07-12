# Data Model: GitHub Trending Discord Scheduler

> 이 프로젝트는 완전히 stateless. 영구 저장소 없음. 모든 데이터는 실행 중 메모리에만 존재.

## 런타임 데이터 구조

### RepoInfo (dict)

단일 실행 중 레포 정보를 담는 임시 데이터 구조.

| 필드 | 타입 | 설명 | 예시 |
|------|------|------|------|
| `owner` | str | 레포 소유자 | `"microsoft"` |
| `name` | str | 레포 이름 | `"vscode"` |
| `url` | str | GitHub URL | `"https://github.com/microsoft/vscode"` |
| `stars` | str | 총 스타 수 (원본 텍스트) | `"12,345"` |
| `stars_today` | str | 오늘 획득 스타 | `"234"` |
| `language` | str | 주요 언어 (없으면 빈 문자열) | `"TypeScript"` |
| `description` | str | 레포 간략 설명 | `"Visual Studio Code"` |
| `readme_summary` | str | README 첫 단락 요약 (최대 300자) | `"VS Code is a lightweight..."` |

### Config (환경 변수)

| 변수 | 타입 | 필수 | 기본값 |
|------|------|------|--------|
| `DISCORD_WEBHOOK_URL` | str | 필수 | — |
| `GITHUB_TOKEN` | str | 선택 | `""` (rate limit 낮아짐) |

## 데이터 흐름

```
GitHub Trending Page (HTML)
        ↓  fetch + parse
  list[RepoInfo] (10개)
        ↓  for each repo
  GitHub API: /repos/{owner}/{repo}/readme
        ↓  base64 decode + summarize
  RepoInfo.readme_summary 추가
        ↓  build_discord_payload()
  Discord Embed JSON (dict)
        ↓  POST via urllib
  Discord 채널 메시지
```

영구 저장 단계 없음.
