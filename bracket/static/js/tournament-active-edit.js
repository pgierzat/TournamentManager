function updateTournamentDisplay() {
    console.log(tournamentStatus)
    if (tournamentStatus === "completed" || tournamentStatus === "ongoing") {
        console.log("active")
        document.querySelectorAll('[data-hide-active="true"]').forEach(el => {
            console.log(el);
            el.classList.add('d-none');
            console.log(el.classList);
        });
    } else {
        document.querySelectorAll('[data-hide-active="true"]').forEach(el => {
            el.classList.remove('d-none');
        });
    }
}

console.log("External script loaded. Status:", window.tournamentStatus || "undefined");

updateTournamentDisplay();