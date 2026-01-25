from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
import uvicorn

import requests
from getPlayers import getPlayers


if __name__=="__index__":
    port = int(os.environ.get("PORT", 5000))
    uvicorn.run("index:app", host="0.0.0.0", port=port)


app = FastAPI()

origins = [
    "*"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/get-auburn-transfer-players")
def getAubTransferPortalPlayers():
    # url = 'https://www.on3.com/_next/data/LdDH1O46Q3YY08-ezt79y/transfer-portal/wire/football.json?transferType=wire&sport=football'
    url = 'https://api.on3.com/public/rdb/v1/transfers/latest/?sportKey=1&year=2026'
    response = requests.get(url)
    data = response.json()
    playerDataList = data.get('list', [])
    numPlayersInPortal = data.get('relatedModel', {}).get('playersEnteredCount')
    pageCount = data.get('pagination', {}).get('pageCount')

    print(numPlayersInPortal)
    print(pageCount)

    portalPlayers = []
    currentPage = 1

    while currentPage <= pageCount:
        getPlayers(currentPage=currentPage, list=portalPlayers)
        currentPage += 1

    return portalPlayers

