// When served by the FastAPI backend this is same-origin. If you open index.html
// straight from disk, fall back to the local dev server.
const API_BASE = location.protocol === 'file:' ? 'http://localhost:5000' : ''
const TEAM = 'Auburn Tigers'

const listArea = document.getElementById('list-area')
const transferButton = document.getElementById('get-transfers')
const statusText = document.getElementById('status')
const summary = document.getElementById('summary')
const tabs = document.getElementById('tabs')

const EMPTY_MESSAGES = {
    committed: 'No portal commitments to Auburn yet this cycle.',
    targets: 'No uncommitted players currently have Auburn predictions.',
    departures: 'No Auburn players have entered the portal yet.',
}

const STATUS_LABELS = {
    Expected: 'Expected to enter the portal',
    Entered: 'In the portal',
    Withdrawn: 'Withdrew from the portal',
}

let playerData = null
let activeGroup = 'committed'

const escapeHtml = (value) =>
    String(value ?? '').replace(/[&<>"']/g, (c) => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    })[c])

const getPlayers = async (refresh = false) => {
    const url = `${API_BASE}/get-auburn-transfer-players${refresh ? '?refresh=true' : ''}`
    const response = await fetch(url)
    if (!response.ok) {
        const body = await response.json().catch(() => ({}))
        throw new Error(body.detail || `Request failed (${response.status})`)
    }
    return response.json()
}

const stars = (count) => (count > 0 ? '★'.repeat(count) + '☆'.repeat(5 - count) : 'Unrated')

const predictionRows = (player) =>
    player.predictions
        .map((p) => `
            <li class="${p.team === TEAM ? 'auburn' : ''}">
                <span>${escapeHtml(p.team)}</span>
                <span class="bar"><span style="width:${Math.min(p.percent, 100)}%"></span></span>
                <span class="pct">${p.percent.toFixed(1)}%</span>
            </li>`)
        .join('')

const playerCard = (player) => {
    const details = [
        player.position,
        player.height,
        player.weight ? `${player.weight} lbs` : '',
        player.classYear ? `Class of ${player.classYear}` : '',
    ].filter(Boolean).map(escapeHtml).join(' · ')

    const destination = player.committedTo
        ? `<p class="dest">Committed to <strong>${escapeHtml(player.committedTo)}</strong></p>`
        : player.predictions.length
            ? `<ul class="predictions">${predictionRows(player)}</ul>`
            : `<p class="dest muted">${STATUS_LABELS[player.commitStatus] || 'In the portal'} · no predictions yet</p>`

    const photo = player.imageUrl
        ? `<img src="${escapeHtml(player.imageUrl)}" alt="" loading="lazy">`
        : `<div class="avatar">${escapeHtml(player.name.charAt(0))}</div>`

    return `
        <article class="card">
            <div class="card-head">
                ${photo}
                <div>
                    <h2>${escapeHtml(player.name)}</h2>
                    <p class="meta">${details}</p>
                </div>
            </div>
            <p class="from">From <strong>${escapeHtml(player.currentTeam || 'Unknown')}</strong></p>
            <p class="rating">
                <span class="stars">${stars(player.starRating)}</span>
                ${player.positionRanking > 0 ? `<span class="muted">#${player.positionRanking} ${escapeHtml(player.position)}</span>` : ''}
            </p>
            ${destination}
        </article>`
}

const displayPlayers = () => {
    const players = playerData[activeGroup]
    listArea.innerHTML = players.length
        ? players.map(playerCard).join('')
        : `<p class="empty">${EMPTY_MESSAGES[activeGroup]}</p>`
}

const updateTabs = () => {
    tabs.hidden = false
    tabs.querySelectorAll('.tab').forEach((tab) => {
        tab.classList.toggle('active', tab.dataset.group === activeGroup)
        tab.querySelector('.count').textContent = playerData[tab.dataset.group].length
    })
}

const getAndDisplayPlayers = async () => {
    const refresh = playerData !== null
    transferButton.disabled = true
    transferButton.textContent = 'Loading...'
    statusText.textContent = ''
    try {
        playerData = await getPlayers(refresh)
        const updated = new Date(playerData.updatedAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
        summary.textContent = `${playerData.year} portal cycle · ${playerData.totalInPortal.toLocaleString()} players entered · updated ${updated}`
        updateTabs()
        displayPlayers()
    } catch (error) {
        console.error(error)
        statusText.textContent = `Couldn't load transfers: ${error.message}`
    } finally {
        transferButton.disabled = false
        transferButton.textContent = playerData ? 'Refresh' : 'Get Transfer List'
    }
}

tabs.addEventListener('click', (event) => {
    const tab = event.target.closest('.tab')
    if (!tab || !playerData) return
    activeGroup = tab.dataset.group
    updateTabs()
    displayPlayers()
})

transferButton.addEventListener('click', getAndDisplayPlayers)
