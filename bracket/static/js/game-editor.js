// Initialize based on depth
const depth = parseInt(document.getElementById('sets-container')?.dataset.depth || 1);

// Get existing result data from context (passed from Django template)
let existingResult = null;
try {
    const resultElement = document.getElementById('existing-result-data');
    console.log(resultElement)
    if (resultElement && resultElement.textContent.trim()) {
        existingResult = JSON.parse(resultElement.textContent);
    }
} catch (e) {
    console.log('No existing result data or invalid JSON');
}

function createSetTemplate(setNumber) {
    return `
        <div class="row align-items-center mb-3">
            <div class="col"></div>
            <div class="col-2 d-flex align-items-center">
                <button class="btn btn-sm mx-auto" type="button" data-bs-toggle="collapse" data-bs-target="#collapse-games-${setNumber}">
                    <h6 class="text-center m-0">Set ${setNumber}</h6>
                </button>
            </div>
            <div class="col">
                <button type="button" class="btn btn-sm btn-outline-danger remove-set">×</button>
            </div>
        </div>
        <div class="set-row row mb-4 align-items-center">
            <div class="col text-end">
                <input type="number" class="form-control d-inline-block game-input text-end" name="team1_set${setNumber}" min="0" max="99" value="0" required ${depth > 2 ? 'readonly' : ''}>
            </div>
            <div class="col-1 text-center">:</div>
            <div class="col">
                <input type="number" class="form-control d-inline-block game-input" name="team2_set${setNumber}" min="0" max="99" value="0" required ${depth > 2 ? 'readonly' : ''}>
            </div>
        </div>
        ${depth === 3 ? `
        <div class="collapse show" id="collapse-games-${setNumber}">
            <div class="games-container" id="games-container-${setNumber}">
                ${createGameTemplate(setNumber, 1)}
            </div>
            <div class="text-center mt-2">
                <button type="button" class="btn btn-sm btn-outline-secondary add-game" data-set="${setNumber}">Add Game</button>
            </div>
        </div>` : ''}`;
}

function createGameTemplate(setNumber, gameNumber) {
    return `
        <div class="game-row row mb-2 align-items-center">
            <div class="col text-end">
                <span class="badge bg-secondary mx-4">Game ${gameNumber}</span>
                <input type="number" class="form-control d-inline-block game-input text-end" name="team1_set${setNumber}_game${gameNumber}" min="0" max="99" value="0" required>
            </div>
            <div class="col-1 text-center">:</div>
            <div class="col">
                <input type="number" class="form-control d-inline-block game-input" name="team2_set${setNumber}_game${gameNumber}" min="0" max="99" value="0" required>
                <button type="button" class="btn btn-sm btn-outline-danger remove-game mx-4">×</button>
            </div>
        </div>`;
}

let setCount = 1;
let gameCounts = { 1: 1 };

function loadExistingResults() {
    if (!existingResult) return;

    if (depth === 1) {
        // Load match score only
        document.querySelector('input[name="team1_score"]').value = existingResult.result[0] || 0;
        document.querySelector('input[name="team2_score"]').value = existingResult.result[1] || 0;
        updateScoreHighlighting();
    } else if (depth === 2) {
        // Load match score
        document.querySelector('input[name="team1_score"]').value = existingResult.result[0] || 0;
        document.querySelector('input[name="team2_score"]').value = existingResult.result[1] || 0;

        // Load sets
        if (existingResult.details && existingResult.details.length > 0) {
            // Remove existing sets except the first one
            const setsContainer = document.getElementById('sets-container');
            const existingSets = setsContainer.querySelectorAll('.set-container');
            for (let i = 1; i < existingSets.length; i++) {
                existingSets[i].remove();
            }

            // Load first set
            if (existingResult.details[0]) {
                document.querySelector('input[name="team1_set1"]').value = existingResult.details[0].result[0] || 0;
                document.querySelector('input[name="team2_set1"]').value = existingResult.details[0].result[1] || 0;
            }

            // Add additional sets
            for (let i = 1; i < existingResult.details.length; i++) {
                setCount++;
                gameCounts[setCount] = 1;
                const container = document.getElementById('sets-container');
                const newSet = document.createElement('div');
                newSet.className = 'set-container mb-4';
                newSet.innerHTML = createSetTemplate(setCount);
                container.appendChild(newSet);

                // Set values for the new set
                document.querySelector(`input[name="team1_set${setCount}"]`).value = existingResult.details[i].result[0] || 0;
                document.querySelector(`input[name="team2_set${setCount}"]`).value = existingResult.details[i].result[1] || 0;
            }
        }
        updateAllScoreHighlighting();
    } else if (depth === 3) {
        // Load match score
        document.querySelector('input[name="team1_score"]').value = existingResult.result[0] || 0;
        document.querySelector('input[name="team2_score"]').value = existingResult.result[1] || 0;

        // Load sets and games
        if (existingResult.details && existingResult.details.length > 0) {
            // Remove existing sets except the first one
            const setsContainer = document.getElementById('sets-container');
            const existingSets = setsContainer.querySelectorAll('.set-container');
            for (let i = 1; i < existingSets.length; i++) {
                existingSets[i].remove();
            }

            // Load first set
            loadSetData(1, existingResult.details[0]);

            // Add additional sets
            for (let i = 1; i < existingResult.details.length; i++) {
                setCount++;
                const container = document.getElementById('sets-container');
                const newSet = document.createElement('div');
                newSet.className = 'set-container mb-4';
                newSet.innerHTML = createSetTemplate(setCount);
                container.appendChild(newSet);

                loadSetData(setCount, existingResult.details[i]);
            }
        }
        updateAllScoreHighlighting();
    }
}

function loadSetData(setNumber, setData) {
    if (!setData) return;

    // Set set score
    document.querySelector(`input[name="team1_set${setNumber}"]`).value = setData.result[0] || 0;
    document.querySelector(`input[name="team2_set${setNumber}"]`).value = setData.result[1] || 0;

    // Load games if they exist
    if (setData.details && setData.details.length > 0) {
        const gamesContainer = document.getElementById(`games-container-${setNumber}`);
        
        // Remove existing games except the first one
        const existingGames = gamesContainer.querySelectorAll('.game-row');
        for (let i = 1; i < existingGames.length; i++) {
            existingGames[i].remove();
        }

        // Load first game
        if (setData.details[0]) {
            document.querySelector(`input[name="team1_set${setNumber}_game1"]`).value = setData.details[0].result[0] || 0;
            document.querySelector(`input[name="team2_set${setNumber}_game1"]`).value = setData.details[0].result[1] || 0;
        }

        // Add additional games
        gameCounts[setNumber] = setData.details.length;
        for (let i = 1; i < setData.details.length; i++) {
            const gameNumber = i + 1;
            const newGame = document.createElement('div');
            newGame.innerHTML = createGameTemplate(setNumber, gameNumber);
            gamesContainer.appendChild(newGame.firstElementChild);

            // Set values for the new game
            document.querySelector(`input[name="team1_set${setNumber}_game${gameNumber}"]`).value = setData.details[i].result[0] || 0;
            document.querySelector(`input[name="team2_set${setNumber}_game${gameNumber}"]`).value = setData.details[i].result[1] || 0;
        }
    }
}

function updateScoreHighlighting() {
    if (depth === 1) {
        const team1Score = parseInt(document.querySelector('input[name="team1_score"]').value) || 0;
        const team2Score = parseInt(document.querySelector('input[name="team2_score"]').value) || 0;
        
        const team1Input = document.querySelector('input[name="team1_score"]');
        const team2Input = document.querySelector('input[name="team2_score"]');
        
        team1Input.classList.remove('game-input-win', 'game-input-lose');
        team2Input.classList.remove('game-input-win', 'game-input-lose');
        
        if (team1Score > team2Score) {
            team1Input.classList.add('game-input-win');
            team2Input.classList.add('game-input-lose');
        } else if (team2Score > team1Score) {
            team2Input.classList.add('game-input-win');
            team1Input.classList.add('game-input-lose');
        }
    }
}

function updateAllScoreHighlighting() {
    // Update match score highlighting
    const team1MatchScore = parseInt(document.querySelector('input[name="team1_score"]').value) || 0;
    const team2MatchScore = parseInt(document.querySelector('input[name="team2_score"]').value) || 0;
    
    const team1MatchInput = document.querySelector('input[name="team1_score"]');
    const team2MatchInput = document.querySelector('input[name="team2_score"]');
    
    team1MatchInput.classList.remove('game-input-win', 'game-input-lose');
    team2MatchInput.classList.remove('game-input-win', 'game-input-lose');
    
    if (team1MatchScore > team2MatchScore) {
        team1MatchInput.classList.add('game-input-win');
        team2MatchInput.classList.add('game-input-lose');
    } else if (team2MatchScore > team1MatchScore) {
        team2MatchInput.classList.add('game-input-win');
        team1MatchInput.classList.add('game-input-lose');
    }

    // Update set score highlighting
    const sets = document.getElementsByClassName('set-container');
    Array.from(sets).forEach((set, index) => {
        const setNumber = index + 1;
        const team1SetInput = document.querySelector(`input[name="team1_set${setNumber}"]`);
        const team2SetInput = document.querySelector(`input[name="team2_set${setNumber}"]`);
        
        if (team1SetInput && team2SetInput) {
            const team1Score = parseInt(team1SetInput.value) || 0;
            const team2Score = parseInt(team2SetInput.value) || 0;
            
            team1SetInput.classList.remove('game-input-win', 'game-input-lose');
            team2SetInput.classList.remove('game-input-win', 'game-input-lose');
            
            if (team1Score > team2Score) {
                team1SetInput.classList.add('game-input-win');
                team2SetInput.classList.add('game-input-lose');
            } else if (team2Score > team1Score) {
                team2SetInput.classList.add('game-input-win');
                team1SetInput.classList.add('game-input-lose');
            }

            // Update game highlighting for this set if depth is 3
            if (depth === 3) {
                const gamesContainer = document.getElementById(`games-container-${setNumber}`);
                if (gamesContainer) {
                    const games = gamesContainer.getElementsByClassName('game-row');
                    Array.from(games).forEach((game) => {
                        const team1GameInput = game.querySelector(`input[name^="team1_set${setNumber}_game"]`);
                        const team2GameInput = game.querySelector(`input[name^="team2_set${setNumber}_game"]`);
                        
                        const team1GameScore = parseInt(team1GameInput.value) || 0;
                        const team2GameScore = parseInt(team2GameInput.value) || 0;
                        
                        team1GameInput.classList.remove('game-input-win', 'game-input-lose');
                        team2GameInput.classList.remove('game-input-win', 'game-input-lose');
                        
                        if (team1GameScore > team2GameScore) {
                            team1GameInput.classList.add('game-input-win');
                            team2GameInput.classList.add('game-input-lose');
                        } else if (team2GameScore > team1GameScore) {
                            team2GameInput.classList.add('game-input-win');
                            team1GameInput.classList.add('game-input-lose');
                        }
                    });
                }
            }
        }
    });
}

function calculateSetScore(setNum) {
    const gamesContainer = document.getElementById(`games-container-${setNum}`);
    const games = gamesContainer.getElementsByClassName('game-row');
    let team1Wins = 0;
    let team2Wins = 0;

    for (let game of games) {
        const team1Input = game.querySelector(`input[name^="team1_set${setNum}_game"]`);
        const team2Input = game.querySelector(`input[name^="team2_set${setNum}_game"]`);
        const team1Score = parseInt(team1Input.value) || 0;
        const team2Score = parseInt(team2Input.value) || 0;
        
        // Remove existing win/lose classes
        team1Input.classList.remove('game-input-win', 'game-input-lose');
        team2Input.classList.remove('game-input-win', 'game-input-lose');
        
        if (team1Score > team2Score) {
            team1Wins++;
            team1Input.classList.add('game-input-win');
            team2Input.classList.add('game-input-lose');
        }
        if (team2Score > team1Score) {
            team2Wins++;
            team2Input.classList.add('game-input-win');
            team1Input.classList.add('game-input-lose');
        }
    }

    const team1SetInput = document.querySelector(`input[name="team1_set${setNum}"]`);
    const team2SetInput = document.querySelector(`input[name="team2_set${setNum}"]`);
    
    // Remove existing win/lose classes from set inputs
    team1SetInput.classList.remove('game-input-win', 'game-input-lose');
    team2SetInput.classList.remove('game-input-win', 'game-input-lose');
    
    // Set values and add win/lose classes based on wins comparison
    team1SetInput.value = team1Wins;
    team2SetInput.value = team2Wins;
    
    if (team1Wins > team2Wins) {
        team1SetInput.classList.add('game-input-win');
        team2SetInput.classList.add('game-input-lose');
    } else if (team2Wins > team1Wins) {
        team2SetInput.classList.add('game-input-win');
        team1SetInput.classList.add('game-input-lose');
    }

    calculateMatchScore();
}

function calculateMatchScore() {
    const setsContainer = document.getElementById('sets-container');
    const sets = setsContainer.getElementsByClassName('set-container');
    let team1Sets = 0;
    let team2Sets = 0;

    for (let set of sets) {
        const setNum = set.querySelector('h6').textContent.split(' ')[1];
        const team1Score = parseInt(set.querySelector(`input[name="team1_set${setNum}"]`).value) || 0;
        const team2Score = parseInt(set.querySelector(`input[name="team2_set${setNum}"]`).value) || 0;
        
        if (team1Score > team2Score) team1Sets++;
        if (team2Score > team1Score) team2Sets++;
    }

    const team1MatchInput = document.querySelector('input[name="team1_score"]');
    const team2MatchInput = document.querySelector('input[name="team2_score"]');

    // Remove existing win/lose classes
    team1MatchInput.classList.remove('game-input-win', 'game-input-lose');
    team2MatchInput.classList.remove('game-input-win', 'game-input-lose');

    team1MatchInput.value = team1Sets;
    team2MatchInput.value = team2Sets;

    if (team1Sets > team2Sets) {
        team1MatchInput.classList.add('game-input-win');
        team2MatchInput.classList.add('game-input-lose');
    } else if (team2Sets > team1Sets) {
        team2MatchInput.classList.add('game-input-win');
        team1MatchInput.classList.add('game-input-lose');
    }
}

function updateGameNumbers(setNum) {
    const gamesContainer = document.getElementById(`games-container-${setNum}`);
    const games = gamesContainer.getElementsByClassName('game-row');
    Array.from(games).forEach((game, index) => {
        const gameNumber = index + 1;
        game.querySelector('.badge').textContent = `Game ${gameNumber}`;
        const team1Input = game.querySelector(`input[name^="team1_set${setNum}_game"]`);
        const team2Input = game.querySelector(`input[name^="team2_set${setNum}_game"]`);
        team1Input.name = `team1_set${setNum}_game${gameNumber}`;
        team2Input.name = `team2_set${setNum}_game${gameNumber}`;
    });
    gameCounts[setNum] = games.length;
}

// Set readonly states based on depth
const team1Score = document.querySelector('input[name="team1_score"]');
const team2Score = document.querySelector('input[name="team2_score"]');
const team1Set1 = document.querySelector('input[name="team1_set1"]');
const team2Set1 = document.querySelector('input[name="team2_set1"]');

if (depth > 1) {
    team1Score.readOnly = true;
    team2Score.readOnly = true;
} else {
    team1Score.readOnly = false;
    team2Score.readOnly = false;
}

if (depth == 2) {
    if (team1Set1) team1Set1.readOnly = false;
    if (team2Set1) team2Set1.readOnly = false;
} else if(depth > 2) {
    if (team1Set1) team1Set1.readOnly = true;
    if (team2Set1) team2Set1.readOnly = true;
}
    
// Add Set Button
if (depth >= 2){
    document.getElementById('addSetBtn').addEventListener('click', function() {
        setCount++;
        gameCounts[setCount] = 1;
        const container = document.getElementById('sets-container');
        const newSet = document.createElement('div');
        newSet.className = 'set-container mb-4';
        newSet.innerHTML = createSetTemplate(setCount);
        container.appendChild(newSet);
    });
}

// Add Game Button
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('add-game')) {
        const setNum = e.target.dataset.set;
        gameCounts[setNum]++;
        const container = document.getElementById(`games-container-${setNum}`);
        const newGame = document.createElement('div');
        newGame.innerHTML = createGameTemplate(setNum, gameCounts[setNum]);
        container.appendChild(newGame.firstElementChild);
    }
});

// Remove Set Button
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('remove-set')) {
        const setContainer = e.target.closest('.set-container');
        if (document.getElementsByClassName('set-container').length > 1) {
            setContainer.remove();
            
            // Update set numbers for remaining sets
            const sets = document.getElementsByClassName('set-container');
            Array.from(sets).forEach((set, index) => {
                const setNumber = index + 1;
                const oldSetNumber = set.querySelector('h6').textContent.split(' ')[1];
                
                // Update set title
                set.querySelector('h6').textContent = `Set ${setNumber}`;
                // Update input names
                set.querySelector(`input[name^="team1_set"]`).name = `team1_set${setNumber}`;
                set.querySelector(`input[name^="team2_set"]`).name = `team2_set${setNumber}`;
                
                if (depth === 3) {
                    // Update collapse target
                    set.querySelector('button[data-bs-toggle="collapse"]').dataset.bsTarget = `#collapse-games-${setNumber}`;
                    // Update games container ID
                    const gamesContainer = set.querySelector('.games-container');
                    gamesContainer.id = `games-container-${setNumber}`;
                    // Update collapse ID
                    const collapseDiv = set.querySelector('.collapse');
                    collapseDiv.id = `collapse-games-${setNumber}`;
                    // Update add game button dataset
                    set.querySelector('.add-game').dataset.set = setNumber;
                    
                    // Update game names in this set
                    const games = gamesContainer.getElementsByClassName('game-row');
                    Array.from(games).forEach((game, gameIndex) => {
                        const gameNumber = gameIndex + 1;
                        game.querySelector(`input[name^="team1_set${oldSetNumber}_game"]`).name = `team1_set${setNumber}_game${gameNumber}`;
                        game.querySelector(`input[name^="team2_set${oldSetNumber}_game"]`).name = `team2_set${setNumber}_game${gameNumber}`;
                    });
                    gameCounts[setNumber] = games.length;
                }
                
                // Recalculate this set's score
                if (depth === 3) {
                    calculateSetScore(setNumber);
                }
            });
            
            setCount = sets.length;
            calculateMatchScore();
            
            // Cleanup old game counts
            Object.keys(gameCounts).forEach(key => {
                if (parseInt(key) > setCount) {
                    delete gameCounts[key];
                }
            });
        }
    }
});

// Remove Game Button
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('remove-game')) {
        const gameRow = e.target.closest('.game-row');
        const setNum = gameRow.querySelector('input').name.split('_')[1].replace('set', '');
        if (gameRow.parentElement.children.length > 1) {
            gameRow.remove();
            updateGameNumbers(setNum);
            calculateSetScore(setNum);
        }
    }
});

// Only show and enable relevant event listeners based on depth
document.addEventListener('DOMContentLoaded', function() {
    if (depth === 1) {
        // Only match score is editable
        document.querySelectorAll('input[name^="team"]').forEach(input => {
            if (!input.name.match(/^team[12]_score$/)) {
                input.parentElement.parentElement.style.display = 'none';
            }
        });
    }

    if (depth <= 2) {
        // Hide game-related elements
        document.querySelectorAll('.games-container, .add-game').forEach(el => {
            el.style.display = 'none';
        });
    }

    // Load existing results after DOM is ready
    loadExistingResults();
});

document.addEventListener('input', function(e) {
    if (depth === 1 && e.target.name && (e.target.name === 'team1_score' || e.target.name === 'team2_score')) {
        updateScoreHighlighting();
    } else if (depth === 2 && e.target.name && e.target.name.includes('set')) {
        const setNum = e.target.name.split('_')[1].replace('set', '');
        const team1SetInput = document.querySelector(`input[name="team1_set${setNum}"]`);
        const team2SetInput = document.querySelector(`input[name="team2_set${setNum}"]`);
        
        const team1Score = parseInt(team1SetInput.value) || 0;
        const team2Score = parseInt(team2SetInput.value) || 0;
        
        team1SetInput.classList.remove('game-input-win', 'game-input-lose');
        team2SetInput.classList.remove('game-input-win', 'game-input-lose');
        
        if (team1Score > team2Score) {
            team1SetInput.classList.add('game-input-win');
            team2SetInput.classList.add('game-input-lose');
        } else if (team2Score > team1Score) {
            team2SetInput.classList.add('game-input-win');
            team1SetInput.classList.add('game-input-lose');
        }
        calculateMatchScore();
    } else if (depth === 3 && e.target.name && e.target.name.includes('game')) {
        const setNum = e.target.name.split('_')[1].replace('set', '');
        calculateSetScore(setNum);
    }
});

// Add form submit handler
document.querySelector('form').addEventListener('submit', function(e) {
    e.preventDefault();
    
    let resultData = {};
    
    if (depth === 1) {
        const team1Score = parseInt(document.querySelector('input[name="team1_score"]').value) || 0;
        const team2Score = parseInt(document.querySelector('input[name="team2_score"]').value) || 0;
        
        resultData = {
            result: [team1Score, team2Score],
            details: []
        };
    } else if (depth === 2) {
        const sets = document.getElementsByClassName('set-container');
        const setResults = [];
        
        Array.from(sets).forEach((set) => {
            const team1Score = parseInt(set.querySelector('input[name^="team1_set"]').value) || 0;
            const team2Score = parseInt(set.querySelector('input[name^="team2_set"]').value) || 0;
            
            setResults.push({
                result: [team1Score, team2Score],
                details: []
            });
        });
        
        const team1SetsWon = setResults.filter(s => s.result[0] > s.result[1]).length;
        const team2SetsWon = setResults.filter(s => s.result[1] > s.result[0]).length;
        
        resultData = {
            result: [team1SetsWon, team2SetsWon],
            details: setResults
        };
    } else if (depth === 3) {
        const sets = document.getElementsByClassName('set-container');
        const setResults = [];
        
        Array.from(sets).forEach((set) => {
            const games = set.getElementsByClassName('game-row');
            const gameResults = [];
            
            Array.from(games).forEach((game) => {
                const team1Score = parseInt(game.querySelector('input[name^="team1_"]').value) || 0;
                const team2Score = parseInt(game.querySelector('input[name^="team2_"]').value) || 0;
                
                gameResults.push({
                    result: [team1Score, team2Score],
                    details: []
                });
            });
            
            const team1GamesWon = gameResults.filter(g => g.result[0] > g.result[1]).length;
            const team2GamesWon = gameResults.filter(g => g.result[1] > g.result[0]).length;
            
            setResults.push({
                result: [team1GamesWon, team2GamesWon],
                details: gameResults
            });
        });
        
        const team1SetsWon = setResults.filter(s => s.result[0] > s.result[1]).length;
        const team2SetsWon = setResults.filter(s => s.result[1] > s.result[0]).length;
        
        resultData = {
            result: [team1SetsWon, team2SetsWon],
            details: setResults
        };
    }
    
    // Get CSRF token
    const csrfToken = document.querySelector('[name=csrfmiddlewaretoken]').value;
    
    // Get game ID from form action URL
    const gameId = window.location.pathname.split('/').filter(Boolean).pop();
    
    // Send results to server
    fetch(`/teams/game/${gameId}/save-result`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded',
            'X-CSRFToken': csrfToken
        },
        body: `result=${JSON.stringify(resultData)}`
    })
    .then(response => {
        if (response.ok) {
            window.location.reload();
        } else {
            console.error('Error saving results');
        }
    })
    .catch(error => {
        console.error('Error:', error);
    });
});