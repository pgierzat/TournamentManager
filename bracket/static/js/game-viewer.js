// Get result data and depth from the page
let resultData = null;
let depth = 1;

try {
    const resultElement = document.getElementById('result-data');
    depth = parseInt(resultElement.dataset.depth || 1);
    if (resultElement && resultElement.textContent.trim()) {
        resultData = JSON.parse(resultElement.textContent);
    }
} catch (e) {
    console.log('No result data or invalid JSON');
}

function displayResults() {
    const container = document.getElementById('results-container');
    
    if (!resultData) {
        container.innerHTML = `
            <div class="no-result-message">
                <i class="fas fa-clock fa-2x mb-3"></i>
                <h5>Match Not Yet Played</h5>
                <p>Results will be displayed here once the match is completed.</p>
            </div>
        `;
        return;
    }

    let html = '';

    // Display match score
    html += `
        <h4 class="text-center mb-4">Final Score</h4>
        <div class="row mb-5">
            <div class="col-5 text-center">
                <div class="game-score-display mx-auto ${resultData.result[0] > resultData.result[1] ? 'game-score-win' : resultData.result[0] < resultData.result[1] ? 'game-score-lose' : ''}">
                    ${resultData.result[0]}
                </div>
            </div>
            <div class="col-2 d-flex align-items-center justify-content-center">
                <span class="score-colon">:</span>
            </div>
            <div class="col-5 text-center">
                <div class="game-score-display mx-auto ${resultData.result[1] > resultData.result[0] ? 'game-score-win' : resultData.result[1] < resultData.result[0] ? 'game-score-lose' : ''}">
                    ${resultData.result[1]}
                </div>
            </div>
        </div>
    `;

    // Display sets if depth >= 2
    if (depth >= 2 && resultData.details && resultData.details.length > 0) {
        html += `<h5 class="text-center mb-3">Set Breakdown</h5>`;
        
        resultData.details.forEach((set, setIndex) => {
            const setNumber = setIndex + 1;
            html += `
                <div class="mb-4">
                    <div class="collapse-header p-2 border rounded" data-bs-toggle="collapse" data-bs-target="#collapse-set-${setNumber}">
                        <div class="row align-items-center">
                            <div class="col text-center">
                                <h6 class="mb-0">Set ${setNumber}</h6>
                            </div>
                        </div>
                    </div>
                    <div class="row mt-2 mb-3">
                        <div class="col"></div>
                        <div class="col-2">
                            <div class="set-score-display ${set.result[0] > set.result[1] ? 'set-score-win' : set.result[0] < set.result[1] ? 'set-score-lose' : ''}">
                                ${set.result[0]}
                            </div>
                        </div>
                        <div class="col-2 d-flex align-items-center justify-content-center">
                            <span style="font-size: 1.5rem; font-weight: bold;">:</span>
                        </div>
                        <div class="col-2">
                            <div class="set-score-display ${set.result[1] > set.result[0] ? 'set-score-win' : set.result[1] < set.result[0] ? 'set-score-lose' : ''}">
                                ${set.result[1]}
                            </div>
                        </div>
                        <div class="col"></div>
                    </div>
            `;

            // Display games if depth == 3
            if (depth === 3 && set.details && set.details.length > 0) {
                html += `<div class="collapse show mt-3" id="collapse-set-${setNumber}">
                            <h6 class="text-center mb-2">Games in Set ${setNumber}</h6>`;
                
                set.details.forEach((game, gameIndex) => {
                    const gameNumber = gameIndex + 1;
                    html += `
                        <div class="row mb-2 align-items-center">
                            <div class="col text-end">
                                <span class="badge bg-secondary">Game ${gameNumber}</span>
                            </div>
                            <div class="col-1">
                                <div class="game-detail-score ${game.result[0] > game.result[1] ? 'game-detail-win' : game.result[0] < game.result[1] ? 'game-detail-lose' : ''}">
                                    ${game.result[0]}
                                </div>
                            </div>
                            <div class="col-2 text-center">
                                <span>:</span>
                            </div>
                            <div class="col-1">
                                <div class="game-detail-score ${game.result[1] > game.result[0] ? 'game-detail-win' : game.result[1] < game.result[0] ? 'game-detail-lose' : ''}">
                                    ${game.result[1]}
                                </div>
                            </div>
                            <div class="col text-center"></div>
                        </div>
                    `;
                });
                
                html += `
                        </div>
                    </div>
                `;
            }

            html += `
                    </div>
                </div>
            `;
        });
    }

    container.innerHTML = html;
}

function displayStatistics() {
    const badges = document.getElementsByClassName('stat-badge');

    Array.from(badges).forEach((badge) => {
        const statName = badge.dataset.statName;
        const emoji = getStatEmoji(statName);

        const statValue = Number(badge.dataset.statValue);
        const parsedValue = Number.isInteger(statValue) ? parseInt(statValue).toString() : statValue;
        badge.textContent = `${emoji} ${parsedValue}`
    
        new bootstrap.Tooltip(badge, {
            title: statName.toUpperCase(),
            placement: 'top',
            trigger: 'hover'
        });
    })

    statDisplay.style.cursor = 'pointer';
}

// Load results when DOM is ready
document.addEventListener('DOMContentLoaded', function() {
    displayResults();
    displayStatistics();
});