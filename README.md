# GitHub Trend Repo Tracker

매일 GitHub 트렌딩 레포지토리 상위 10개를 수집하여 Discord 채널에 자동으로 알림을 보내는 스케줄러.

- Python 3 표준 라이브러리만 사용 (pip install 없음)
- GitHub Actions cron으로 매일 KST 09:00 자동 실행
- 각 레포의 README 첫 단락을 요약하여 메시지에 포함

## 설정 방법

### 1. Discord 웹훅 URL 생성

1. Discord 서버에서 알림을 받을 채널 설정 열기
2. **연동** → **웹후크** → **새 웹후크** 생성
3. 웹훅 URL 복사

### 2. GitHub Secrets 등록

레포지토리 **Settings** → **Secrets and variables** → **Actions** → **New repository secret**

| 이름 | 값 |
|------|----|
| `DISCORD_WEBHOOK_URL` | Discord 웹훅 URL (필수) |

> `GITHUB_TOKEN`은 GitHub Actions에서 자동으로 제공됩니다. 별도 등록 불필요.

### 3. 자동 실행 확인

Actions 탭에서 **GitHub Trending Notifier** 워크플로우가 등록되어 있으면 완료.
매일 KST 09:00에 자동 실행됩니다.

## 수동 실행

GitHub Actions 탭 → **GitHub Trending Notifier** → **Run workflow** 버튼 클릭

## 로컬 실행

```bash
DISCORD_WEBHOOK_URL="https://discord.com/api/webhooks/..." python trend_notifier.py
```

## 스케줄 변경

`.github/workflows/trend-notifier.yml` 의 cron 값을 수정하면 됩니다.

```yaml
on:
  schedule:
    - cron: '0 0 * * *'  # UTC 기준 (KST = UTC+9)
```

예시:
- 매일 KST 08:00 → `'0 23 * * *'`
- 매주 월요일 KST 09:00 → `'0 0 * * 1'`
