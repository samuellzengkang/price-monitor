const Charts = {
    dashboardChart: null,
    modalChart: null,

    renderDashboardTrend(products, pricesData) {
        const ctx = document.getElementById('dashboardTrendChart');
        if (!ctx) return;

        if (this.dashboardChart) {
            this.dashboardChart.destroy();
        }

        const datasets = products.slice(0, 5).map((product, index) => {
            const prices = pricesData.filter(p => p.product_id === product.id)
                .sort((a, b) => new Date(a.crawl_time) - new Date(b.crawl_time));
            return {
                label: product.product_name || product.product_id,
                data: prices.map(p => ({x: p.crawl_time, y: p.price})),
                borderColor: this.getColor(index),
                tension: 0.1,
                fill: false
            };
        });

        this.dashboardChart = new Chart(ctx, {
            type: 'line',
            data: {datasets},
            options: {
                responsive: true,
                scales: {
                    x: {type: 'time', time: {unit: 'day'}},
                    y: {title: {display: true, text: '价格'}}
                }
            }
        });
    },

    renderModalTrend(historyData) {
        const ctx = document.getElementById('modalTrendChart');
        if (!ctx) return;

        if (this.modalChart) {
            this.modalChart.destroy();
        }

        const sortedData = historyData.sort((a, b) => new Date(a.crawl_time) - new Date(b.crawl_time));

        this.modalChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: sortedData.map(h => h.crawl_time.slice(0, 10)),
                datasets: [{
                    label: '价格',
                    data: sortedData.map(h => h.price),
                    borderColor: '#2563eb',
                    tension: 0.1,
                    fill: false
                }]
            },
            options: {
                responsive: true,
                scales: {
                    y: {title: {display: true, text: '价格'}}
                }
            }
        });
    },

    getColor(index) {
        const colors = ['#2563eb', '#28a745', '#dc3545', '#ffc107', '#17a2b8'];
        return colors[index % colors.length];
    }
};
