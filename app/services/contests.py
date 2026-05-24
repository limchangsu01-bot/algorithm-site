"""Fetch upcoming competitive programming contests from multiple sources.

Sources:
  - Codeforces API (official, no auth)
  - AtCoder (unofficial scrape)
  - LeetCode (unofficial)

Results are cached for 1 hour to avoid hammering external APIs.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone

import httpx

CACHE_TTL_SECONDS = 3600
_cache: dict[str, tuple[float, list]] = {}


@dataclass
class Contest:
    platform: str
    name: str
    url: str
    start_time: datetime
    duration_minutes: int
    status: str  # "upcoming" | "running"

    @property
    def start_str(self) -> str:
        return self.start_time.strftime("%Y-%m-%d %H:%M KST")

    @property
    def duration_str(self) -> str:
        h, m = divmod(self.duration_minutes, 60)
        return f"{h}시간 {m}분" if m else f"{h}시간"

    @property
    def d_day(self) -> str:
        now = datetime.now(timezone.utc)
        diff = self.start_time - now
        if diff.total_seconds() < 0:
            return "진행 중"
        days = diff.days
        hours = diff.seconds // 3600
        if days > 0:
            return f"D-{days}"
        return f"{hours}시간 후"


async def _fetch_codeforces() -> list[Contest]:
    results = []
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get("https://codeforces.com/api/contest.list")
            data = resp.json()
        if data.get("status") != "OK":
            return []
        for c in data["result"]:
            phase = c.get("phase", "")
            if phase not in ("BEFORE", "CODING"):
                continue
            start = datetime.fromtimestamp(c["startTimeSeconds"], tz=timezone.utc)
            dur = c.get("durationSeconds", 0) // 60
            status = "running" if phase == "CODING" else "upcoming"
            results.append(Contest(
                platform="Codeforces",
                name=c["name"],
                url=f"https://codeforces.com/contest/{c['id']}",
                start_time=start,
                duration_minutes=dur,
                status=status,
            ))
    except Exception:
        pass
    return results


async def _fetch_atcoder() -> list[Contest]:
    results = []
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get("https://atcoder.jp/contests/?lang=en")
            html = resp.text

        import re
        now = datetime.now(timezone.utc)

        rows = re.findall(
            r'<a href="(/contests/[^"]+)"[^>]*>([^<]+)</a>.*?'
            r'<time[^>]*>([^<]+)</time>.*?'
            r'(\d{2}:\d{2})',
            html, re.DOTALL,
        )
        for path, name, time_str, dur_str in rows[:20]:
            try:
                start = datetime.fromisoformat(time_str.strip().replace("+", "+"))
                if start.tzinfo is None:
                    start = start.replace(tzinfo=timezone.utc)
                if start < now:
                    continue
                h, m = map(int, dur_str.split(":"))
                results.append(Contest(
                    platform="AtCoder",
                    name=name.strip(),
                    url=f"https://atcoder.jp{path}",
                    start_time=start,
                    duration_minutes=h * 60 + m,
                    status="upcoming",
                ))
            except Exception:
                continue
    except Exception:
        pass
    return results


async def _fetch_leetcode() -> list[Contest]:
    results = []
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.post(
                "https://leetcode.com/graphql",
                json={
                    "query": "{ allContests { title titleSlug startTime duration } }",
                },
                headers={"Content-Type": "application/json"},
            )
            data = resp.json()
        now_ts = time.time()
        for c in data.get("data", {}).get("allContests", [])[:20]:
            start_ts = c.get("startTime", 0)
            if start_ts < now_ts:
                continue
            start = datetime.fromtimestamp(start_ts, tz=timezone.utc)
            results.append(Contest(
                platform="LeetCode",
                name=c["title"],
                url=f"https://leetcode.com/contest/{c['titleSlug']}",
                start_time=start,
                duration_minutes=c.get("duration", 0) // 60,
                status="upcoming",
            ))
    except Exception:
        pass
    return results


async def _fetch_clist() -> list[Contest]:
    """Fetch from clist.by — the most comprehensive CP contest aggregator.

    Covers 80+ platforms including Korean ones (BOJ, solved.ac, programmers).
    Requires free API key: sign up at https://clist.by and go to API settings.
    Set CLIST_API_KEY in .env to enable.
    """
    import os
    api_key = os.environ.get("CLIST_API_KEY")
    if not api_key:
        return []

    results = []
    now = datetime.now(timezone.utc)
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                "https://clist.by/api/v4/contest/",
                params={
                    "upcoming": "true",
                    "order_by": "start",
                    "limit": 50,
                },
                headers={"Authorization": f"ApiKey {api_key}"},
            )
            data = resp.json()

        # clist.by already-fetched platforms — skip to avoid duplicates
        skip_hosts = {"codeforces.com", "atcoder.jp", "leetcode.com"}

        for c in data.get("objects", []):
            host = c.get("host", "")
            if any(s in host for s in skip_hosts):
                continue
            try:
                start = datetime.fromisoformat(c["start"].replace("Z", "+00:00"))
                if start < now:
                    continue
                dur = c.get("duration", 0) // 60
                platform = host.replace("www.", "").split(".")[0].capitalize()
                results.append(Contest(
                    platform=platform,
                    name=c["event"],
                    url=c.get("href", ""),
                    start_time=start,
                    duration_minutes=dur,
                    status="upcoming",
                ))
            except Exception:
                continue
    except Exception:
        pass
    return results


async def get_upcoming_contests() -> list[Contest]:
    """Return all upcoming contests, sorted by start time. Cached 1h."""
    cache_key = "all_contests"
    if cache_key in _cache:
        ts, data = _cache[cache_key]
        if time.time() - ts < CACHE_TTL_SECONDS:
            return data

    import asyncio
    cf, at, lc, cl = await asyncio.gather(
        _fetch_codeforces(),
        _fetch_atcoder(),
        _fetch_leetcode(),
        _fetch_clist(),
        return_exceptions=True,
    )

    all_contests: list[Contest] = []
    for result in [cf, at, lc, cl]:
        if isinstance(result, list):
            all_contests.extend(result)

    all_contests.sort(key=lambda c: c.start_time)
    _cache[cache_key] = (time.time(), all_contests)
    return all_contests
