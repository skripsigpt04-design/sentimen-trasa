function renderChart(pos, neg) {
    const ctx = document.getElementById('chartSentimen');

    // Hancurkan chart lama kalau ada (biar tidak dobel)
    if (window.myChart) {
        window.myChart.destroy();
    }

    window.myChart = new Chart(ctx, {
        type: 'pie',
        data: {
            labels: ['Positif', 'Negatif'],
            datasets: [{
                data: [pos, neg],
                borderWidth: 1
            }]
        },
        options: {
            responsive: true
        }
    });
}