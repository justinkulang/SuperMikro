# 🌐 MikroTik Hotspot Management System

A modern, feature-rich web-based management system for MikroTik hotspot user management with voucher generation, revenue tracking, and multi-language support.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.8+-green.svg)
![Flask](https://img.shields.io/badge/flask-2.0+-red.svg)

## ✨ Features

### 🎫 Voucher Management
- **Batch Voucher Generation** - Create multiple vouchers at once
- **Custom Pricing** - Set individual prices for each voucher
- **PDF Export** - Print 44 vouchers per A4 page with cutting guides
- **Custom Branding** - Add your business name and contact info
- **No QR Codes** - Clean, text-only vouchers for easy reading

### 💰 Revenue Tracking
- **Activation-Based** - Revenue tracked only when vouchers are used
- **Automatic Recording** - No manual entry needed
- **Price Storage** - Prices stored in MikroTik comment field
- **Revenue Reports** - Track earnings by profile and date

### 🌍 Multi-Language Support
- English
- French (Français)
- Arabic (العربية)
- Easy to add more languages

### 📊 Dashboard Features
- Real-time user statistics
- Active session monitoring
- User management (create, edit, delete)
- Bulk operations
- Profile management
- Export capabilities

### 🎨 Professional UI
- Modern dark theme
- Responsive design
- Network-themed login page
- Intuitive navigation
- Mobile-friendly

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- MikroTik Router with API enabled
- Windows/Linux/Mac OS

### Installation

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/mikrotik-hotspot-manager.git
cd mikrotik-hotspot-manager
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure environment** (optional)
```bash
copy .env.example .env
# Edit .env with your settings
```

4. **Run the application**
```bash
python app.py
```

5. **Access the dashboard**
Open your browser and go to: `http://localhost:5000`

### First Time Setup

1. Enter your MikroTik router credentials:
   - **Host**: Your router IP (e.g., 192.168.88.1)
   - **Port**: API port (default: 8728)
   - **Username**: Admin username
   - **Password**: Admin password

2. Click "Connect" and start managing your hotspot!

## 📖 Usage

### Creating Vouchers with Price

1. Go to **Create** tab
2. Choose **Batch Voucher Generation**
3. Fill in the form:
   - Number of vouchers
   - Profile
   - **Price per voucher** (e.g., 500 SSP)
   - Time limit
   - Other options
4. Click **Generate Vouchers**

### Exporting Vouchers

1. Go to **User Management** tab
2. Click **Custom Export**
3. Select users to export
4. Add your business branding
5. Click **Export Custom PDF**
6. Print the PDF (44 vouchers per page)

### Tracking Revenue

Revenue is automatically tracked when users activate their vouchers. To manually check:

```bash
POST /api/revenue/track-activations
```

Or call it from your dashboard to see newly activated vouchers and recorded revenue.

## 🔧 Configuration

### MikroTik Router Setup

1. Enable API on your MikroTik router:
```
/ip service
set api address=0.0.0.0/0 disabled=no port=8728
```

2. Create an admin user (or use existing):
```
/user add name=hotspot-admin password=yourpassword group=full
```

### Application Settings

Edit `config.json` (created on first run):
```json
{
  "mikrotik": {
    "host": "192.168.88.1",
    "port": 8728,
    "username": "admin",
    "password": "your-password",
    "use_ssl": false,
    "hotspot_login_url": "http://hotspot.setup/login"
  },
  "server": {
    "host": "0.0.0.0",
    "port": 5000,
    "debug": false
  }
}
```

## 📋 Features in Detail

### Voucher Pricing
- Set price when creating vouchers
- Price stored in MikroTik comment field as `PRICE:500`
- Automatically extracted when exporting
- Displayed on printed vouchers

### Revenue Tracking
- **On Creation**: Price stored, NO revenue recorded
- **On Activation**: User logs in, revenue automatically recorded
- **Prevents Double-Counting**: Uses `|RECORDED` flag
- **API Endpoint**: `/api/revenue/track-activations`

### PDF Export
- **Layout**: 4 columns × 11 rows = 44 vouchers per page
- **Paper**: A4 (210mm × 297mm)
- **Borders**: Dashed lines for easy cutting
- **Content**: Username, password, profile, price, validity, contact info

## 🛠️ Development

### Project Structure
```
mikrotik-hotspot-manager/
├── app/
│   ├── routes/          # API routes
│   ├── services/        # Business logic
│   └── utils/           # Utilities
├── static/
│   ├── css/            # Stylesheets
│   ├── js/             # JavaScript
│   └── translations/   # Language files
├── templates/          # HTML templates
├── app.py             # Main application
├── requirements.txt   # Dependencies
└── README.md         # This file
```

### Adding New Languages

1. Create translation file: `static/translations/xx.json`
2. Copy structure from `en.json`
3. Translate all strings
4. Add language to `app.config['LANGUAGES']`

## 🤝 Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## 💖 Support

If you find this project helpful, consider:
- ⭐ Starring the repository
- 🐛 Reporting bugs
- 💡 Suggesting new features
- 📖 Improving documentation
- ☕ [Buying me a coffee](https://github.com/sponsors/yourusername)

See [SPONSORS.md](SPONSORS.md) for more ways to support.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- MikroTik for their excellent router OS
- Flask framework and community
- WeasyPrint for PDF generation
- All contributors and users

## 📞 Contact

- **Email**: justinkulang@gmail.com
- **Phone**: +211 923 616 820
- **GitHub**: [Your GitHub Profile](https://github.com/yourusername)

## 🔗 Links

- [Documentation](https://github.com/yourusername/mikrotik-hotspot-manager/wiki)
- [Issue Tracker](https://github.com/yourusername/mikrotik-hotspot-manager/issues)
- [Changelog](https://github.com/yourusername/mikrotik-hotspot-manager/releases)

---

Made with ❤️ by The IT Dad
