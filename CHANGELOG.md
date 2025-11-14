# Changelog

All notable changes to this project will be documented in this file.

## [2.0.0] - 2024-11-13

### Added
- 💰 **Price Field** - Set individual prices for vouchers
- 📊 **Revenue Tracking on Activation** - Track revenue only when vouchers are used
- ✂️ **Cutting Guides** - Dashed borders on vouchers for easy cutting
- 🎫 **44 Vouchers Per Page** - Optimized PDF layout for A4 paper
- 🌍 **Multi-Language Support** - English, French, Arabic
- 🎨 **Custom Branding** - Add your business name and contact info to vouchers
- 📱 **PWA Support** - Install as mobile app
- 🔐 **Enhanced Security** - Rate limiting and improved authentication

### Changed
- 🎨 **Modern UI** - Professional dark theme with network animations
- 📄 **PDF Generation** - Removed QR codes, improved layout
- 💾 **Price Storage** - Prices stored in MikroTik comment field
- 📊 **Revenue System** - Changed from creation-based to activation-based tracking

### Fixed
- PDF export showing only QR codes
- Grid layout not working in WeasyPrint
- Custom branding not applying to ReportLab fallback
- Double-counting revenue

### Removed
- QR code generation (causing display issues)
- Unnecessary test files and documentation

## [1.0.0] - 2024-01-01

### Added
- Initial release
- Basic user management
- Voucher generation
- Dashboard statistics
- MikroTik API integration

---

## Legend
- 💰 Revenue/Pricing
- 📊 Analytics/Tracking
- ✂️ UI/UX
- 🎫 Vouchers
- 🌍 Internationalization
- 🎨 Design
- 📱 Mobile
- 🔐 Security
- 📄 Documentation
- 💾 Data
- 🐛 Bug Fix
