# Research: GitHub Trending Discord Scheduler

## 1. 언어 선택

**Decision**: Python 3 (stdlib only, pip install 없음)

**Rationale**: GitHub Actions ubuntu-latest에 Python 3가 기본 설치되어 있음. stdlib의 `urllib`, `html.parser`, `json`, `re`, `base64`만으로 필요한 모든 HTTP 호출과 HTML 파싱이 가능. Bash에 비해 가독성이 높고, Node.js보다 메모리가 가벼움.

**Alternatives considered**:
- Bash + curl: HTML 파싱이 매우 복잡하고 불안정
- Node.js: 사용 가능하지만 더 무겁고 이 작업에 과함

---

## 2. GitHub Trending 스크래핑

**Decision**: `urllib.request` + `html.parser` 서브클래스로 `article.Box-row` 단위 파싱

**Rationale**: 각 레포는 `<article class="Box-row">` 태그로 감싸져 있음. `html.parser`는 pip 없이 사용 가능한 유일한 안전한 선택.

```
article.Box-row
  h2 > a[href="/owner/repo"]        ← 레포 경로
  p.col-9                           ← 간략 설명
  span[itemprop="programmingLanguage"] ← 언어
  a[href*="/stargazers"]            ← 총 스타 수
```

**Alternatives considered**:
- regex only: 속성 순서/공백 변경에 쉽게 깨짐
- BeautifulSoup: pip 필요 → 제외

---

## 3. README 가져오기

**Decision**: GitHub API v3 `GET https://api.github.com/repos/{owner}/{repo}/readme`

**Rationale**:
- 기본 브랜치명(main/master 등)과 무관하게 자동 탐색
- 응답에 base64 인코딩된 `content` 포함
- `GITHUB_TOKEN` (Actions에서 자동 제공) 헤더 포함 시 5000 req/h

**Alternatives considered**:
- raw URL (githubusercontent.com): 브랜치명을 별도로 알아야 하므로 추가 API 호출 필요

---

## 4. README 요약

**Decision**: Markdown 첫 의미 있는 단락 추출 (LLM 없음)

**Rationale**: 뱃지, 이미지, 헤더를 제거한 후 첫 2~3문장을 가져오는 방식. API 키 불필요, 완전히 stateless, stdlib only. 대부분의 레포는 도입부에 프로젝트 목적을 설명함.

**Extraction logic**:
1. Markdown 파싱: `![`로 시작하는 줄(이미지/뱃지) 제거
2. `#` 헤더 줄 제거
3. `<`로 시작하는 HTML 태그 줄 제거
4. 남은 줄 중 첫 비어있지 않은 단락 선택 (최대 300자)

**Alternatives considered**:
- LLM API (Anthropic/OpenAI): 품질은 높지만 API 키 설정 필요 → 추후 개선 가능

---

## 5. Discord 전송

**Decision**: 단일 Embed + 10개 fields 방식

**Rationale**: Discord webhook은 최대 10개 embed를 허용하며, embed당 25개 field 가능. 10개 레포를 한 embed의 fields로 넣으면 한 메시지로 깔끔하게 전달됨.

```json
{
  "embeds": [{
    "title": "🔥 GitHub Trending - 2026-07-12",
    "color": 15548997,
    "fields": [
      {
        "name": "1. owner/repo ⭐ 1,234 (▲123 today) · Python",
        "value": "레포 설명\n요약 텍스트\n[GitHub 링크](url)",
        "inline": false
      }
    ]
  }]
}
```

field value 최대 1024자 → 요약은 300자 이하로 제한.

---

## 6. GitHub Actions 스케줄

**Decision**: `cron: '0 0 * * *'` (UTC 00:00 = KST 09:00)

**Rationale**: KST는 UTC+9. 서머타임 없으므로 연중 고정. `workflow_dispatch`도 함께 추가하여 수동 실행 가능.

---

## 7. 프로젝트 구조

**Decision**: 단일 스크립트 + 워크플로우 파일

```
trend_notifier.py           ← 단일 실행 스크립트 (전체 로직)
.github/workflows/
└── trend-notifier.yml      ← 스케줄 자동화
README.md                   ← 설정 방법 안내
```

**Rationale**: 사용자가 명시적으로 "하나의 스크립트가 하나로 동작"을 요구. src/ 계층 불필요.
