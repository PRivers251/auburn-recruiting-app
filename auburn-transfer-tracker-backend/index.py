from fastapi import FastAPI


import requests
from getPlayers import getPlayers

app = FastAPI()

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

