"""Auburn recruiting visits, read from On3's public team visits page.

On3's API has no visits endpoint, but the visits page embeds its data as JSON
(Next.js __NEXT_DATA__). We fetch one page per class, identify ourselves, and
cache for an hour to keep the load negligible.
"""
import json
import re
import time
from datetime import datetime

import requests

from Player import Visit

VISITS_URL = "https://www.on3.com/college/auburn-tigers-1894/football/{year}/visits/"
USER_AGENT = "auburn-recruiting-tracker/1.0 (personal project)"
CACHE_SECONDS = 60 * 60

NEXT_DATA = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)

_cache: dict[int, tuple[float, list[Visit]]] = {}


def parseVisits(html: str) -> list[Visit]:
    match = NEXT_DATA.search(html)
    if not match:
        raise ValueError("On3 visits page layout changed (no __NEXT_DATA__ found)")

    pageProps = json.loads(match.group(1)).get("props", {}).get("pageProps", {})
    groups = (pageProps.get("visitsList") or {}).get("list") or []

    visits = []
    for group in groups:
        meta = group.get("relatedModel") or {}
        try:
            date = datetime.strptime(meta.get("date", ""), "%A, %B %d, %Y").date().isoformat()
        except ValueError:
            continue
        upcoming = meta.get("status") != "Past"
        visits += [Visit.from_on3(v, date, upcoming) for v in group.get("list") or []]
    return visits


def getVisits(year: int) -> list[Visit]:
    cached = _cache.get(year)
    if cached and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]

    response = requests.get(
        VISITS_URL.format(year=year),
        headers={"User-Agent": USER_AGENT},
        timeout=20,
    )
    response.raise_for_status()
    visits = parseVisits(response.text)

    # Upcoming visits soonest-first, then past visits most-recent-first.
    upcoming = sorted((v for v in visits if v.upcoming), key=lambda v: v.date)
    past = sorted((v for v in visits if not v.upcoming), key=lambda v: v.date, reverse=True)
    visits = upcoming + past

    _cache[year] = (time.time(), visits)
    return visits
