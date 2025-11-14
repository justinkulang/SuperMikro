# 🤝 Contributing to Mikrotik Hotspot Manager

Thank you for considering contributing! This project is open source and welcomes contributions from the community.

## 💖 Ways to Contribute

### 1. **Code Contributions**
- Fix bugs
- Add new features
- Improve documentation
- Write tests
- Optimize performance

### 2. **Non-Code Contributions**
- Report bugs
- Suggest features
- Improve documentation
- Translate to other languages
- Share the project
- Write tutorials/blog posts

### 3. **Financial Support**
If you find this project useful, consider supporting its development:

- ☕ **Buy Me a Coffee**: https://buymeacoffee.com/justinkulang
- 💳 **PayPal**: justinkulang@gmail.com
- 🌟 **GitHub Sponsors**: Sponsor this project
- 📱 **Mobile Money**: +211 923 616 820

Your donations help:
- Maintain and improve the software
- Add new features
- Provide support to users
- Keep the project free and open source

## 🚀 Getting Started

### Prerequisites
- Python 3.8+
- Git
- Mikrotik router for testing

### Setup Development Environment

```bash
# Fork and clone the repository
git clone https://github.com/yourusername/mikrotik-hotspot-manager.git
cd mikrotik-hotspot-manager

# Create virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development dependencies

# Run tests
pytest
```

## 📝 Contribution Guidelines

### Code Style
- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings to functions and classes
- Keep functions small and focused

### Commit Messages
- Use clear, descriptive commit messages
- Start with a verb (Add, Fix, Update, Remove)
- Reference issue numbers when applicable

Examples:
```
Add SMS notification feature
Fix voucher generation bug #123
Update README with installation steps
```

### Pull Request Process

1. **Create a branch** for your feature/fix
   ```bash
   git checkout -b feature/your-feature-name
   ```

2. **Make your changes** and commit
   ```bash
   git add .
   git commit -m "Add your feature"
   ```

3. **Push to your fork**
   ```bash
   git push origin feature/your-feature-name
   ```

4. **Create a Pull Request** on GitHub
   - Describe what you changed and why
   - Reference any related issues
   - Include screenshots if UI changes

5. **Wait for review** - maintainers will review and provide feedback

## 🐛 Reporting Bugs

When reporting bugs, please include:
- Operating system and version
- Python version
- Steps to reproduce
- Expected vs actual behavior
- Error messages/logs
- Screenshots if applicable

## 💡 Suggesting Features

Feature requests are welcome! Please:
- Check if the feature already exists
- Describe the use case
- Explain why it would be useful
- Provide examples if possible

## 🌍 Translation

Help translate the project to your language:

1. Copy `static/translations/en.json`
2. Translate all strings to your language
3. Save as `static/translations/[language_code].json`
4. Submit a pull request

## 📜 Code of Conduct

### Our Standards
- Be respectful and inclusive
- Welcome newcomers
- Accept constructive criticism
- Focus on what's best for the community
- Show empathy towards others

### Unacceptable Behavior
- Harassment or discrimination
- Trolling or insulting comments
- Personal or political attacks
- Publishing others' private information
- Other unprofessional conduct

## 📞 Contact

- **Email**: justinkulang@gmail.com
- **Phone**: +211 923 616 820
- **GitHub Issues**: For bug reports and feature requests

## 🙏 Recognition

Contributors will be:
- Listed in the README
- Credited in release notes
- Mentioned in the project documentation

Thank you for making this project better! 🎉
