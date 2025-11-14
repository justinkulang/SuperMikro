// Advanced Analytics with Chart.js
let revenueChart = null;
let userGrowthChart = null;
let profileDistributionChart = null;
let peakHoursChart = null;

// Load analytics data
async function loadAnalytics() {
    try {
        const response = await fetch('/api/analytics/data');
        const data = await response.json();
        
        if (data.success) {
            updateAnalyticsUI(data.analytics);
            renderCharts(data.analytics);
        }
    } catch (error) {
        console.error('Error loading analytics:', error);
    }
}

function updateAnalyticsUI(analytics) {
    // Update key metrics
    document.getElementById('totalRevenue').textContent = formatCurrency(analytics.revenue.total);
    document.getElementById('avgRevenuePerDay').textContent = formatCurrency(analytics.revenue.avg_per_day);
    document.getElementById('bestSellingProfile').textContent = analytics.profiles.best_selling.name;
    document.getElementById('totalSessions').textContent = analytics.sessions.total;
    document.getElementById('avgSessionDuration').textContent = formatDuration(analytics.sessions.avg_duration);
    document.getElementById('peakHour').textContent = analytics.sessions.peak_hour;
    document.getElementById('userGrowthRate').textContent = analytics.users.growth_rate + '%';
    document.getElementById('retentionRate').textContent = analytics.users.retention_rate + '%';
}

function renderCharts(analytics) {
    renderRevenueChart(analytics.revenue.trend);
    renderUserGrowthChart(analytics.users.growth);
    renderProfileDistributionChart(analytics.profiles.distribution);
    renderPeakHoursChart(analytics.sessions.hourly);
}

// Revenue Trend Chart
function renderRevenueChart(trendData) {
    const ctx = document.getElementById('revenueChart');
    if (!ctx) return;
    
    // Destroy existing chart
    if (revenueChart) {
        revenueChart.destroy();
    }
    
    revenueChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: trendData.map(d => d.date),
            datasets: [{
                label: 'Revenue',
                data: trendData.map(d => d.amount),
                borderColor: 'rgb(13, 110, 253)',
                backgroundColor: 'rgba(13, 110, 253, 0.1)',
                tension: 0.4,
                fill: true
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                title: {
                    display: true,
                    text: 'Revenue Trend (Last 30 Days)'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return 'Revenue: $' + context.parsed.y.toFixed(2);
                        }
                    }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            return '$' + value;
                        }
                    }
                }
            }
        }
    });
}

// User Growth Chart
function renderUserGrowthChart(growthData) {
    const ctx = document.getElementById('userGrowthChart');
    if (!ctx) return;
    
    if (userGrowthChart) {
        userGrowthChart.destroy();
    }
    
    userGrowthChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: growthData.map(d => d.date),
            datasets: [{
                label: 'New Users',
                data: growthData.map(d => d.count),
                backgroundColor: 'rgba(25, 135, 84, 0.8)',
                borderColor: 'rgb(25, 135, 84)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                title: {
                    display: true,
                    text: 'User Growth (Last 30 Days)'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

// Profile Distribution Chart
function renderProfileDistributionChart(distributionData) {
    const ctx = document.getElementById('profileDistributionChart');
    if (!ctx) return;
    
    if (profileDistributionChart) {
        profileDistributionChart.destroy();
    }
    
    const colors = [
        'rgba(13, 110, 253, 0.8)',
        'rgba(25, 135, 84, 0.8)',
        'rgba(255, 193, 7, 0.8)',
        'rgba(220, 53, 69, 0.8)',
        'rgba(13, 202, 240, 0.8)',
        'rgba(108, 117, 125, 0.8)'
    ];
    
    profileDistributionChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: distributionData.map(d => d.profile),
            datasets: [{
                data: distributionData.map(d => d.count),
                backgroundColor: colors,
                borderColor: colors.map(c => c.replace('0.8', '1')),
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'right'
                },
                title: {
                    display: true,
                    text: 'Users by Profile'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return label + ': ' + value + ' (' + percentage + '%)';
                        }
                    }
                }
            }
        }
    });
}

// Peak Hours Chart
function renderPeakHoursChart(hourlyData) {
    const ctx = document.getElementById('peakHoursChart');
    if (!ctx) return;
    
    if (peakHoursChart) {
        peakHoursChart.destroy();
    }
    
    peakHoursChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: hourlyData.map(d => d.hour + ':00'),
            datasets: [{
                label: 'Sessions',
                data: hourlyData.map(d => d.count),
                backgroundColor: 'rgba(13, 202, 240, 0.8)',
                borderColor: 'rgb(13, 202, 240)',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                title: {
                    display: true,
                    text: 'Peak Usage Hours'
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        stepSize: 1
                    }
                }
            }
        }
    });
}

// Export chart as image
function exportChart(chartId, filename) {
    const canvas = document.getElementById(chartId);
    if (!canvas) return;
    
    const url = canvas.toDataURL('image/png');
    const link = document.createElement('a');
    link.download = filename + '.png';
    link.href = url;
    link.click();
}

// Export analytics data as CSV
async function exportAnalyticsCSV() {
    try {
        const response = await fetch('/api/analytics/export/csv');
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = 'analytics_' + new Date().toISOString().split('T')[0] + '.csv';
        link.click();
        window.URL.revokeObjectURL(url);
    } catch (error) {
        console.error('Error exporting CSV:', error);
    }
}

// Print analytics report
function printAnalyticsReport() {
    window.print();
}

// Date range filter
function filterByDateRange() {
    const startDate = document.getElementById('startDate').value;
    const endDate = document.getElementById('endDate').value;
    
    if (startDate && endDate) {
        loadAnalytics(`?start=${startDate}&end=${endDate}`);
    }
}

// Comparison mode
function comparePerio() {
    const period1 = document.getElementById('period1').value;
    const period2 = document.getElementById('period2').value;
    
    // Load comparison data
    fetch(`/api/analytics/compare?period1=${period1}&period2=${period2}`)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                displayComparison(data.comparison);
            }
        });
}

function displayComparison(comparison) {
    const container = document.getElementById('comparisonResults');
    
    let html = '<div class="comparison-grid">';
    
    // Revenue comparison
    html += `
        <div class="comparison-card">
            <h4>Revenue</h4>
            <div class="comparison-values">
                <div>
                    <span class="period-label">Period 1:</span>
                    <span class="value">${formatCurrency(comparison.revenue.period1)}</span>
                </div>
                <div>
                    <span class="period-label">Period 2:</span>
                    <span class="value">${formatCurrency(comparison.revenue.period2)}</span>
                </div>
                <div class="change ${comparison.revenue.change >= 0 ? 'positive' : 'negative'}">
                    <i class="fas fa-arrow-${comparison.revenue.change >= 0 ? 'up' : 'down'}"></i>
                    ${Math.abs(comparison.revenue.change).toFixed(1)}%
                </div>
            </div>
        </div>
    `;
    
    // Users comparison
    html += `
        <div class="comparison-card">
            <h4>New Users</h4>
            <div class="comparison-values">
                <div>
                    <span class="period-label">Period 1:</span>
                    <span class="value">${comparison.users.period1}</span>
                </div>
                <div>
                    <span class="period-label">Period 2:</span>
                    <span class="value">${comparison.users.period2}</span>
                </div>
                <div class="change ${comparison.users.change >= 0 ? 'positive' : 'negative'}">
                    <i class="fas fa-arrow-${comparison.users.change >= 0 ? 'up' : 'down'}"></i>
                    ${Math.abs(comparison.users.change).toFixed(1)}%
                </div>
            </div>
        </div>
    `;
    
    html += '</div>';
    container.innerHTML = html;
}

// Helper functions
function formatCurrency(amount) {
    return '$' + parseFloat(amount).toFixed(2);
}

function formatDuration(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    return `${hours}h ${minutes}m`;
}

// Initialize analytics when tab is shown
document.addEventListener('DOMContentLoaded', function() {
    const analyticsTab = document.getElementById('analytics');
    if (analyticsTab && analyticsTab.classList.contains('active')) {
        loadAnalytics();
    }
});

// Reload analytics when switching to analytics tab
function onAnalyticsTabShow() {
    loadAnalytics();
}
