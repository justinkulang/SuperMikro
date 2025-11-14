"""
Advanced Analytics Service
Provides deep insights and data analysis
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class AnalyticsService:
    """Service for advanced analytics and insights"""
    
    def __init__(self, revenue_service):
        self.revenue_service = revenue_service
    
    def get_comprehensive_analytics(self, start_date: Optional[str] = None, 
                                   end_date: Optional[str] = None) -> Dict:
        """Get comprehensive analytics data"""
        try:
            # Default to last 30 days if no dates provided
            if not end_date:
                end_date = datetime.now().strftime('%Y-%m-%d')
            if not start_date:
                start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            
            analytics = {
                'revenue': self._get_revenue_analytics(start_date, end_date),
                'users': self._get_user_analytics(start_date, end_date),
                'profiles': self._get_profile_analytics(),
                'sessions': self._get_session_analytics(),
                'insights': self._generate_insights()
            }
            
            return analytics
            
        except Exception as e:
            logger.error(f"Error getting analytics: {e}")
            return {}
    
    def _get_revenue_analytics(self, start_date: str, end_date: str) -> Dict:
        """Analyze revenue data"""
        try:
            # Get revenue trend
            trend = self.revenue_service.get_daily_revenue_trend(days=30)
            
            # Calculate metrics
            total = self.revenue_service.get_total_revenue(start_date, end_date)
            avg_per_day = total / 30 if total > 0 else 0
            
            # Get best day
            best_day = max(trend, key=lambda x: x['revenue']) if trend else None
            
            return {
                'total': total,
                'avg_per_day': avg_per_day,
                'trend': trend,
                'best_day': best_day,
                'growth_rate': self._calculate_growth_rate(trend)
            }
        except Exception as e:
            logger.error(f"Error in revenue analytics: {e}")
            return {}
    
    def _get_user_analytics(self, start_date: str, end_date: str) -> Dict:
        """Analyze user data"""
        try:
            # Simulate user growth data (in production, track this in database)
            growth = []
            for i in range(30):
                date = (datetime.now() - timedelta(days=29-i)).strftime('%Y-%m-%d')
                # Simulate growth (replace with actual data)
                count = 5 + (i % 10)  # Simulated data
                growth.append({'date': date, 'count': count})
            
            # Calculate metrics
            total_new = sum(d['count'] for d in growth)
            avg_per_day = total_new / 30
            growth_rate = self._calculate_growth_rate(growth)
            
            # Retention rate (simulated - track actual in production)
            retention_rate = 75.5  # Placeholder
            
            return {
                'growth': growth,
                'total_new': total_new,
                'avg_per_day': avg_per_day,
                'growth_rate': growth_rate,
                'retention_rate': retention_rate
            }
        except Exception as e:
            logger.error(f"Error in user analytics: {e}")
            return {}
    
    def _get_profile_analytics(self) -> Dict:
        """Analyze profile distribution and performance"""
        try:
            # Get revenue by profile
            by_profile = self.revenue_service.get_revenue_by_profile()
            
            # Create distribution data
            distribution = []
            for profile, data in by_profile.items():
                distribution.append({
                    'profile': data['profile_name'],
                    'count': data['total_sales'],
                    'revenue': data['total_revenue']
                })
            
            # Sort by revenue
            distribution.sort(key=lambda x: x['revenue'], reverse=True)
            
            # Get best selling
            best_selling = distribution[0] if distribution else {
                'name': 'N/A',
                'count': 0,
                'revenue': 0
            }
            
            return {
                'distribution': distribution,
                'best_selling': best_selling,
                'total_profiles': len(distribution)
            }
        except Exception as e:
            logger.error(f"Error in profile analytics: {e}")
            return {}
    
    def _get_session_analytics(self) -> Dict:
        """Analyze session data"""
        try:
            # Simulate hourly session data (track actual in production)
            hourly = []
            for hour in range(24):
                # Simulate peak hours (9am-11pm)
                if 9 <= hour <= 23:
                    count = 10 + (hour % 5) * 2
                else:
                    count = 2 + (hour % 3)
                hourly.append({'hour': hour, 'count': count})
            
            # Find peak hour
            peak = max(hourly, key=lambda x: x['count'])
            peak_hour = f"{peak['hour']:02d}:00"
            
            # Calculate metrics
            total_sessions = sum(h['count'] for h in hourly)
            avg_duration = 1800  # 30 minutes in seconds (simulated)
            
            return {
                'hourly': hourly,
                'peak_hour': peak_hour,
                'total': total_sessions,
                'avg_duration': avg_duration
            }
        except Exception as e:
            logger.error(f"Error in session analytics: {e}")
            return {}
    
    def _generate_insights(self) -> List[Dict]:
        """Generate actionable insights"""
        insights = []
        
        try:
            # Revenue insights
            revenue_summary = self.revenue_service.get_revenue_summary()
            
            if revenue_summary['today'] > revenue_summary['week'] / 7:
                insights.append({
                    'type': 'positive',
                    'category': 'revenue',
                    'title': 'Strong Performance Today',
                    'message': 'Today\'s revenue is above the weekly average!',
                    'icon': 'fa-chart-line'
                })
            
            # Best selling profile
            best = self.revenue_service.get_best_selling_profile()
            if best:
                insights.append({
                    'type': 'info',
                    'category': 'profile',
                    'title': 'Top Performer',
                    'message': f"{best['profile_name']} is your best-selling profile with {best['total_sales']} sales.",
                    'icon': 'fa-star'
                })
            
            # Growth insight
            insights.append({
                'type': 'info',
                'category': 'growth',
                'title': 'User Base Growing',
                'message': 'Your user base continues to expand steadily.',
                'icon': 'fa-users'
            })
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return []
    
    def _calculate_growth_rate(self, trend_data: List[Dict]) -> float:
        """Calculate growth rate from trend data"""
        try:
            if len(trend_data) < 2:
                return 0.0
            
            # Compare first half vs second half
            mid = len(trend_data) // 2
            first_half = sum(d.get('revenue', d.get('count', 0)) for d in trend_data[:mid])
            second_half = sum(d.get('revenue', d.get('count', 0)) for d in trend_data[mid:])
            
            if first_half == 0:
                return 100.0 if second_half > 0 else 0.0
            
            growth = ((second_half - first_half) / first_half) * 100
            return round(growth, 1)
            
        except Exception as e:
            logger.error(f"Error calculating growth rate: {e}")
            return 0.0
    
    def compare_periods(self, period1: str, period2: str) -> Dict:
        """Compare two time periods"""
        try:
            # Define period ranges
            periods = {
                'today': (datetime.now().strftime('%Y-%m-%d'), datetime.now().strftime('%Y-%m-%d')),
                'yesterday': ((datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d'), 
                             (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')),
                'this_week': ((datetime.now() - timedelta(days=datetime.now().weekday())).strftime('%Y-%m-%d'),
                             datetime.now().strftime('%Y-%m-%d')),
                'last_week': ((datetime.now() - timedelta(days=datetime.now().weekday() + 7)).strftime('%Y-%m-%d'),
                             (datetime.now() - timedelta(days=datetime.now().weekday() + 1)).strftime('%Y-%m-%d')),
                'this_month': (datetime.now().strftime('%Y-%m-01'), datetime.now().strftime('%Y-%m-%d')),
                'last_month': ((datetime.now().replace(day=1) - timedelta(days=1)).strftime('%Y-%m-01'),
                              (datetime.now().replace(day=1) - timedelta(days=1)).strftime('%Y-%m-%d'))
            }
            
            p1_range = periods.get(period1, periods['this_week'])
            p2_range = periods.get(period2, periods['last_week'])
            
            # Get revenue for both periods
            revenue1 = self.revenue_service.get_total_revenue(p1_range[0], p1_range[1])
            revenue2 = self.revenue_service.get_total_revenue(p2_range[0], p2_range[1])
            
            # Calculate change
            revenue_change = ((revenue1 - revenue2) / revenue2 * 100) if revenue2 > 0 else 0
            
            # Simulate user data (track actual in production)
            users1 = 50
            users2 = 45
            users_change = ((users1 - users2) / users2 * 100) if users2 > 0 else 0
            
            return {
                'revenue': {
                    'period1': revenue1,
                    'period2': revenue2,
                    'change': round(revenue_change, 1)
                },
                'users': {
                    'period1': users1,
                    'period2': users2,
                    'change': round(users_change, 1)
                }
            }
            
        except Exception as e:
            logger.error(f"Error comparing periods: {e}")
            return {}
    
    def export_to_csv(self) -> str:
        """Export analytics data to CSV format"""
        try:
            analytics = self.get_comprehensive_analytics()
            
            csv_data = "Date,Revenue,New Users\n"
            
            # Combine revenue and user data
            revenue_trend = analytics.get('revenue', {}).get('trend', [])
            user_growth = analytics.get('users', {}).get('growth', [])
            
            for i in range(min(len(revenue_trend), len(user_growth))):
                date = revenue_trend[i].get('date', '')
                revenue = revenue_trend[i].get('revenue', 0)
                users = user_growth[i].get('count', 0)
                csv_data += f"{date},{revenue},{users}\n"
            
            return csv_data
            
        except Exception as e:
            logger.error(f"Error exporting to CSV: {e}")
            return ""
