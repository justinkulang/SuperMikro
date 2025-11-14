// Enhanced Dashboard Statistics
async function loadDashboardStats() {
    try {
        console.log('Loading dashboard stats...');
        const response = await fetch('/api/dashboard/stats');
        console.log('Response status:', response.status);
        const data = await response.json();
        console.log('Dashboard data:', data);
        
        if (data.success) {
            console.log('System info:', data.stats.system);
            updateDashboardUI(data.stats);
        } else {
            console.error('Dashboard stats failed:', data.error);
            showAlert('Failed to load dashboard stats: ' + (data.error || 'Unknown error'), 'danger');
        }
    } catch (error) {
        console.error('Error loading dashboard stats:', error);
        showAlert('Error loading dashboard: ' + error.message, 'danger');
    }
}

function updateDashboardUI(stats) {
    // Main Stats
    document.getElementById('totalUsers').textContent = stats.users.total || '-';
    document.getElementById('activeSessions').textContent = stats.sessions.active || '-';
    document.getElementById('newUsersToday').textContent = stats.users.new_today || '0';
    document.getElementById('revenueToday').textContent = formatCurrency(stats.revenue.today || 0);
    
    // Revenue Stats
    document.getElementById('revenueTodayDetail').textContent = formatCurrency(stats.revenue.today || 0);
    document.getElementById('revenueWeek').textContent = formatCurrency(stats.revenue.week || 0);
    document.getElementById('revenueMonth').textContent = formatCurrency(stats.revenue.month || 0);
    document.getElementById('revenueTotal').textContent = formatCurrency(stats.revenue.total || 0);
    
    // User Activity
    document.getElementById('activeUsers').textContent = stats.users.active || '-';
    document.getElementById('disabledUsers').textContent = stats.users.disabled || '-';
    document.getElementById('expiringUsers').textContent = stats.users.expiring_soon || '0';
    document.getElementById('totalVouchers').textContent = stats.users.total || '-';
    
    // Data Usage
    document.getElementById('totalDataUsed').textContent = formatBytes(stats.data.total_used || 0);
    document.getElementById('avgDataPerUser').textContent = formatBytes(stats.data.avg_per_user || 0);
    document.getElementById('dataUploadToday').textContent = formatBytes(stats.data.upload_today || 0);
    document.getElementById('dataDownloadToday').textContent = formatBytes(stats.data.download_today || 0);
    
    // System Info - Removed (panel hidden)
    // console.log('Updating system info:', stats.system);
    // document.getElementById('routerModel').textContent = stats.system.model || 'Unknown';
    // document.getElementById('systemUptime').textContent = formatUptime(stats.system.uptime || 0);
    // document.getElementById('cpuLoad').textContent = (stats.system.cpu_load || 0) + '%';
    // document.getElementById('memoryUsage').textContent = (stats.system.memory_usage || 0) + '%';
    
    // Recent Activity
    updateRecentActivity(stats.recent_activity || []);
}

function updateRecentActivity(activities) {
    const container = document.getElementById('recentActivity');
    
    if (!activities || activities.length === 0) {
        container.innerHTML = '<p style="color: var(--text-secondary); text-align: center; padding: 2rem;">No recent activity</p>';
        return;
    }
    
    let html = '<div style="display: flex; flex-direction: column; gap: 0.75rem;">';
    
    activities.forEach(activity => {
        const icon = getActivityIcon(activity.type);
        const color = getActivityColor(activity.type);
        
        html += `
            <div style="display: flex; align-items: center; padding: 0.75rem; background: var(--bg-primary); border-radius: var(--border-radius); border-left: 3px solid ${color};">
                <i class="${icon}" style="font-size: 1.5rem; color: ${color}; margin-right: 1rem; width: 30px; text-align: center;"></i>
                <div style="flex-grow: 1;">
                    <div style="font-weight: 500; color: var(--text-primary);">${activity.message}</div>
                    <div style="font-size: 0.85rem; color: var(--text-secondary); margin-top: 0.25rem;">
                        <i class="fas fa-clock"></i> ${formatTimeAgo(activity.timestamp)}
                    </div>
                </div>
            </div>
        `;
    });
    
    html += '</div>';
    container.innerHTML = html;
}

function getActivityIcon(type) {
    const icons = {
        'user_created': 'fas fa-user-plus',
        'user_deleted': 'fas fa-user-minus',
        'session_started': 'fas fa-wifi',
        'session_ended': 'fas fa-sign-out-alt',
        'voucher_generated': 'fas fa-ticket-alt',
        'revenue_recorded': 'fas fa-money-bill-wave',
        'user_disabled': 'fas fa-user-slash',
        'user_enabled': 'fas fa-user-check'
    };
    return icons[type] || 'fas fa-info-circle';
}

function getActivityColor(type) {
    const colors = {
        'user_created': 'var(--success-color)',
        'user_deleted': 'var(--danger-color)',
        'session_started': 'var(--info-color)',
        'session_ended': 'var(--secondary-color)',
        'voucher_generated': 'var(--primary-color)',
        'revenue_recorded': 'var(--success-color)',
        'user_disabled': 'var(--warning-color)',
        'user_enabled': 'var(--success-color)'
    };
    return colors[type] || 'var(--secondary-color)';
}

function formatCurrency(amount) {
    return '$' + parseFloat(amount).toFixed(2);
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatUptime(seconds) {
    if (!seconds) return '0d 0h';
    
    const days = Math.floor(seconds / 86400);
    const hours = Math.floor((seconds % 86400) / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    
    if (days > 0) {
        return `${days}d ${hours}h`;
    } else if (hours > 0) {
        return `${hours}h ${minutes}m`;
    } else {
        return `${minutes}m`;
    }
}

function formatTimeAgo(timestamp) {
    const now = new Date();
    const time = new Date(timestamp);
    const diff = Math.floor((now - time) / 1000); // seconds
    
    if (diff < 60) return 'Just now';
    if (diff < 3600) return Math.floor(diff / 60) + ' minutes ago';
    if (diff < 86400) return Math.floor(diff / 3600) + ' hours ago';
    if (diff < 604800) return Math.floor(diff / 86400) + ' days ago';
    return time.toLocaleDateString();
}

// Auto-refresh dashboard every 30 seconds
let dashboardRefreshInterval;

function startDashboardAutoRefresh() {
    // Clear any existing interval
    if (dashboardRefreshInterval) {
        clearInterval(dashboardRefreshInterval);
    }
    
    // Load stats immediately
    loadDashboardStats();
    
    // Set up auto-refresh every 30 seconds
    dashboardRefreshInterval = setInterval(loadDashboardStats, 30000);
}

function stopDashboardAutoRefresh() {
    if (dashboardRefreshInterval) {
        clearInterval(dashboardRefreshInterval);
        dashboardRefreshInterval = null;
    }
}

// Initialize when dashboard tab is shown
document.addEventListener('DOMContentLoaded', function() {
    // Start auto-refresh when on dashboard
    const dashboardTab = document.getElementById('dashboard');
    if (dashboardTab && dashboardTab.classList.contains('active')) {
        startDashboardAutoRefresh();
    }
});

// Helper function to show tabs (if not already defined)
function showTab(tabName) {
    // Hide all tabs
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Show selected tab
    const selectedTab = document.getElementById(tabName);
    if (selectedTab) {
        selectedTab.classList.add('active');
    }
    
    // Update navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.classList.remove('active');
    });
    const navLink = document.querySelector(`[data-tab="${tabName}"]`);
    if (navLink) {
        navLink.classList.add('active');
    }
    
    // Start/stop auto-refresh based on tab
    if (tabName === 'dashboard') {
        startDashboardAutoRefresh();
    } else {
        stopDashboardAutoRefresh();
    }
}
