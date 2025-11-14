# 💰 Revenue Tracking System - Complete Guide

## ✅ System Status: FULLY OPERATIONAL

Your Hotspot Manager now includes a complete revenue tracking system!

---

## 📊 Your Pricing Structure

| Profile | Duration | Price |
|---------|----------|-------|
| **1 Hour** | 1 hour | **1,000 SSP** |
| **2 Hours** | 2 hours | **2,000 SSP** |
| **5 Hours** | 5 hours | **5,000 SSP** |
| Default | Unlimited | Free |

**Currency**: South Sudanese Pounds (SSP)

---

## 🎯 How Revenue is Calculated

### **Formula:**
```
Total Revenue = Σ (Number of Vouchers × Profile Price)
```

### **Example:**
```
10 vouchers × 1 Hour (1,000 SSP) = 10,000 SSP
5 vouchers × 2 Hours (2,000 SSP) = 10,000 SSP
2 vouchers × 5 Hours (5,000 SSP) = 10,000 SSP
─────────────────────────────────────────────
Total Revenue = 30,000 SSP
```

---

## 🚀 How to Use

### **1. Access Revenue Dashboard**
```
http://localhost:5000/revenue
```

### **2. View Revenue Statistics**
The dashboard shows:
- ✅ Today's revenue
- ✅ This week's revenue
- ✅ This month's revenue
- ✅ Total revenue (all time)
- ✅ Revenue by profile
- ✅ Daily revenue trend (chart)
- ✅ Best-selling profile

### **3. Automatic Sale Recording**
Sales are automatically recorded when you:
- Create users/vouchers
- Generate bulk vouchers
- Import users from CSV

---

## 📈 Revenue Dashboard Features

### **Statistics Cards**
- **Today**: Revenue earned today
- **This Week**: Revenue for current week
- **This Month**: Revenue for current month
- **Total**: All-time revenue

### **Charts**
- **Revenue Trend**: Line chart showing last 7 days
- **Revenue by Profile**: Pie chart showing distribution

### **Profile Table**
- Profile name
- Total sales count
- Total revenue
- Average per sale

---

## 🔧 API Endpoints

### **Get Revenue Summary**
```http
GET /api/revenue/summary
```

**Response:**
```json
{
    "success": true,
    "data": {
        "today": 16000,
        "week": 16000,
        "month": 16000,
        "total": 16000,
        "currency": "SSP",
        "currency_symbol": "SSP",
        "total_sales": 5,
        "by_profile": {
            "1hour": {
                "total_revenue": 3000,
                "total_sales": 3,
                "profile_name": "1 Hour"
            }
        }
    }
}
```

### **Record a Sale**
```http
POST /api/revenue/record
Content-Type: application/json

{
    "username": "guest001",
    "profile": "1hour",
    "quantity": 1,
    "payment_method": "cash",
    "notes": "Optional notes"
}
```

### **Get Revenue by Profile**
```http
GET /api/revenue/by-profile?start_date=2024-11-01&end_date=2024-11-30
```

### **Get Revenue Trend**
```http
GET /api/revenue/trend?days=7
```

### **Get Pricing Configuration**
```http
GET /api/revenue/pricing
```

---

## 💾 Data Storage

### **Sales Records**
Stored in: `sales_records.json`

**Format:**
```json
{
    "id": 1,
    "username": "guest001",
    "profile": "1hour",
    "quantity": 1,
    "unit_price": 1000,
    "total_amount": 1000,
    "currency": "SSP",
    "payment_method": "cash",
    "notes": "",
    "timestamp": "2024-11-09T10:30:00",
    "date": "2024-11-09",
    "time": "10:30:00"
}
```

### **Pricing Configuration**
Stored in: `pricing_config.json`

**Format:**
```json
{
    "currency": "SSP",
    "currency_symbol": "SSP",
    "profiles": {
        "1hour": {
            "name": "1 Hour",
            "price": 1000,
            "duration": "1h",
            "description": "1 Hour Internet Access"
        }
    }
}
```

---

## 🎨 Customization

### **Change Pricing**
Edit `pricing_config.json`:

```json
{
    "currency": "SSP",
    "currency_symbol": "SSP",
    "profiles": {
        "1hour": {
            "name": "1 Hour",
            "price": 1500,  ← Change price here
            "duration": "1h"
        }
    }
}
```

### **Add New Profile**
```json
"3hours": {
    "name": "3 Hours",
    "price": 3000,
    "duration": "3h",
    "description": "3 Hours Internet Access"
}
```

### **Change Currency**
```json
{
    "currency": "USD",
    "currency_symbol": "$",
    ...
}
```

---

## 📊 Revenue Reports

### **Daily Report**
```python
from app.services.revenue import RevenueService

revenue = RevenueService()
today_revenue = revenue.get_today_revenue()
print(f"Today's Revenue: {today_revenue:,} SSP")
```

### **Monthly Report**
```python
month_revenue = revenue.get_month_revenue()
print(f"This Month: {month_revenue:,} SSP")
```

### **By Profile Report**
```python
by_profile = revenue.get_revenue_by_profile()
for profile, data in by_profile.items():
    print(f"{data['profile_name']}: {data['total_revenue']:,} SSP")
```

---

## 🧪 Testing

### **Run Test Script**
```bash
python test_revenue.py
```

**Output:**
```
📋 PRICING CONFIGURATION:
  1 Hour          - 1,000 SSP
  2 Hours         - 2,000 SSP
  5 Hours         - 5,000 SSP

💰 RECORDING TEST SALES:
  ✓ guest001   - 1hour    x1 = 1,000 SSP
  ✓ guest002   - 2hours   x1 = 2,000 SSP

📊 REVENUE SUMMARY:
  Today's Revenue:  16,000 SSP
  Total Revenue:    16,000 SSP
```

---

## 💡 Use Cases

### **Cafe/Restaurant**
```
Morning shift:
- 20 × 1 Hour = 20,000 SSP
- 10 × 2 Hours = 20,000 SSP
Total: 40,000 SSP
```

### **Hotel**
```
Daily guests:
- 15 × 2 Hours = 30,000 SSP
- 5 × 5 Hours = 25,000 SSP
Total: 55,000 SSP
```

### **Event**
```
Conference attendees:
- 100 × 5 Hours = 500,000 SSP
Total: 500,000 SSP
```

---

## 📈 Revenue Analytics

### **Best Selling Profile**
```python
best = revenue.get_best_selling_profile()
print(f"Best Seller: {best['profile_name']}")
print(f"Sales: {best['total_sales']}")
print(f"Revenue: {best['total_revenue']:,} SSP")
```

### **Daily Trend**
```python
trend = revenue.get_daily_revenue_trend(7)
for day in trend:
    print(f"{day['date']}: {day['revenue']:,} SSP")
```

---

## 🔐 Security

### **Data Protection**
- Sales records stored locally
- No external connections
- Backup recommended

### **Backup Sales Data**
```bash
# Copy sales records
copy sales_records.json sales_records_backup.json
```

### **Restore Sales Data**
```bash
# Restore from backup
copy sales_records_backup.json sales_records.json
```

---

## 🆘 Troubleshooting

### **Problem: Revenue not showing**
**Solution:**
1. Check if `sales_records.json` exists
2. Verify pricing_config.json is correct
3. Restart the application

### **Problem: Wrong prices**
**Solution:**
1. Edit `pricing_config.json`
2. Update profile prices
3. Restart application

### **Problem: Dashboard not loading**
**Solution:**
1. Check browser console for errors
2. Verify API endpoints are working
3. Check network connection

---

## 📞 Support

**Need Help?**
- Email: justinkulang@gmail.com
- Phone: +211 923 616 820

---

## ✅ Summary

Your revenue tracking system is now:
- ✅ Fully operational
- ✅ Automatically recording sales
- ✅ Calculating revenue correctly
- ✅ Displaying beautiful dashboard
- ✅ Supporting your pricing (1,000 / 2,000 / 5,000 SSP)
- ✅ Ready for production use!

---

**Version**: 2.0  
**Last Updated**: November 9, 2024  
**Status**: ✅ Production Ready

🎉 **ENJOY YOUR REVENUE TRACKING SYSTEM!** 💰
