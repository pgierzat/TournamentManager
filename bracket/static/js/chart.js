/**
 * Tworzy wykres semi-donut w określonym kontenerze na podstawie danych z atrybutów DOM
 * @param {string} containerId - ID elementu HTML gdzie ma być wstawiony wykres
 * @param {Object} options - Opcjonalne ustawienia wykresu
 */
function createSemiDonutChart(containerId, options = {}) {
    if (typeof Chart === 'undefined') {
        console.error('Chart.js nie jest załadowany. Dodaj: <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>');
        return;
    }

    const defaultOptions = {
        width: 400,
        height: 200,
        showLegend: true,
        showLabels: true,
        animationDuration: 1000,
        cutout: '50%',
        title: null
    };

    const config = { ...defaultOptions, ...options };
    const container = document.getElementById(containerId);
    if (!container) {
        console.error(`Kontener o ID "${containerId}" nie został znaleziony`);
        return;
    }

    if (!container.dataset.chartData) {
        console.error(`Kontener o ID "${containerId}" nie ma atrybutu data-chart-data`);
        return;
    }
    console.log(container.dataset.chartData)
    let data;
    try {
        data = JSON.parse(container.dataset.chartData);
    } catch (error) {
        console.error('Błąd parsowania danych z atrybutu data-chart-data:', error);
        container.innerHTML = `<div style="text-align: center; padding: 50px; color: red;">Błędne dane w atrybucie data-chart-data</div>`;
        return;
    }
    data = assignColors(data);

    if (!Array.isArray(data) || data.length === 0) {
        console.error('Dane muszą być niepustą tablicą obiektów');
        container.innerHTML = `<div style="text-align: center; padding: 50px;">Brak danych do wyświetlenia</div>`;
        return;
    }

    const isValidData = data.every(item =>
        item.hasOwnProperty('label') &&
        item.hasOwnProperty('value') &&
        typeof item.label === 'string' &&
        typeof item.value === 'number'
    );

    if (!isValidData) {
        console.error('Każdy obiekt musi mieć pola: label (string), value (number), color (string)');
        container.innerHTML = `<div style="text-align: center; padding: 50px; color: red;">Nieprawidłowa struktura danych</div>`;
        return;
    }

    if (container.dataset.chartTitle) config.title = container.dataset.chartTitle;
    if (container.dataset.chartWidth) config.width = parseInt(container.dataset.chartWidth);
    if (container.dataset.chartHeight) config.height = parseInt(container.dataset.chartHeight);
    if (container.dataset.showLegend) config.showLegend = container.dataset.showLegend === 'true';
    if (container.dataset.cutout) config.cutout = container.dataset.cutout;

    container.innerHTML = '';

    const canvas = document.createElement('canvas');
    canvas.width = config.width;
    canvas.height = config.height;
    container.appendChild(canvas);

    const chartData = {
        labels: data.map(item => item.label),
        datasets: [{
            data: data.map(item => item.value),
            backgroundColor: data.map(item => item.color),
            borderWidth: 2,
            borderColor: '#ffffff',
            hoverBorderWidth: 3
        }]
    };

    const chartConfig = {
        type: 'doughnut',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            circumference: 180, // lub Math.PI (ale Chart.js 4.x pozwala oba)
            rotation: -90,      // lub Math.PI
            cutout: config.cutout,
            animation: {
                duration: config.animationDuration
            },
            plugins: {
                legend: {
                    display: config.showLegend,
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        usePointStyle: true,
                        font: {
                            size: 12
                        }
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.raw;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${value} (${percentage}%)`;
                        }
                    }
                },
                title: {
                    display: !!config.title,
                    text: config.title,
                    font: {
                        size: 16,
                        weight: 'bold'
                    },
                    padding: {
                        bottom: 20
                    }
                }
            },
            layout: {
                padding: {
                    bottom: 20
                }
            }
        }
    };

    new Chart(canvas.getContext('2d'), chartConfig);
}

function createColumnChart(containerId, options = {}) {
    if (typeof Chart === 'undefined') {
        console.error('Chart.js nie jest załadowany. Dodaj: <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>');
        return;
    }

    const defaultOptions = {
        width: 400,
        height: 220,
        showLegend: false,
        animationDuration: 1000,
        title: null
    };

    const config = { ...defaultOptions, ...options };
    const container = document.getElementById(containerId);
    if (!container) {
        console.error(`Kontener o ID "${containerId}" nie został znaleziony`);
        return;
    }

    if (!container.dataset.chartData) {
        console.error(`Kontener o ID "${containerId}" nie ma atrybutu data-chart-data`);
        return;
    }
    let data;
    try {
        data = JSON.parse(container.dataset.chartData);
    } catch (error) {
        console.error('Błąd parsowania danych z atrybutu data-chart-data:', error);
        container.innerHTML = `<div style="text-align: center; padding: 50px; color: red;">Błędne dane w atrybucie data-chart-data</div>`;
        return;
    }
    data = assignColors(data);

    if (!Array.isArray(data) || data.length === 0) {
        console.error('Dane muszą być niepustą tablicą obiektów');
        container.innerHTML = `<div style="text-align: center; padding: 50px;">Brak danych do wyświetlenia</div>`;
        return;
    }

    const isValidData = data.every(item =>
        item.hasOwnProperty('label') &&
        item.hasOwnProperty('value') &&
        typeof item.label === 'string' &&
        typeof item.value === 'number'
    );

    if (!isValidData) {
        console.error('Każdy obiekt musi mieć pola: label (string), value (number), color (string)');
        container.innerHTML = `<div style="text-align: center; padding: 50px; color: red;">Nieprawidłowa struktura danych</div>`;
        return;
    }

    if (container.dataset.chartTitle) config.title = container.dataset.chartTitle;
    if (container.dataset.chartWidth) config.width = parseInt(container.dataset.chartWidth);
    if (container.dataset.chartHeight) config.height = parseInt(container.dataset.chartHeight);

    container.innerHTML = '';
    const canvas = document.createElement('canvas');
    canvas.width = config.width;
    canvas.height = config.height;
    container.appendChild(canvas);

    const chartData = {
        labels: data.map(item => item.label),
        datasets: [{
            data: data.map(item => item.value),
            backgroundColor: data.map(item => item.color),
            borderWidth: 1,
            borderColor: '#ffffff',
            hoverBorderWidth: 2
        }]
    };

    const chartConfig = {
        type: 'bar',
        data: chartData,
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: {
                duration: config.animationDuration
            },
            plugins: {
                legend: {
                    display: config.showLegend
                },
                title: {
                    display: !!config.title,
                    text: config.title,
                    font: {
                        size: 16,
                        weight: 'bold'
                    },
                    padding: {
                        bottom: 20
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.raw;
                            return `${label}: ${value}`;
                        }
                    }
                }
            },
            layout: {
                padding: {
                    bottom: 20
                }
            },
            scales: {
                x: {
                    beginAtZero: true,
                    grid: { display: false }
                },
                y: {
                    beginAtZero: true,
                    grid: { display: true }
                }
            }
        }
    };

    new Chart(canvas.getContext('2d'), chartConfig);
}

// ...reszta bez zmian (inicjalizacje, helpery, eventy DOM, getRandomColor, assignColors, itd.)


// Pomocnicza funkcja do automatycznego tworzenia wszystkich wykresów na stronie
function initAllSemiDonutCharts() {
    const containers = document.querySelectorAll('[data-chart-type="semi-donut"]');
    console.log(containers)
    containers.forEach(container => {
        console.log(container.id)
        if (container.id) {
            createSemiDonutChart(container.id);
        } else {
            console.warn('Kontener z data-chart-data nie ma ID:', container);
        }
    });
}

function initAllColumnCharts() {
    const containers = document.querySelectorAll('[data-chart-type="column"]');
    containers.forEach(container => {
        if (container.id) {
            createColumnChart(container.id);
        } else {
            console.warn('Kontener z data-chart-type="column" nie ma ID:', container);
        }
    });
}

document.addEventListener('DOMContentLoaded', function() {
    initAllSemiDonutCharts();
    initAllColumnCharts();
});

// Funkcja do generowania losowych kolorów
const MAIN_COLORS = [
    '#007bff', // blue
    '#fd7e14', // orange
    '#e83e8c', // pink
    '#28a745', // green
    '#ffc107', // yellow
    '#dc3545', // red
    '#20c997', // teal
    '#6610f2', // purple
    '#6f42c1', // indigo
    '#17a2b8' // cyan
];

function assignColors(data) {
    let colorIndex = 0;
    return data.map(item => {
        if (!item.color) {
            const color = MAIN_COLORS[colorIndex % MAIN_COLORS.length];
            colorIndex++;
            return { ...item, color };
        }
        return item;
    });
}

// Przykład użycia:
/*
const sampleData = [
    { label: 'Sprzedaż', value: 300, color: '#FF6384' },
    { label: 'Marketing', value: 150, color: '#36A2EB' },
    { label: 'Rozwój', value: 200, color: '#FFCE56' },
    { label: 'Support', value: 100, color: '#4BC0C0' }
];

createSemiDonutChart('chart-container', sampleData, {
    title: 'Podział budżetu',
    width: 500,
    height: 250,
    showLegend: true
});
*/