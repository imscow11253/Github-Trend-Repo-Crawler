#!/usr/bin/env python3
"""GitHub Trending -> Discord notifier. Stateless, stdlib only."""

import base64
import html
import json
import os
import re
import sys
from datetime import date
from html.parser import HTMLParser
from urllib.error import URLError
from urllib.request import Request, urlopen

TRENDING_URL = "https://github.com/trending"
GITHUB_API = "https://api.github.com"
REPO_LIMIT = 10
README_MAX_CHARS = 300
FIELD_MAX_CHARS = 1024
REQUEST_TIMEOUT = 10


# ---------------------------------------------------------------------------
# Phase 2: Foundational -- trending scraper
# ---------------------------------------------------------------------------

class _TrendingParser(HTMLParser):
    """Parses GitHub trending page into a list of repo dicts."""

    def __init__(self):
        super().__init__()
        self._repos = []
        self._current = None
        self._capture = None
        self._depth = 0

    def _attr(self, attrs, name):
        return dict(attrs).get(name, "") or ""

    def handle_starttag(self, tag, attrs):
        attrs_d = dict(attrs)
        cls = attrs_d.get("class", "") or ""

        if tag == "article" and "Box-row" in cls:
            self._current = {
                "owner": "", "name": "", "url": "",
                "stars": "", "stars_today": "", "language": "", "description": "",
                "readme_summary": "",
            }
            self._depth = 1
            return

        if self._current is None:
            return

        self._depth += 1

        if tag == "a" and self._capture != "skip":
            href = attrs_d.get("href", "") or ""
            parts = [p for p in href.split("/") if p]
            if len(parts) == 2 and not self._current["owner"]:
                self._current["owner"] = parts[0]
                self._current["name"] = parts[1]
                self._current["url"] = "https://github.com/" + href.lstrip("/")

        if tag == "p" and "color-fg-muted" in cls:
            self._capture = "description"
            return

        if tag == "span" and attrs_d.get("itemprop") == "programmingLanguage":
            self._capture = "language"
            return

        if tag == "a" and "stargazers" in (attrs_d.get("href") or ""):
            self._capture = "stars"
            return

        if tag == "span" and "float-sm-right" in cls:
            self._capture = "stars_today"
            return

    def handle_endtag(self, tag):
        if self._current is None:
            return

        if tag == "article":
            if self._current.get("name"):
                self._repos.append(self._current)
            self._current = None
            self._capture = None
            self._depth = 0
            return

        self._depth -= 1
        if tag in ("p", "span", "a"):
            self._capture = None

    def handle_data(self, data):
        if self._current is None or self._capture is None:
            return
        text = data.strip()
        if not text:
            return
        field = self._capture
        if field == "description":
            self._current["description"] += html.unescape(text)
        elif field == "language":
            self._current["language"] = text
        elif field == "stars":
            self._current["stars"] = text
        elif field == "stars_today":
            m = re.search(r"[\d,]+", text)
            if m:
                self._current["stars_today"] = m.group()

    @property
    def repos(self):
        return self._repos


def fetch_trending_repos() -> list:
    """Scrape GitHub trending and return up to REPO_LIMIT repo dicts."""
    req = Request(
        TRENDING_URL,
        headers={"User-Agent": "github-trend-notifier/1.0"},
    )
    try:
        with urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            html = resp.read().decode("utf-8", errors="replace")
    except URLError as exc:
        print(f"[ERROR] GitHub trending 페이지 요청 실패: {exc}", file=sys.stderr)
        raise RuntimeError("trending fetch failed") from exc

    parser = _TrendingParser()
    parser.feed(html)
    repos = parser.repos[:REPO_LIMIT]

    if not repos:
        print(
            "[ERROR] 트렌딩 레포 파싱 결과 0개 -- GitHub 페이지 구조가 변경됐을 수 있습니다.",
            file=sys.stderr,
        )
        raise RuntimeError("parsing returned 0 repos")

    return repos


# ---------------------------------------------------------------------------
# US2: README fetch + summarize
# ---------------------------------------------------------------------------

def fetch_readme(owner: str, repo: str) -> str:
    """Fetch raw README text via GitHub API v3. Returns '' on any error."""
    token = os.environ.get("GITHUB_TOKEN", "")
    url = f"{GITHUB_API}/repos/{owner}/{repo}/readme"
    headers = {
        "User-Agent": "github-trend-notifier/1.0",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"token {token}"

    req = Request(url, headers=headers)
    try:
        with urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            data = json.loads(resp.read())
        content = data.get("content", "")
        return base64.b64decode(content).decode("utf-8", errors="replace")
    except Exception:
        return ""


def _clean_markdown(text: str) -> str:
    """Remove markdown syntax, leaving plain readable text."""
    text = re.sub(r"```[\s\S]*?```", "", text)   # fenced code blocks
    text = re.sub(r"`[^`]+`", "", text)           # inline code
    text = re.sub(r"<[^>]+>", "", text)           # HTML tags
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # images
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)  # links → text only
    text = re.sub(r"\[!\[.*?\]\].*", "", text)    # badge links
    text = html.unescape(text)
    return text


def summarize_readme(text: str) -> str:
    """Extract first meaningful paragraph from README markdown (max README_MAX_CHARS chars)."""
    if not text:
        return ""

    text = _clean_markdown(text)

    summary_parts = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            if summary_parts:
                break
            continue
        if stripped.startswith("#"):
            continue
        if re.match(r"^[-*_]{3,}$", stripped):
            continue
        summary_parts.append(stripped)

    summary = " ".join(summary_parts).strip()
    if len(summary) > README_MAX_CHARS:
        summary = summary[:README_MAX_CHARS].rsplit(" ", 1)[0] + "..."
    return summary


# ---------------------------------------------------------------------------
# US1: Discord payload builder + sender
# ---------------------------------------------------------------------------

def build_discord_payload(repos: list) -> dict:
    """Build a Discord webhook embed payload for the repo list."""
    today = date.today().strftime("%Y-%m-%d")
    fields = []

    for i, repo in enumerate(repos, start=1):
        owner = repo["owner"]
        name = repo["name"]
        url = repo["url"]
        stars = repo.get("stars", "?")
        stars_today = repo.get("stars_today", "")
        language = repo.get("language", "")
        description = repo.get("description", "").strip()
        summary = repo.get("readme_summary", "").strip()

        # 헤더: "1. owner/repo"
        field_name = f"{i}. {owner}/{name}"

        # 설명은 description 우선, 없으면 README 요약 사용
        desc_text = description or summary or "(설명 없음)"
        # 너무 길면 자르기
        if len(desc_text) > 120:
            desc_text = desc_text[:120].rsplit(" ", 1)[0] + "..."

        # 스타/언어 정보
        star_info = f"⭐ {stars}"
        if stars_today:
            star_info += f"  (+{stars_today} 오늘)"
        if language:
            star_info += f"  |  {language}"

        value = f"{star_info}\n{desc_text}\n{url}"
        if len(value) > FIELD_MAX_CHARS:
            value = value[: FIELD_MAX_CHARS - 1] + "..."

        fields.append({"name": field_name, "value": value, "inline": False})

    return {
        "embeds": [
            {
                "title": f"🔥 GitHub Trending  |  {today}",
                "color": 0xF26522,
                "fields": fields,
                "footer": {"text": "github.com/trending"},
            }
        ]
    }


def send_discord(payload: dict, webhook_url: str) -> None:
    """POST payload JSON to the Discord webhook URL."""
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        webhook_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "github-trend-notifier/1.0",
        },
        method="POST",
    )
    try:
        with urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            status = resp.status
    except URLError as exc:
        print(f"[ERROR] Discord 전송 실패: {exc}", file=sys.stderr)
        sys.exit(1)

    if status not in (200, 204):
        print(f"[ERROR] Discord webhook HTTP {status}", file=sys.stderr)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "")
    if not webhook_url:
        print("[ERROR] DISCORD_WEBHOOK_URL 환경 변수가 설정되지 않았습니다.", file=sys.stderr)
        sys.exit(1)

    print("[INFO] GitHub 트렌딩 레포 수집 중...")
    try:
        repos = fetch_trending_repos()
    except RuntimeError:
        sys.exit(1)
    print(f"[INFO] {len(repos)}개 레포 수집 완료")

    print("[INFO] README 요약 수집 중...")
    for repo in repos:
        readme_text = fetch_readme(repo["owner"], repo["name"])
        summary = summarize_readme(readme_text)
        repo["readme_summary"] = summary if summary else "(요약 없음)"
        status = "OK" if summary else "없음"
        print(f"  {repo['owner']}/{repo['name']} README: {status}")

    print("[INFO] Discord 메시지 전송 중...")
    payload = build_discord_payload(repos)
    send_discord(payload, webhook_url)
    print("[INFO] 전송 완료!")


if __name__ == "__main__":
    main()
