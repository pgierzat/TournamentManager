const STAT_EMOJIS = {
    'goals': '⚽',
    'assists': '👟',
    'saves': '🧤',
    'kills': '💀',
    'deaths': '☠️',
    'score': '🎯',
    'aces': '☄️',
    'blocks': '🧱',
    'attacks': '🏐',
    'points': '📊'
};

function getStatEmoji(statName) {
    return STAT_EMOJIS[statName.toLowerCase()] || '📊';
}

document.addEventListener('DOMContentLoaded', function() {
    const modal = document.getElementById('statsModal');
    const modalTitle = modal.querySelector('.modal-title');
    const playerIdInput = document.getElementById('playerStatsId');
    const gameId = modal.dataset.gameId;

    // Initialize player buttons
    document.querySelectorAll('.player-stats-btn').forEach(button => {
        button.addEventListener('click', function(event) {
            // Fix: detect if the click was on a stat-display and bail early
            if (event.target.closest('.stat-display')) {
                // Prevent the modal from being triggered
                return;
            }

            const playerId = this.dataset.playerId;
            const playerName = this.dataset.playerName;
            modalTitle.textContent = `Statistics for ${playerName}`;
            playerIdInput.value = playerId;
        });
    });

    // Initialize stat displays
    document.querySelectorAll('.stat-display').forEach(statDisplay => {
        // Add styling
        statDisplay.style.cursor = 'pointer';
        
        // Format with emoji
        const statName = statDisplay.dataset.statName;
        const emoji = getStatEmoji(statName);
        let value = Number(statDisplay.textContent);
        value = Number.isInteger(value) ? parseInt(value).toString() : value;
        statDisplay.textContent = `${emoji} ${value}`;

        // Add tooltip
        new bootstrap.Tooltip(statDisplay, {
            title: statName.toUpperCase(),
            placement: 'top',
            trigger: 'hover'
        });

        // Add delete functionality
        statDisplay.addEventListener('click', function(event) {
            // This prevents .player-stats-btn from reacting
            event.stopPropagation();
            event.preventDefault();

            const statId = this.dataset.statId;
            if (!statId) {
                console.error('No stat ID found');
                return;
            }

            if (confirm('Are you sure you want to delete this statistic?')) {
                fetch(`/teams/game/${gameId}/statistic/${statId}/`, {
                    method: 'DELETE',
                    headers: {
                        'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
                    }
                })
                .then(response => {
                    if (response.ok) {
                        this.remove();
                    } else {
                        alert('Failed to delete statistic');
                    }
                })
                .catch(error => {
                    console.error('Error:', error);
                    alert('Failed to delete statistic');
                });
            }
        });
    });

    // Handle statistics form submission
    document.getElementById('saveStats').addEventListener('click', function() {
        const form = document.getElementById('statsForm');
        const formData = new FormData(form);
        
        fetch(`/teams/game/${gameId}/statistic/`, {
            method: 'POST',
            body: formData,
            headers: {
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
            }
        })
        .then(response => {
            if (response.ok) {
                const modalInstance = bootstrap.Modal.getInstance(modal);
                modalInstance.hide();
                form.reset();
                // Reload page to show new stat
                window.location.reload();
            } else {
                alert('Failed to save statistics');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Failed to save statistics');
        });
    });
});