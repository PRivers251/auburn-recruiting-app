from concurrent.futures import ThreadPoolExecutor
from datetime import date

import requests

from Player import Player

ON3_URL = "https://api.on3.com/public/rdb/v1/transfers/latest/"
FOOTBALL = 1
TEAM = "Auburn Tigers"

session = requests.Session()


def currentPortalYear(today: date | None = None) -> int:
    """The portal cycle is named for the season players transfer into.
    The window opens in December, so from August on we're in next year's cycle."""
    today = today or date.today()
    return today.year + 1 if today.month >= 8 else today.year


def fetchPage(year: int, page: int) -> dict:
    response = session.get(
        ON3_URL,
        params={"sportKey": FOOTBALL, "year": year, "page": page},
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def getAllPortalPlayers(year: int) -> tuple[list[Player], int]:
    first = fetchPage(year, 1)
    pageCount = (first.get("pagination") or {}).get("pageCount") or 1
    totalEntered = (first.get("relatedModel") or {}).get("playersEnteredCount") or 0

    pages = [first]
    if pageCount > 1:
        with ThreadPoolExecutor(max_workers=8) as pool:
            pages += pool.map(lambda p: fetchPage(year, p), range(2, pageCount + 1))

    # On3 sometimes lists a player twice (e.g. an "entered" and a "committed" row).
    # Keep one per player, preferring the row that shows a commitment.
    players: dict[int, Player] = {}
    for page in pages:
        for raw in page.get("list", []):
            player = Player.from_on3(raw)
            existing = players.get(player.key)
            if existing is None or (player.committedTo and not existing.committedTo):
                players[player.key] = player

    return list(players.values()), totalEntered


def splitAuburnPlayers(players: list[Player]) -> dict[str, list[Player]]:
    committed, targets, departures = [], [], []

    for player in players:
        if player.committedTo == TEAM:
            committed.append(player)
        elif player.currentTeam == TEAM:
            departures.append(player)
        elif player.commitStatus != "Committed" and any(p.team == TEAM for p in player.predictions):
            targets.append(player)

    # Best-rated players first; unrated (-1) sink to the bottom.
    committed.sort(key=lambda p: p.rating, reverse=True)
    departures.sort(key=lambda p: p.rating, reverse=True)
    # Likeliest Auburn landings first.
    targets.sort(key=lambda p: max(x.percent for x in p.predictions if x.team == TEAM), reverse=True)

    return {"committed": committed, "targets": targets, "departures": departures}
