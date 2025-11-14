# 🔒 Security Guide

This document outlines security best practices and configuration for the MikroTik Hotspot Manager.

## 🎯 Quick Security Checklist

- [ ] Use environment variables for sensitive data (`.env` file)
- [ ] Never commit `.env` or `config.json` to version control
- [ ] Use strong passwords for MikroTik router
- [ ] Enable HTTPS in production
- [ ] Keep dependencies updated
- [ ] Enable rate limiting
- [ ] Review logs regularly
- [ ] Backup configuration securely

---

## 🔐 Secure Configuration

### Environment Variables (Recommended)

The application now supports environment variables for sensitive configuration. This is **much more secure** than storing credentials in `config.json`.

#### Step 1: Create .env File

```bash
# Copy the example file
cp .env.example .env

# Edit with your values
nano .env  # or use any text editor
```

#### Step 2: Set Your Credentials

```bash
# MikroTik Router Configuration
MIKROTIK_HOST=192.168.88.1
MIKROTIK_PORT=8728
MIKROTIK_USERNAME=admin
MIKROTIK_PASSWORD=your-secure-password-here  # ← Set this!

# Security
SECRET_KEY=generate-a-random-key-here  # ← Generate this!
```

#### Step 3: Generate Secure Keys

```bash
# Generate a secure SECRET_KEY
python -c "import secrets; print(secrets.token_hex(32))"

# Generate password hash (if using web authentication)
python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('your_password'))"
```

---

## 🔄 Migration from config.json

If you're currently using `config.json` with passwords, migrate to environment variables:

### Automatic Migration

```bash
# Run the migration script
python migrate_to_secure_config.py
```

This will:
1. ✅ Read your existing `config.json`
2. ✅ Create a `.env` file with your settings
3. ✅ Generate a secure `SECRET_KEY`
4. ✅ Backup and remove `config.json`
5. ✅ Update `.gitignore`

### Manual Migration

1. **Create .env file** from `.env.example`
2. **Copy credentials** from `config.json` to `.env`
3. **Delete config.json** (or at least remove the password)
4. **Restart the application**

---

## 🛡️ Security Features

### 1. Configuration Priority

The application loads configuration in this order (highest to lowest priority):

1. **Environment Variables** (`.env` file) ← Most secure
2. **config.json** file
3. **Default values**

This means environment variables will **always override** config.json values.

### 2. Password Protection

**Never store passwords in plain text in version control!**

✅ **Good:**
```bash
# In .env file (not committed to Git)
MIKROTIK_PASSWORD=my-secure-password
```

❌ **Bad:**
```json
// In config.json (committed to Git)
{
  "mikrotik": {
    "password": "my-secure-password"  // ← NEVER DO THIS!
  }
}
```

### 3. Rate Limiting

Protect against brute force attacks:

```bash
# In .env
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=60  # Max 60 requests per minute per IP
```

### 4. Web Authentication (Optional)

Add login protection to the web interface:

```bash
# In .env
WEB_AUTH_ENABLED=true
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=pbkdf2:sha256:...  # Generate with script above
```

### 5. Session Security

```bash
# In .env
SESSION_COOKIE_SECURE=true  # Requires HTTPS
PERMANENT_SESSION_LIFETIME=3600  # 1 hour
```

---

## 🔍 Security Check

Run a security audit of your configuration:

```bash
python migrate_to_secure_config.py check
```

This will check for:
- ✅ Presence of `.env` file
- ✅ Proper `SECRET_KEY` configuration
- ✅ Passwords not in `config.json`
- ✅ `.env` in `.gitignore`
- ⚠️ Common security issues

---

## 🚨 Common Security Issues

### Issue 1: Password in config.json

**Problem:** Password stored in `config.json` which is committed to Git.

**Solution:**
```bash
# Move password to .env
echo "MIKROTIK_PASSWORD=your-password" >> .env

# Remove from config.json
# Edit config.json and set password to empty string ""

# Add to .gitignore
echo "config.json" >> .gitignore
```

### Issue 2: .env File Committed to Git

**Problem:** `.env` file accidentally committed to version control.

**Solution:**
```bash
# Remove from Git (but keep local file)
git rm --cached .env

# Add to .gitignore
echo ".env" >> .gitignore

# Commit the change
git commit -m "Remove .env from version control"

# IMPORTANT: Change all passwords immediately!
# The old passwords are now in Git history
```

### Issue 3: Weak SECRET_KEY

**Problem:** Using default or weak `SECRET_KEY`.

**Solution:**
```bash
# Generate a strong key
python -c "import secrets; print(secrets.token_hex(32))"

# Add to .env
echo "SECRET_KEY=<generated-key>" >> .env
```

### Issue 4: No HTTPS in Production

**Problem:** Running without HTTPS exposes credentials in transit.

**Solution:**
- Use a reverse proxy (Nginx, Apache) with SSL/TLS
- Get free SSL certificate from Let's Encrypt
- Set `SESSION_COOKIE_SECURE=true` in `.env`

---

## 🔐 Production Security Checklist

### Before Deploying to Production:

- [ ] **Environment Variables**
  - [ ] All sensitive data in `.env` file
  - [ ] Strong `SECRET_KEY` generated
  - [ ] `.env` not in version control

- [ ] **Network Security**
  - [ ] HTTPS enabled (SSL/TLS certificate)
  - [ ] Firewall configured
  - [ ] Only necessary ports open
  - [ ] MikroTik API port not exposed to internet

- [ ] **Application Security**
  - [ ] `FLASK_ENV=production` in `.env`
  - [ ] `debug=false` in server config
  - [ ] Rate limiting enabled
  - [ ] Web authentication enabled (optional)
  - [ ] Strong admin password

- [ ] **Access Control**
  - [ ] Strong MikroTik router password
  - [ ] Limited user privileges
  - [ ] Regular password rotation
  - [ ] Access logs monitored

- [ ] **Updates & Maintenance**
  - [ ] Dependencies up to date
  - [ ] Security patches applied
  - [ ] Regular backups configured
  - [ ] Monitoring and alerting set up

---

## 📝 Best Practices

### 1. Password Management

- Use **strong, unique passwords** (minimum 12 characters)
- Use a **password manager** to generate and store passwords
- **Rotate passwords** regularly (every 90 days)
- **Never share** passwords via email or chat

### 2. Access Control

- Use **principle of least privilege**
- Create **separate accounts** for different users
- **Disable** unused accounts
- **Monitor** access logs

### 3. Network Security

- Use **HTTPS** for all web traffic
- Use **VPN** for remote access
- **Isolate** management network from guest network
- **Firewall** rules to restrict access

### 4. Monitoring

- **Review logs** regularly
- Set up **alerts** for suspicious activity
- Monitor **failed login attempts**
- Track **API usage**

### 5. Backup & Recovery

- **Backup** configuration regularly
- Store backups **securely** (encrypted)
- Test **restore procedures**
- Have a **disaster recovery plan**

---

## 🔧 Security Configuration Examples

### Minimal Security (Development)

```bash
# .env
FLASK_ENV=development
MIKROTIK_PASSWORD=your-password
SECRET_KEY=generated-key
RATE_LIMIT_ENABLED=false
WEB_AUTH_ENABLED=false
```

### Recommended Security (Production)

```bash
# .env
FLASK_ENV=production
MIKROTIK_PASSWORD=strong-unique-password
SECRET_KEY=long-random-generated-key
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=30
WEB_AUTH_ENABLED=true
ADMIN_PASSWORD_HASH=pbkdf2:sha256:...
SESSION_COOKIE_SECURE=true
```

### Maximum Security (High-Risk Environment)

```bash
# .env
FLASK_ENV=production
MIKROTIK_PASSWORD=very-strong-password-with-symbols
MIKROTIK_USE_SSL=true
SECRET_KEY=very-long-random-key
RATE_LIMIT_ENABLED=true
RATE_LIMIT_PER_MINUTE=10
WEB_AUTH_ENABLED=true
ADMIN_PASSWORD_HASH=pbkdf2:sha256:...
SESSION_COOKIE_SECURE=true
PERMANENT_SESSION_LIFETIME=1800  # 30 minutes

# Plus: Use HTTPS, VPN, firewall, monitoring
```

---

## 🆘 Security Incident Response

If you suspect a security breach:

1. **Immediately change all passwords**
   - MikroTik router password
   - Admin web interface password
   - Any other related passwords

2. **Review access logs**
   - Check for unauthorized access
   - Identify compromised accounts
   - Document suspicious activity

3. **Isolate the system**
   - Disconnect from network if necessary
   - Block suspicious IP addresses
   - Disable compromised accounts

4. **Investigate and remediate**
   - Identify the vulnerability
   - Apply security patches
   - Update security configuration

5. **Notify stakeholders**
   - Inform affected users
   - Report to management
   - Document the incident

---

## 📞 Security Support

If you discover a security vulnerability:

- **Email:** justinkulang@gmail.com
- **Subject:** [SECURITY] Vulnerability Report
- **Include:** Detailed description, steps to reproduce, potential impact

**Please do not publicly disclose security vulnerabilities until they have been addressed.**

---

## 📚 Additional Resources

- [OWASP Top 10](https://owasp.org/www-project-top-ten/)
- [Flask Security Best Practices](https://flask.palletsprojects.com/en/latest/security/)
- [MikroTik Security Guide](https://wiki.mikrotik.com/wiki/Manual:Securing_Your_Router)
- [Let's Encrypt (Free SSL)](https://letsencrypt.org/)

---

**Last Updated:** November 13, 2024  
**Version:** 2.0  
**Status:** Production Ready 🔒

