import os
import time
from dataclasses import asdict
from pathlib import Path
from typing import Callable

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import requests

from getVisits import getVisits
from getPlayers import (
    HS_COMMITS,
    TRANSFERS,
    currentPortalYear,
    currentRecruitingClass,
    fetchAllPlayers,
    splitPortalPlayers,
    splitRecruits,
)

CACHE_SECONDS = 5 * 60
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "auburn-recruiting-and-transfer-tracker-frontend"

app = FastAPI(title="Auburn Transfer & Recruiting Tracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

_cache: dict[tuple[str, int], tuple[float, dict]] = {}


def cachedGroups(endpoint: str, year: int, refresh: bool, split: Callable) -> dict:
    cached = _cache.get((endpoint, year))
    if cached and not refresh and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]

    try:
        players, total = fetchAllPlayers(endpoint, year)
    except requests.RequestException as error:
        raise HTTPException(status_code=502, detail=f"Could not reach On3: {error}")

    result = {
        "year": year,
        "total": total or len(players),
        "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        **{name: [asdict(p) for p in group] for name, group in split(players).items()},
    }
    _cache[(endpoint, year)] = (time.time(), result)
    return result


@app.get("/get-auburn-transfer-players")
def getAubTransferPortalPlayers(year: int | None = None, refresh: bool = False):
    """Portal players committed to, predicted to, or leaving Auburn."""
    return cachedGroups(TRANSFERS, year or currentPortalYear(), refresh, splitPortalPlayers)


@app.get("/get-auburn-recruits")
def getAubRecruits(year: int | None = None, refresh: bool = False):
    """High school recruits: Auburn's class, flip candidates committed elsewhere, and visits."""
    year = year or currentRecruitingClass()
    result = cachedGroups(HS_COMMITS, year, refresh, lambda players: splitRecruits(players, year))

    # Visits come from On3's website rather than its API, so a failure there
    # shouldn't take down the rest of the recruiting data.
    try:
        # Deliberately ignores `refresh`: the website is fetched at most hourly.
        visits = [asdict(v) for v in getVisits(year)]
        visitsError = None
    except (requests.RequestException, ValueError) as error:
        visits, visitsError = [], f"Could not load visits from On3: {error}"
    return {**result, "visits": visits, "visitsError": visitsError}


# Serve the frontend at "/" so one server runs the whole app.
# Mounted last so the API routes above take precedence.
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run("index:app", host="0.0.0.0", port=port)
