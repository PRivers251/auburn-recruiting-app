

import requests
from listOfCommittedTransfers import committedTransfersList
from Player import Player

def getPlayers(currentPage, list):
    url = f'https://api.on3.com/public/rdb/v1/transfers/latest/?sportKey=1&year=2026&page={currentPage}'
    response = requests.get(url)
    data = response.json()

    playerDataList = data.get('list', [])

    for player in playerDataList:
        newPlayer = Player()
        newPlayer.name = player.get('name', '')
        newPlayer.position = player.get('positionAbbreviation', '')
        newPlayer.currentTeam = player.get('lastTeam', {}).get('name', '')
        newPlayer.classYear = player.get('classYear', '')
        newPlayer.height = player.get('height', '')
        newPlayer.weight = player.get('weight', 0)
        newPlayer.predictions = player.get('predictions', [])
        newPlayer.commitStatus = player.get('commitStatus').get('type')

        if player.get('transferRating') is not None:
            newPlayer.starRating = player.get('transferRating').get('consensusStars', 0)
            newPlayer.positionRanking = player.get('transferRating').get('positionRank', 0)
        else:
            newPlayer.starRating = -1
            newPlayer.positionRanking = -1

        if player.get('predictions'):
            predictionsList = player.get('predictions')

            if any(p.get('organization').get('fullName') == 'Auburn Tigers' for p in predictionsList) & (newPlayer.name not in committedTransfersList):
                prediction1 = predictionsList[0].get('organization').get('fullName')
                prediciton2 = ''
                prediction1_percentage = predictionsList[0].get('percent')
                prediciton2_percentage = 0.0
                if (newPlayer.commitStatus == 'Committed'):
                    print('****Committed****')
                if len(predictionsList) == 2:
                    prediction2 = predictionsList[1].get('organization').get('fullName')
                    prediction2_percentage = predictionsList[1].get('percent')
                    print(f"""
                    Commit Status: {newPlayer.commitStatus}
                    Player Name: {newPlayer.name}
                    From: {newPlayer.currentTeam}
                    Position: {newPlayer.position}
                    Position Ranking: {newPlayer.positionRanking}
                    To: {prediction1} estimate {round(prediction1_percentage, 2)}%
                    -------------------OR-----------------------------
                    To: {prediction2} estimate {round(prediction2_percentage, 2)}%
                    """)
                    list.append(newPlayer)
                else:
                    print(f"""
                    Player Name: {newPlayer.name}
                    From: {newPlayer.currentTeam}
                    Position: {newPlayer.position}
                    Position Ranking: {newPlayer.positionRanking}
                    To: {prediction1} estimate {round(prediction1_percentage, 2)}%
                    """)
                    list.append(newPlayer)