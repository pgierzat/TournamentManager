function updateTournamentDisplay() {
    console.log(tournamentStatus)
    if (tournamentStatus === "completed" || tournamentStatus === "ongoing") {
        console.log("active")
        document.querySelectorAll('[data-hide-active="true"]').forEach(el => {
            el.hidden = true;
            console.log(el)
        });
    } else {
        document.querySelectorAll('[data-hide-active="true"]').forEach(el => {
            el.classList.remove('hidden');
        });
    }
}

console.log("External script loaded. Status:", window.tournamentStatus || "undefined");

updateTournamentDisplay();