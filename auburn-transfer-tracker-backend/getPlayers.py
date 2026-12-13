from concurrent.futures import ThreadPoolExecutor
from datetime import date

import requests

from Player import TEAM, Player

ON3_API = "https://api.on3.com/public/rdb/v1"
TRANSFERS = "transfers/latest"
HS_COMMITS = "commits/latest"
FOOTBALL = 1

session = requests.Session()


def currentPortalYear(today: date | None = None) -> int:
    """The portal cycle is named for the season players transfer into.
    The window opens in December, so from August on we're in next year's cycle."""
    today = today or date.today()
    return today.year + 1 if today.month >= 8 else today.year


def currentRecruitingClass(today: date | None = None) -> int:
    """A class is effectively done once the early signing period passes in early
    December; after that the focus moves to the next class
    (e.g. the 2028 class is current from Dec 2026 through Nov 2027)."""
    today = today or date.today()
    return today.year + 2 if today.month == 12 else today.year + 1


def fetchPage(endpoint: str, year: int, page: int) -> dict:
    response = session.get(
        f"{ON3_API}/{endpoint}/",
        params={"sportKey": FOOTBALL, "year": year, "page": page},
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def fetchAllPlayers(endpoint: str, year: int) -> tuple[list[Player], int]:
    """Fetch every page of an On3 list endpoint. Returns (players, total count)."""
    first = fetchPage(endpoint, year, 1)
    pagination = first.get("pagination") or {}
    pageCount = pagination.get("pageCount") or 1
    total = (first.get("relatedModel") or {}).get("playersEnteredCount")

    pages = [first]
    if pageCount > 1:
        with ThreadPoolExecutor(max_workers=8) as pool:
            pages += pool.map(lambda p: fetchPage(endpoint, year, p), range(2, pageCount + 1))

    # On3 sometimes lists a player twice (e.g. an "entered" and a "committed" row).
    # Keep one per player, preferring the row that shows a commitment.
    players: dict[int, Player] = {}
    for page in pages:
        for raw in page.get("list", []):
            # The commits feed ignores sportKey and mixes in other sports.
            if (raw.get("sport") or {}).get("key", FOOTBALL) != FOOTBALL:
                continue
            player = Player.from_on3(raw)
            existing = players.get(player.key)
            if existing is None or (player.committedTo and not existing.committedTo):
                players[player.key] = player

    return list(players.values()), total or len(players)


def byRating(players: list[Player]) -> list[Player]:
    # Best-rated first; unrated (-1) sink to the bottom.
    return sorted(players, key=lambda p: p.rating, reverse=True)


def byAuburnPercent(players: list[Player]) -> list[Player]:
    return sorted(players, key=lambda p: (p.auburnPercent, p.rating), reverse=True)


def splitPortalPlayers(players: list[Player]) -> dict[str, list[Player]]:
    committed = [p for p in players if p.committedTo == TEAM]
    departures = [p for p in players if p.currentTeam == TEAM and p.committedTo != TEAM]
    targets = [
        p for p in players
        if p.auburnPercent > 0 and p.commitStatus != "Committed" and p.currentTeam != TEAM
    ]
    return {
        "committed": byRating(committed),
        "targets": byAuburnPercent(targets),
        "departures": byRating(departures),
    }


def splitRecruits(players: list[Player], year: int) -> dict[str, list[Player]]:
    # The commits feed also contains a few stragglers from older classes.
    players = [p for p in players if p.classYear == str(year)]
    commits = [p for p in players if p.committedTo == TEAM]
    # Committed elsewhere but not yet signed, with On3 predicting Auburn.
    flips = [
        p for p in players
        if p.committedTo and p.committedTo != TEAM and p.commitStatus == "Committed" and p.auburnPercent > 0
    ]
    return {"commits": byRating(commits), "flips": byAuburnPercent(flips)}
