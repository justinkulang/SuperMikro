from flask import Blueprint, jsonify, session
from app.services.mikrotik import get_mikrotik_service
from app.services.revenue import RevenueService
from datetime import datetime, timedelta
import logging

dashboard_bp = Blueprint('dashboard', __name__)
logger = logging.getLogger(__name__)

@dashboard_bp.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    """Get comprehensive dashboard statistics"""
    try:
        if 'mikrotik_host' not in session:
            return jsonify({'success': False, 'error': 'Not connected to Mikrotik'}), 401
        
        mikrotik = get_mikrotik_service()
        
        # Get user statistics
        users = mikrotik.get_all_users()
        active_users = [u for u in users if u.get('disabled') != 'true']
        disabled_users = [u for u in users if u.get('disabled') == 'true']
        
        # Get users created today
        today = datetime.now().date()
        new_today = 0
        for user in users:
            # Try to parse comment for date or use a timestamp if available
            # This is a simple implementation - you might want to track this in a database
            pass
        
        # Get active sessions
        sessions = mikrotik.get_active_sessions()
        
        # Get revenue statistics
        revenue_service = RevenueService()
        revenue_today = revenue_service.get_revenue_by_period('today')
        revenue_week = revenue_service.get_revenue_by_period('week')
        revenue_month = revenue_service.get_revenue_by_period('month')
        revenue_total = revenue_service.get_total_revenue()
        
        # Calculate data usage
        total_data_used = 0
        upload_today = 0
        download_today = 0
        
        for session_data in sessions:
            # Parse bytes from session data
            bytes_in = int(session_data.get('bytes-in', 0))
            bytes_out = int(session_data.get('bytes-out', 0))
            total_data_used += bytes_in + bytes_out
            upload_today += bytes_out
            download_today += bytes_in
        
        avg_data_per_user = total_data_used / len(users) if users else 0
        
        # Get system information
        system_resource = mikrotik.get_system_resources()
        
        # Get recent activity
        recent_activity = get_recent_activity(mikrotik, revenue_service)
        
        # Calculate expiring users (users with time limit expiring in next 24 hours)
        expiring_users = calculate_expiring_users(users)
        
        stats = {
            'users': {
                'total': len(users),
                'active': len(active_users),
                'disabled': len(disabled_users),
                'new_today': new_today,
                'expiring_soon': expiring_users
            },
            'sessions': {
                'active': len(sessions)
            },
            'revenue': {
                'today': revenue_today,
                'week': revenue_week,
                'month': revenue_month,
                'total': revenue_total
            },
            'data': {
                'total_used': total_data_used,
                'avg_per_user': avg_data_per_user,
                'upload_today': upload_today,
                'download_today': download_today
            },
            'system': {
                'model': system_resource.get('board-name', 'Unknown'),
                'uptime': parse_uptime(system_resource.get('uptime', '0s')),
                'cpu_load': system_resource.get('cpu-load', 0),
                'memory_usage': calculate_memory_percentage(system_resource)
            },
            'recent_activity': recent_activity
        }
        
        return jsonify({'success': True, 'stats': stats})
        
    except Exception as e:
        logger.error(f"Error getting dashboard stats: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

def get_recent_activity(mikrotik, revenue_service, limit=10):
    """Get recent activity from various sources"""
    activities = []
    
    try:
        # Get recent revenue records
        recent_revenues = revenue_service.get_recent_records(limit=5)
        for record in recent_revenues:
            activities.append({
                'type': 'revenue_recorded',
                'message': f"Revenue recorded: ${record['amount']} for {record['username']}",
                'timestamp': record['timestamp']
            })
        
        # Get recent sessions (last 5)
        sessions = mikrotik.get_active_sessions()
        for session in sessions[:5]:
            activities.append({
                'type': 'session_started',
                'message': f"User {session.get('user', 'Unknown')} connected",
                'timestamp': datetime.now().isoformat()
            })
        
        # Sort by timestamp and limit
        activities.sort(key=lambda x: x['timestamp'], reverse=True)
        return activities[:limit]
        
    except Exception as e:
        logger.error(f"Error getting recent activity: {str(e)}")
        return []

def calculate_expiring_users(users):
    """Calculate number of users expiring in next 24 hours"""
    # This is a simplified version - you'd need to parse uptime-limit
    # and compare with current uptime to determine expiring users
    expiring = 0
    for user in users:
        uptime_limit = user.get('uptime-limit', '')
        if uptime_limit and uptime_limit != '0s':
            # Parse and check if expiring soon
            # This would need proper time parsing logic
            pass
    return expiring

def parse_uptime(uptime_str):
    """Parse Mikrotik uptime string to seconds"""
    try:
        # Format: "1w2d3h4m5s"
        seconds = 0
        current_num = ''
        
        for char in uptime_str:
            if char.isdigit():
                current_num += char
            elif char in ['w', 'd', 'h', 'm', 's']:
                if current_num:
                    num = int(current_num)
                    if char == 'w':
                        seconds += num * 604800
                    elif char == 'd':
                        seconds += num * 86400
                    elif char == 'h':
                        seconds += num * 3600
                    elif char == 'm':
                        seconds += num * 60
                    elif char == 's':
                        seconds += num
                    current_num = ''
        
        return seconds
    except:
        return 0

def calculate_memory_percentage(system_resource):
    """Calculate memory usage percentage"""
    try:
        total_memory = int(system_resource.get('total-memory', 0))
        free_memory = int(system_resource.get('free-memory', 0))
        
        if total_memory > 0:
            used_memory = total_memory - free_memory
            percentage = (used_memory / total_memory) * 100
            return round(percentage, 1)
        return 0
    except:
        return 0
