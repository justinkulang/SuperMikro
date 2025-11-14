# 🚀 Deployment Guide

## Production Deployment Options

### Option 1: Local Server (Recommended for Small Networks)

**Requirements:**
- Windows/Linux server
- Python 3.8+
- Static IP or domain name

**Steps:**
1. Install dependencies: `pip install -r requirements.txt`
2. Set `debug: false` in config.json
3. Run: `python app.py`
4. Access via: `http://your-server-ip:5000`

**Auto-start on Windows:**
- Use Task Scheduler
- Or create a Windows Service

**Auto-start on Linux:**
```bash
sudo nano /etc/systemd/system/mikrotik-hotspot.service
```

```ini
[Unit]
Description=MikroTik Hotspot Manager
After=network.target

[Service]
User=youruser
WorkingDirectory=/path/to/app
ExecStart=/usr/bin/python3 /path/to/app/app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable mikrotik-hotspot
sudo systemctl start mikrotik-hotspot
```

### Option 2: Cloud Deployment

#### Heroku
```bash
# Add Procfile
echo "web: python app.py" > Procfile

# Deploy
heroku create your-app-name
git push heroku main
```

#### DigitalOcean / AWS / Azure
- Use Docker container
- Or deploy as Python app
- Configure firewall for port 5000

### Option 3: Docker

**Dockerfile:**
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["python", "app.py"]
```

**Build and Run:**
```bash
docker build -t mikrotik-hotspot .
docker run -p 5000:5000 mikrotik-hotspot
```

## Security Recommendations

1. **Use HTTPS**
   - Get SSL certificate (Let's Encrypt)
   - Use reverse proxy (Nginx/Apache)

2. **Change Default Credentials**
   - Use strong passwords
   - Enable 2FA if possible

3. **Firewall Rules**
   - Allow only necessary ports
   - Restrict admin access

4. **Regular Updates**
   - Keep Python updated
   - Update dependencies
   - Monitor security advisories

## Performance Tips

1. **Use Production WSGI Server**
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

2. **Enable Caching**
   - Use Redis for session storage
   - Cache API responses

3. **Database Optimization**
   - Regular backups
   - Index optimization

## Monitoring

**Recommended Tools:**
- Uptime monitoring: UptimeRobot
- Error tracking: Sentry
- Analytics: Google Analytics
- Logs: Papertrail

## Backup Strategy

**What to Backup:**
- config.json
- revenue_data.json
- branding_config.json
- Database files

**Backup Schedule:**
- Daily: Automated backup
- Weekly: Off-site backup
- Monthly: Archive backup

## Support

For deployment help:
- Email: justinkulang@gmail.com
- GitHub Issues: [Report Issue](https://github.com/yourusername/mikrotik-hotspot-manager/issues)

---

**Pro Tip**: Start with local deployment, then scale to cloud as needed!
