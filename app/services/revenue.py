"""
Revenue Tracking Service
Handles all revenue calculations and reporting
"""

import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)

class RevenueService:
    """Service for tracking and calculating revenue"""
    
    PRICING_FILE = 'pricing_config.json'
    SALES_FILE = 'sales_records.json'
    
    def __init__(self):
        self.pricing = self.load_pricing()
        self.sales = self.load_sales()
    
    def load_pricing(self) -> Dict:
        """Load pricing configuration"""
        try:
            if os.path.exists(self.PRICING_FILE):
                with open(self.PRICING_FILE, 'r') as f:
                    return json.load(f)
            else:
                # Default pricing
                return {
                    "currency": "SSP",
                    "currency_symbol": "SSP",
                    "profiles": {
                        "1hour": {"name": "1 Hour", "price": 1000, "duration": "1h"},
                        "2hours": {"name": "2 Hours", "price": 2000, "duration": "2h"},
                        "5hours": {"name": "5 Hours", "price": 5000, "duration": "5h"},
                        "default": {"name": "Default", "price": 0, "duration": "unlimited"}
                    }
                }
        except Exception as e:
            logger.error(f"Error loading pricing: {e}")
            return {"currency": "SSP", "profiles": {}}
    
    def load_sales(self) -> List[Dict]:
        """Load sales records"""
        try:
            if os.path.exists(self.SALES_FILE):
                with open(self.SALES_FILE, 'r') as f:
                    return json.load(f)
            return []
        except Exception as e:
            logger.error(f"Error loading sales: {e}")
            return []
    
    def save_sales(self):
        """Save sales records to file"""
        try:
            with open(self.SALES_FILE, 'w') as f:
                json.dump(self.sales, f, indent=4)
            return True
        except Exception as e:
            logger.error(f"Error saving sales: {e}")
            return False
    
    def get_profile_price(self, profile: str) -> float:
        """Get price for a profile"""
        profile_data = self.pricing.get('profiles', {}).get(profile, {})
        return profile_data.get('price', 0)
    
    def record_sale(self, username: str, profile: str, quantity: int = 1, 
                   payment_method: str = 'cash', notes: str = '') -> Dict:
        """Record a voucher sale"""
        price = self.get_profile_price(profile)
        total = price * quantity
        
        sale_record = {
            'id': len(self.sales) + 1,
            'username': username,
            'profile': profile,
            'quantity': quantity,
            'unit_price': price,
            'total_amount': total,
            'currency': self.pricing.get('currency', 'SSP'),
            'payment_method': payment_method,
            'notes': notes,
            'timestamp': datetime.now().isoformat(),
            'date': datetime.now().strftime('%Y-%m-%d'),
            'time': datetime.now().strftime('%H:%M:%S')
        }
        
        self.sales.append(sale_record)
        self.save_sales()
        
        logger.info(f"Sale recorded: {username} - {profile} - {total} {self.pricing.get('currency')}")
        return sale_record
    
    def get_total_revenue(self, start_date: Optional[str] = None, 
                         end_date: Optional[str] = None) -> float:
        """Calculate total revenue for a date range"""
        total = 0
        for sale in self.sales:
            sale_date = sale.get('date', '')
            
            # Filter by date range if provided
            if start_date and sale_date < start_date:
                continue
            if end_date and sale_date > end_date:
                continue
            
            total += sale.get('total_amount', 0)
        
        return total
    
    def get_today_revenue(self) -> float:
        """Get today's revenue"""
        today = datetime.now().strftime('%Y-%m-%d')
        return self.get_total_revenue(start_date=today, end_date=today)
    
    def get_week_revenue(self) -> float:
        """Get this week's revenue"""
        today = datetime.now()
        week_start = (today - timedelta(days=today.weekday())).strftime('%Y-%m-%d')
        return self.get_total_revenue(start_date=week_start)
    
    def get_month_revenue(self) -> float:
        """Get this month's revenue"""
        month_start = datetime.now().strftime('%Y-%m-01')
        return self.get_total_revenue(start_date=month_start)
    
    def get_revenue_by_profile(self, start_date: Optional[str] = None,
                               end_date: Optional[str] = None) -> Dict:
        """Get revenue breakdown by profile"""
        revenue_by_profile = {}
        
        for sale in self.sales:
            sale_date = sale.get('date', '')
            
            # Filter by date range
            if start_date and sale_date < start_date:
                continue
            if end_date and sale_date > end_date:
                continue
            
            profile = sale.get('profile', 'unknown')
            amount = sale.get('total_amount', 0)
            quantity = sale.get('quantity', 0)
            
            if profile not in revenue_by_profile:
                revenue_by_profile[profile] = {
                    'total_revenue': 0,
                    'total_sales': 0,
                    'profile_name': self.pricing.get('profiles', {}).get(profile, {}).get('name', profile)
                }
            
            revenue_by_profile[profile]['total_revenue'] += amount
            revenue_by_profile[profile]['total_sales'] += quantity
        
        return revenue_by_profile
    
    def get_daily_revenue_trend(self, days: int = 7) -> List[Dict]:
        """Get daily revenue for the last N days"""
        trend = []
        today = datetime.now()
        
        for i in range(days):
            date = (today - timedelta(days=i)).strftime('%Y-%m-%d')
            revenue = self.get_total_revenue(start_date=date, end_date=date)
            trend.append({
                'date': date,
                'revenue': revenue
            })
        
        return list(reversed(trend))
    
    def get_revenue_summary(self) -> Dict:
        """Get comprehensive revenue summary"""
        return {
            'today': self.get_today_revenue(),
            'week': self.get_week_revenue(),
            'month': self.get_month_revenue(),
            'total': self.get_total_revenue(),
            'by_profile': self.get_revenue_by_profile(),
            'currency': self.pricing.get('currency', 'SSP'),
            'currency_symbol': self.pricing.get('currency_symbol', 'SSP'),
            'total_sales': len(self.sales)
        }
    
    def get_best_selling_profile(self) -> Optional[Dict]:
        """Get the best-selling profile"""
        by_profile = self.get_revenue_by_profile()
        if not by_profile:
            return None
        
        best = max(by_profile.items(), key=lambda x: x[1]['total_sales'])
        return {
            'profile': best[0],
            'profile_name': best[1]['profile_name'],
            'total_sales': best[1]['total_sales'],
            'total_revenue': best[1]['total_revenue']
        }
    
    def format_currency(self, amount: float) -> str:
        """Format amount with currency"""
        symbol = self.pricing.get('currency_symbol', 'SSP')
        return f"{amount:,.0f} {symbol}"

    def get_revenue_by_period(self, period: str) -> float:
        """Get revenue for a specific period (today, week, month)"""
        if period == 'today':
            return self.get_today_revenue()
        elif period == 'week':
            return self.get_week_revenue()
        elif period == 'month':
            return self.get_month_revenue()
        else:
            return 0
    
    def get_recent_records(self, limit: int = 10) -> List[Dict]:
        """Get recent sales records"""
        # Sort by timestamp descending and return last N records
        sorted_sales = sorted(self.sales, key=lambda x: x.get('timestamp', ''), reverse=True)
        return sorted_sales[:limit]
