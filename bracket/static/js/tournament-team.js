document.addEventListener('DOMContentLoaded', function() {
    const containers = document.querySelectorAll('.player-container');
    const players = document.querySelectorAll('.player-item');
    const saveButton = document.getElementById('save-composition');

    // Initialize drag events for players
    players.forEach(player => {
        player.addEventListener('dragstart', handleDragStart);
        player.addEventListener('dragend', handleDragEnd);
    });

    // Initialize drop zones
    containers.forEach(container => {
        container.addEventListener('dragover', handleDragOver);
        container.addEventListener('dragleave', handleDragLeave);
        container.addEventListener('drop', handleDrop);
    });

    function handleDragStart(e) {
        e.target.classList.add('dragging');
        e.dataTransfer.setData('text/plain', e.target.dataset.playerId);
    }

    function handleDragEnd(e) {
        e.target.classList.remove('dragging');
    }

    function handleDragOver(e) {
        e.preventDefault();
        const container = e.currentTarget;
        const maxPlayers = container.dataset.maxPlayers;
        const draggingElement = document.querySelector('.dragging');
        const sourceContainer = draggingElement ? draggingElement.parentElement : null;

        if (maxPlayers == null || container.children.length < maxPlayers || sourceContainer === container) {
            e.currentTarget.classList.add('dragover-available');
        } else {
            e.currentTarget.classList.add('dragover-full');
        }
    }

    function handleDragLeave(e) {
        e.currentTarget.classList.remove('dragover-available', 'dragover-full');
    }

    function handleDrop(e) {
        e.preventDefault();
        const container = e.currentTarget;
        container.classList.remove('dragover-available', 'dragover-full');

        const playerId = e.dataTransfer.getData('text/plain');
        const playerElement = document.querySelector(`[data-player-id="${playerId}"]`);
        
        const maxPlayers = container.dataset.maxPlayers;
        const sourceContainer = playerElement.parentElement;
        
        if (maxPlayers && container.children.length >= maxPlayers && sourceContainer !== container) {
            const card = container.closest('.card');
            const footer = card.querySelector('.card-footer');
            footer.classList.add("show")
            setTimeout(() => {
                footer.classList.remove("show");
            }, 1000);
            return;
        }


        // Move player to new container
        container.appendChild(playerElement);
    }

    // Save composition
    saveButton.addEventListener('click', function() {
        const composition = {
            starting: getPlayerIds('starting'),
            bench: getPlayerIds('bench'),
            out: getPlayerIds('out')
        };

        // Get team and tournament IDs from URL
        const pathParts = window.location.pathname.split('/');
        const teamId = pathParts[pathParts.indexOf('team') + 1];
        const tournamentId = pathParts[pathParts.indexOf('tournament') + 1];

        fetch(`/player/team/${teamId}/tournament/${tournamentId}/composition/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
            },
            body: JSON.stringify(composition)
        })
        .then(response => {
            if (response.ok) {
                alert('Composition saved successfully!');
            } else {
                alert('Failed to save composition');
            }
        })
        .catch(error => {
            console.error('Error:', error);
            alert('Failed to save composition');
        });
    });

    function getPlayerIds(containerId) {
        const container = document.querySelector(`[data-container="${containerId}"]`);
        return Array.from(container.children).map(player => player.dataset.playerId);
    }
});