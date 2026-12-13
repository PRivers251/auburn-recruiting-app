// When served by the FastAPI backend this is same-origin. If you open index.html
// straight from disk, fall back to the local dev server.
const API_BASE = location.protocol === 'file:' ? 'http://localhost:5000' : ''
const TEAM = 'Auburn Tigers'

// Each section is one API endpoint split into tabs. Tabs with `byPercent` are
// prediction-based, so the minimum-% slider applies to them.
const SECTIONS = {
    portal: {
        endpoint: '/get-auburn-transfer-players',
        summary: (d) => `${d.year} portal cycle · ${d.total.toLocaleString()} players entered`,
        tabs: [
            { group: 'committed', label: 'Committed', empty: 'No portal commitments to Auburn yet this cycle.' },
            { group: 'targets', label: 'Predicted', byPercent: true, empty: 'No uncommitted portal players have an Auburn prediction at or above this level.' },
            { group: 'departures', label: 'Leaving', empty: 'No Auburn players have entered the portal yet.' },
        ],
    },
    recruiting: {
        endpoint: '/get-auburn-recruits',
        summary: (d) => `Class of ${d.year} · ${d.total.toLocaleString()} commitments nationally`,
        tabs: [
            { group: 'commits', label: 'Committed', empty: 'No high school commitments to Auburn yet for this class.' },
            { group: 'flips', label: 'Flip Watch', byPercent: true, empty: 'No recruits committed elsewhere have an Auburn prediction at or above this level.' },
            { group: 'visits', label: 'Visits', isVisits: true, empty: 'No visits match these filters.' },
        ],
    },
}

const STATUS_LABELS = {
    Expected: 'Expected to enter the portal',
    Entered: 'In the portal',
    Withdrawn: 'Withdrew from the portal',
}

const listArea = document.getElementById('list-area')
const refreshButton = document.getElementById('refresh')
const statusText = document.getElementById('status')
const summary = document.getElementById('summary')
const sectionNav = document.getElementById('sections')
const tabNav = document.getElementById('tabs')
const filter = document.getElementById('filter')
const minPercentInput = document.getElementById('min-percent')
const minPercentValue = document.getElementById('min-percent-value')
const visitFilter = document.getElementById('visit-filter')
const officialOnly = document.getElementById('official-only')
const pastRange = document.getElementById('past-range')

const data = { portal: null, recruiting: null }
let activeSection = 'portal'
const activeTab = { portal: 'committed', recruiting: 'commits' }

const escapeHtml = (value) =>
    String(value ?? '').replace(/[&<>"']/g, (c) => ({
        '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    })[c])

const fetchSection = async (section, refresh = false) => {
    const url = `${API_BASE}${SECTIONS[section].endpoint}${refresh ? '?refresh=true' : ''}`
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

// Visit dates arrive as YYYY-MM-DD; build them as local dates so they don't shift a day.
const parseDate = (iso) => {
    const [y, m, d] = iso.split('-').map(Number)
    return new Date(y, m - 1, d)
}

const playerCard = (player, tab, visit = null) => {
    const isRecruit = activeSection === 'recruiting'
    const details = [
        player.position,
        player.height,
        player.weight ? `${player.weight} lbs` : '',
        player.classYear ? `Class of ${player.classYear}` : '',
    ].filter(Boolean).map(escapeHtml).join(' · ')

    const origin = isRecruit
        ? `${escapeHtml(player.highSchool || 'Unknown school')}${player.hometown ? ` <span class="muted">· ${escapeHtml(player.hometown)}</span>` : ''}`
        : `From <strong>${escapeHtml(player.currentTeam || 'Unknown')}</strong>`

    const commitLine = player.committedTo
        ? `<p class="dest">${player.commitStatus === 'Signed' ? 'Signed with' : 'Committed to'} <strong>${escapeHtml(player.committedTo)}</strong></p>`
        : ''

    // Prediction-based tabs: always show the breakdown, since the % is the point.
    let destination
    if (tab.byPercent) {
        destination = `${commitLine}<ul class="predictions">${predictionRows(player)}</ul>`
    } else if (player.committedTo) {
        destination = commitLine
    } else if (player.predictions.length) {
        destination = `<ul class="predictions">${predictionRows(player)}</ul>`
    } else {
        const label = isRecruit ? 'Uncommitted' : STATUS_LABELS[player.commitStatus] || 'In the portal'
        destination = `<p class="dest muted">${label} · no predictions yet</p>`
    }

    const photo = player.imageUrl
        ? `<img src="${escapeHtml(player.imageUrl)}" alt="" loading="lazy" data-initial="${escapeHtml(player.name.charAt(0))}">`
        : `<div class="avatar">${escapeHtml(player.name.charAt(0))}</div>`

    const badge = visit
        ? `<span class="badge ${visit.official ? '' : 'unofficial'}">${visit.official ? 'Official' : 'Unofficial'}</span>`
        : tab.byPercent
        ? `<span class="badge" title="On3 prediction for Auburn">${Math.round(player.auburnPercent)}% AU</span>`
        : player.commitStatus === 'Signed' && player.committedTo === TEAM
            ? '<span class="badge signed">Signed</span>'
            : ''

    return `
        <article class="card">
            <div class="card-head">
                ${photo}
                <div class="card-title">
                    <h2>${escapeHtml(player.name)}</h2>
                    <p class="meta">${details}</p>
                </div>
                ${badge}
            </div>
            <p class="from">${origin}</p>
            <p class="rating">
                <span class="stars">${stars(player.starRating)}</span>
                ${player.positionRanking > 0 ? `<span class="muted">#${player.positionRanking} ${escapeHtml(player.position)}</span>` : ''}
            </p>
            ${destination}
        </article>`
}

const visibleVisits = (visits) => {
    const days = pastRange.value
    const cutoff = days === 'all' ? null : Date.now() - Number(days) * 24 * 60 * 60 * 1000
    return visits.filter((v) =>
        (!officialOnly.checked || v.official) &&
        (v.upcoming || cutoff === null || parseDate(v.date).getTime() >= cutoff))
}

const visiblePlayers = (tab) => {
    const players = data[activeSection][tab.group] || []
    if (tab.isVisits) return visibleVisits(players)
    if (!tab.byPercent) return players
    const min = Number(minPercentInput.value)
    return players.filter((p) => p.auburnPercent >= min)
}

const render = () => {
    const section = SECTIONS[activeSection]
    const sectionData = data[activeSection]
    const tab = section.tabs.find((t) => t.group === activeTab[activeSection])

    sectionNav.querySelectorAll('.section').forEach((b) =>
        b.classList.toggle('active', b.dataset.section === activeSection))

    tabNav.innerHTML = section.tabs.map((t) => `
        <button class="tab ${t.group === tab.group ? 'active' : ''}" data-group="${t.group}">
            ${t.label} <span class="count">${sectionData ? visiblePlayers(t).length : '–'}</span>
        </button>`).join('')

    filter.hidden = !tab.byPercent
    visitFilter.hidden = !tab.isVisits
    minPercentValue.textContent = `${minPercentInput.value}%`

    if (!sectionData) {
        summary.textContent = 'Loading...'
        listArea.innerHTML = ''
        return
    }

    const updated = new Date(sectionData.updatedAt).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
    summary.textContent = `${section.summary(sectionData)} · updated ${updated}`

    if (tab.isVisits) {
        renderVisits(tab, sectionData)
        return
    }

    const players = visiblePlayers(tab)
    listArea.innerHTML = players.length
        ? players.map((p) => playerCard(p, tab)).join('')
        : `<p class="empty">${tab.empty}</p>`
}

// Visits are shown under a heading per date: upcoming soonest-first, then past
// most-recent-first (the backend already sorts them that way).
const renderVisits = (tab, sectionData) => {
    if (sectionData.visitsError) {
        listArea.innerHTML = `<p class="empty">${escapeHtml(sectionData.visitsError)}</p>`
        return
    }
    const visits = visiblePlayers(tab)
    if (!visits.length) {
        listArea.innerHTML = `<p class="empty">${tab.empty}</p>`
        return
    }

    const byDate = new Map()
    visits.forEach((v) => {
        if (!byDate.has(v.date)) byDate.set(v.date, [])
        byDate.get(v.date).push(v)
    })

    listArea.innerHTML = [...byDate].map(([date, group]) => {
        const label = parseDate(date).toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' })
        const official = group.filter((v) => v.official).length
        return `
            <h3 class="date-head">
                ${label}
                ${group[0].upcoming ? '<span class="tag">Upcoming</span>' : ''}
                <span class="muted">${group.length} visitor${group.length === 1 ? '' : 's'}${official ? ` · ${official} official` : ''}</span>
            </h3>
            ${group.map((v) => playerCard(v.player, tab, v)).join('')}`
    }).join('')
}

const load = async (refresh = false) => {
    refreshButton.disabled = true
    refreshButton.textContent = 'Loading...'
    statusText.textContent = ''

    // Load both sections at once; each renders as soon as it arrives.
    await Promise.all(Object.keys(SECTIONS).map(async (section) => {
        try {
            data[section] = await fetchSection(section, refresh)
        } catch (error) {
            console.error(error)
            statusText.textContent = `Couldn't load ${section === 'portal' ? 'transfers' : 'recruits'}: ${error.message}`
        }
        render()
    }))

    refreshButton.disabled = false
    refreshButton.textContent = 'Refresh'
}

sectionNav.addEventListener('click', (event) => {
    const button = event.target.closest('.section')
    if (!button) return
    activeSection = button.dataset.section
    render()
})

tabNav.addEventListener('click', (event) => {
    const button = event.target.closest('.tab')
    if (!button) return
    activeTab[activeSection] = button.dataset.group
    render()
})

// Swap broken player photos for the initial-letter avatar.
listArea.addEventListener('error', (event) => {
    const img = event.target
    if (img.tagName !== 'IMG') return
    const avatar = document.createElement('div')
    avatar.className = 'avatar'
    avatar.textContent = img.dataset.initial || ''
    img.replaceWith(avatar)
}, true)

minPercentInput.addEventListener('input', render)
officialOnly.addEventListener('change', render)
pastRange.addEventListener('change', render)
refreshButton.addEventListener('click', () => load(true))

render()
load()
