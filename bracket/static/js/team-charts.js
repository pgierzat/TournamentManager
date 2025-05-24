const centerTextPlugin = {
    id: 'centerText',
    beforeDraw(chart, args, pluginOptions) {
        if (!pluginOptions.display || !pluginOptions.text) return;

        const { width, height, ctx } = chart;
        ctx.save();

        const fontSize = Math.min(width, height) / 8;
        ctx.font = `${fontSize}px sans-serif`;
        ctx.textBaseline = 'top';
        ctx.textAlign = 'center';

        const centerX = width / 2;
        const centerY = height / 1.8;

        ctx.fillStyle = pluginOptions.color || '#000';
        ctx.fillText(pluginOptions.text, centerX, centerY);
        ctx.restore();
    }
};

function createWinRateChart(containerId, { wins, losses }) {
    const total = wins + losses;
    const winRate = total === 0 ? 0 : Math.round((wins / total) * 100);
    const isFullDoughnut = wins === total || losses === total ? 1 : 0;

    const ctx = document.getElementById(containerId).getContext('2d');
    return new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Wins', 'Losses'],
            datasets: [{
                data: [wins, losses],
                backgroundColor: ['#28a745', '#dc3545'],
                borderWidth: isFullDoughnut ? 0: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                },
                title: {
                    display: true,
                    text: 'Win Rate'
                },
                centerText: {
                    display: true,
                    text: `${winRate}%`
                }
            }
        },
        plugins: [centerTextPlugin]
    });
}

function createSecondaryChart(containerId, config, stats) {
    if (!config || !stats) return null;

    const values = [stats.first_depth_points_won || 0, stats.first_depth_points_lost || 0];
    if (values.every(v => v === 0)) return null;

    const total = values.reduce((a, b) => a + b, 0);
    const success = values[0]
    const successRate = total === 0 ? 0 : Math.round((success / total) * 100);
    const isFullDoughnut = values[0] === total || values[1] === total ? 1 : 0;

    const ctx = document.getElementById(containerId).getContext('2d');
    return new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: [config.labels.first_depth_points_won, config.labels.first_depth_points_lost],
            datasets: [{
                data: values,
                backgroundColor: config.colors,
                borderWidth: isFullDoughnut ? 0: 1
            }]
        },
        options: {
            responsive: true,
            plugins: {
                legend: {
                    position: 'bottom'
                },
                title: {
                    display: true,
                    text: config.title
                },
                centerText: {
                    display: true,
                    text: `${successRate}%`
                }
            }
        },
        plugins: [centerTextPlugin]
    });
}

function updateStatLabels(discipline) {
    const config = DISCIPLINE_STATS_CONFIG[discipline.toLowerCase()];
    if (!config || !config.labels) return;

    const pane = document.querySelector(`.tab-pane#${discipline.toLowerCase()}`);
    if (pane) {
        pane.querySelectorAll('.stat-label').forEach(label => {
            const statKey = label.dataset.stat;
            if (config.labels[statKey]) {
                label.textContent = config.labels[statKey];
            }
        });
    }
}

document.addEventListener('DOMContentLoaded', function() {
    // Initialize total stats charts
    const totalStats = JSON.parse(document.getElementById('totalStats').textContent);
    createWinRateChart('totalWinRateChart', totalStats);

    // Initialize discipline-specific charts and labels
    document.querySelectorAll('[id^="disciplineStats-"]').forEach(element => {
        const stats = JSON.parse(element.textContent);
        const discipline = element.dataset.discipline;
        const config = DISCIPLINE_STATS_CONFIG[discipline.toLowerCase()];

        // Update labels for this discipline's tab
        updateStatLabels(discipline);

        // Create charts
        createWinRateChart(`${discipline}WinRateChart`, stats);
        if (config) {
            createSecondaryChart(`${discipline}SecondaryChart`, config, stats);
        }
    });

    // Update labels when changing tabs
    document.querySelectorAll('[data-bs-toggle="tab"]').forEach(tab => {
        tab.addEventListener('shown.bs.tab', function(e) {
            const discipline = e.target.getAttribute('href').substring(1);
            updateStatLabels(discipline);
        });
    });
});