
const listArea = document.getElementById('list-area')
const transferButton = document.getElementById('get-transfers')


const getPlayers = async () => {
    let url = 'https://auburn-recruiting-app-production.up.railway.app/get-auburn-transfer-players'
    try {
        transferButton.innerHTML = 'Loading...'
        const response = await fetch(url)
        const data = response.json()
        transferButton.innerHTML = 'Get Transfer List'
        return data
    } catch (error) {
        console.error(error.message)
    }
}

const displayPlayers = (data) => {

    listArea.innerHTML = '';
    data.forEach(
            (player) => {
                if (player.predictions.length == 2) {
                    listArea.innerHTML += 
                    `<h2>${player.name}</h2>
                    <p>Position: ${player.position}</p>
                    <p>Transferring From: ${player.currentTeam}</p>
                    <p>Transferring To: ${player.predictions[0].organization.name} | Confidence: ${player.predictions[0].percent.toFixed(2)}</p>
                    <p>-----------------OR---------------------</p>
                    <p>Transferring To: ${player.predictions[1].organization.name} | Confidence: ${player.predictions[1].percent.toFixed(2)}</p>
                    <p>Position Rank: ${player.positionRanking}</p>
                    <p>Height: ${player.height}</p>
                    <p>Weight: ${player.weight}</p>
                    `
                } else {
                    listArea.innerHTML += 
                    `<h2>${player.name}</h2>
                    <p>Position: ${player.position}</p>
                    <p>Transferring From: ${player.currentTeam}</p>
                    <p>Transferring To: ${player.predictions[0].organization.name} | Confidence: ${player.predictions[0].percent.toFixed(2)}</p>
                    <p>Position Rank: ${player.positionRanking}</p>
                    <p>Height: ${player.height}</p>
                    <p>Weight: ${player.weight}</p>
                    `
                }
                }
    )
}

const getAndDisplayPlayers = async () => {
    playerData = await getPlayers()
    displayPlayers(playerData)
}

transferButton.addEventListener('click', getAndDisplayPlayers)