"""
Analytics Routes
API endpoints for advanced analytics
"""

from flask import Blueprint, jsonify, request, Response
from app.services.analytics import AnalyticsService
from app.services.revenue import RevenueService
import logging

analytics_bp = Blueprint('analytics', __name__)
logger = logging.getLogger(__name__)

# Initialize services
revenue_service = RevenueService()
analytics_service = AnalyticsService(revenue_service)

@analytics_bp.route('/api/analytics/data', methods=['GET'])
def get_analytics_data():
    """Get comprehensive analytics data"""
    try:
        start_date = request.args.get('start')
        end_date = request.args.get('end')
        
        analytics = analytics_service.get_comprehensive_analytics(start_date, end_date)
        
        return jsonify({
            'success': True,
            'analytics': analytics
        })
        
    except Exception as e:
        logger.error(f"Error getting analytics data: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@analytics_bp.route('/api/analytics/compare', methods=['GET'])
def compare_periods():
    """Compare two time periods"""
    try:
        period1 = request.args.get('period1', 'this_week')
        period2 = request.args.get('period2', 'last_week')
        
        comparison = analytics_service.compare_periods(period1, period2)
        
        return jsonify({
            'success': True,
            'comparison': comparison
        })
        
    except Exception as e:
        logger.error(f"Error comparing periods: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@analytics_bp.route('/api/analytics/export/csv', methods=['GET'])
def export_csv():
    """Export analytics data as CSV"""
    try:
        csv_data = analytics_service.export_to_csv()
        
        return Response(
            csv_data,
            mimetype='text/csv',
            headers={
                'Content-Disposition': 'attachment; filename=analytics.csv'
            }
        )
        
    except Exception as e:
        logger.error(f"Error exporting CSV: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@analytics_bp.route('/api/analytics/insights', methods=['GET'])
def get_insights():
    """Get actionable insights"""
    try:
        analytics = analytics_service.get_comprehensive_analytics()
        insights = analytics.get('insights', [])
        
        return jsonify({
            'success': True,
            'insights': insights
        })
        
    except Exception as e:
        logger.error(f"Error getting insights: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
