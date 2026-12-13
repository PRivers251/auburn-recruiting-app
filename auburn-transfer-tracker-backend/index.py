import os
import time
from dataclasses import asdict
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import requests

from getPlayers import currentPortalYear, getAllPortalPlayers, splitAuburnPlayers

CACHE_SECONDS = 5 * 60
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "auburn-recruiting-and-transfer-tracker-frontend"

app = FastAPI(title="Auburn Transfer Tracker")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

_cache: dict[int, tuple[float, dict]] = {}


@app.get("/get-auburn-transfer-players")
def getAubTransferPortalPlayers(year: int | None = None, refresh: bool = False):
    year = year or currentPortalYear()

    cached = _cache.get(year)
    if cached and not refresh and time.time() - cached[0] < CACHE_SECONDS:
        return cached[1]

    try:
        players, totalEntered = getAllPortalPlayers(year)
    except requests.RequestException as error:
        raise HTTPException(status_code=502, detail=f"Could not reach On3: {error}")

    groups = splitAuburnPlayers(players)
    result = {
        "year": year,
        "totalInPortal": totalEntered or len(players),
        "updatedAt": time.strftime("%Y-%m-%dT%H:%M:%S"),
        **{name: [asdict(p) for p in group] for name, group in groups.items()},
    }
    _cache[year] = (time.time(), result)
    return result


# Serve the frontend at "/" so one server runs the whole app.
# Mounted last so the API route above takes precedence.
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run("index:app", host="0.0.0.0", port=port)
