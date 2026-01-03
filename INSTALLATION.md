# Installation & Setup Guide
## Intelligent Mutual Fund Investment Strategy System

---

## 📋 Table of Contents

1. [System Requirements](#system-requirements)
2. [Installation Steps](#installation-steps)
3. [Configuration Setup](#configuration-setup)
4. [Email Setup (Gmail)](#email-setup-gmail)
5. [Running the System](#running-the-system)
6. [Testing & Validation](#testing--validation)
7. [Troubleshooting](#troubleshooting)
8. [Production Deployment](#production-deployment)

---

## System Requirements

### Operating System
- **Linux** (Ubuntu 20.04+ recommended)
- **macOS** (10.14+)
- **Windows** (10+)

### Software
- **Python**: 3.9 or higher
- **pip**: Latest version
- **Git**: For cloning repository

### Hardware
- **Minimum**: 2GB RAM, 1 CPU core
- **Recommended**: 4GB RAM, 2 CPU cores, 500MB disk space

### Network
- Stable internet connection for data fetching
- SMTP access (port 587) for email sending
- Access to mutual fund data APIs

---

## Installation Steps

### Step 1: Clone Repository

```bash
# Using HTTPS
git clone https://github.com/yourrepo/mutual-fund-strategy.git
cd mutual-fund-strategy

# Using SSH (if configured)
git clone git@github.com:yourrepo/mutual-fund-strategy.git
cd mutual-fund-strategy
```

### Step 2: Create Virtual Environment

```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
# On Linux/macOS:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Upgrade pip and Install Dependencies

```bash
# Upgrade pip
pip install --upgrade pip

# Install requirements
pip install -r requirements.txt

# Verify installation
pip list
```

### Step 4: Create Project Directories

```bash
# Create required directories
mkdir -p logs
mkdir -p data
mkdir -p reports
mkdir -p cache

# Verify structure
ls -la
```

### Step 5: Copy Configuration Files

```bash
# Copy example configuration (if provided)
cp strategy-config.example.json strategy-config.json

# OR create from scratch using the template provided
```

---

## Configuration Setup

### Step 1: Edit strategy-config.json

```bash
nano strategy-config.json
# OR use your preferred editor
```

### Step 2: Update Key Settings

```json
{
  "email": {
    "enabled": true,
    "recipient_email": "paras.m.parmar@gmail.com",
    "sender_email": "your_email@gmail.com",
    "sender_password": "your_app_password"
  },
  "schedule": {
    "time": "09:30",
    "timezone": "Asia/Kolkata"
  },
  "investment_framework": {
    "safety_cushion": {
      "emergency_fund_months": 12
    },
    "equity_grid": {
      "total_allocation_pct": 70
    }
  }
}
```

### Step 3: Validate Configuration

```bash
python3 -c "
import json
with open('strategy-config.json') as f:
    config = json.load(f)
    print('✓ Configuration valid')
    print(f'  - Recipient: {config[\"email\"][\"recipient_email\"]}')
    print(f'  - Schedule: {config[\"schedule\"][\"time\"]} IST')
    print(f'  - Timezone: {config[\"schedule\"][\"timezone\"]}')
"
```

---

## Email Setup (Gmail)

### Step 1: Enable 2-Factor Authentication

1. Go to [myaccount.google.com](https://myaccount.google.com)
2. Click "Security" on the left sidebar
3. Enable "2-Step Verification"

### Step 2: Generate App Password

1. Go to [Security Settings](https://myaccount.google.com/security)
2. Find "App passwords" (appears after 2FA is enabled)
3. Select:
   - Device type: **Windows Computer** (or your device)
   - App: **Mail**
4. Click "Generate"
5. Copy the 16-character password

### Step 3: Update Configuration

```bash
# Edit strategy-config.json
nano strategy-config.json

# Update these fields:
{
  "email": {
    "sender_email": "your_email@gmail.com",
    "sender_password": "xxxx xxxx xxxx xxxx",  # Paste the 16-char password
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 587
  }
}
```

### Step 4: Test Email Connection

```bash
python3 -c "
import smtplib
from email.mime.text import MIMEText

# Test SMTP connection
try:
    server = smtplib.SMTP('smtp.gmail.com', 587)
    server.starttls()
    server.login('your_email@gmail.com', 'xxxx xxxx xxxx xxxx')
    server.quit()
    print('✓ Email configuration valid')
except Exception as e:
    print(f'✗ Email configuration failed: {e}')
"
```

---

## Running the System

### Option 1: Test Mode (Immediate Execution)

```bash
# Run pipeline immediately (for testing)
python3 scheduler.py --mode test

# Expected output:
# ✓ Email sent successfully to paras.m.parmar@gmail.com
```

### Option 2: Start Scheduler (Background)

```bash
# Start scheduler for daily execution at 9:30 AM IST
python3 scheduler.py --mode start

# Expected output:
# ✓ Scheduler started. Listening for scheduled tasks...
# [Runs daily at 9:30 AM IST]
```

### Option 3: List Scheduled Jobs

```bash
# View all scheduled tasks
python3 scheduler.py --mode list

# Expected output:
# Scheduled Jobs (1 total):
#   - Daily Mutual Fund Screening (daily_mf_screening)
#     Trigger: cron[hour='9', minute='30', day_of_week='mon-fri']
#     Next run: 2026-01-06 09:30:00+05:30
```

### Option 4: Run Screener Manually

```bash
# Use the screener directly
python3 -c "
from screener import MutualFundScreener

screener = MutualFundScreener('strategy-config.json')
# Add your fund list here
# results = screener.get_top_funds(funds, top_n=10)
# print(results.to_string())
"
```

---

## Testing & Validation

### Test 1: Configuration Validation

```bash
python3 << 'EOF'
import json

try:
    with open('strategy-config.json') as f:
        config = json.load(f)
    
    # Check required keys
    assert config['email']['recipient_email']
    assert config['email']['sender_email']
    assert config['schedule']['time']
    
    print("✓ Configuration validation passed")
except Exception as e:
    print(f"✗ Configuration error: {e}")
EOF
```

### Test 2: Email Test

```bash
python3 scheduler.py --mode test
```

### Test 3: Screener Test

```bash
python3 -c "
from daily_pipeline import DailyPipeline

pipeline = DailyPipeline('strategy-config.json')
# This will show screened funds
"
```

### Test 4: Scheduler Test

```bash
# Check if scheduler starts without errors
python3 scheduler.py --mode list
```

---

## Troubleshooting

### Issue 1: Email Not Sending

**Error**: `SMTPAuthenticationError`

**Solution**:
```bash
# Verify Gmail credentials
1. Check sender_email is correct
2. Verify app password (16 characters)
3. Ensure 2FA is enabled on Gmail account
4. Test SMTP connection (see Email Setup section)
```

### Issue 2: Module Import Errors

**Error**: `ModuleNotFoundError: No module named 'X'`

**Solution**:
```bash
# Reinstall requirements
pip install --force-reinstall -r requirements.txt

# Verify venv activation
which python3  # Should show venv path
```

### Issue 3: Scheduler Not Running

**Error**: Scheduled job doesn't execute at 9:30 AM

**Solution**:
```bash
# Check timezone setting
python3 -c "import pytz; print(pytz.timezone('Asia/Kolkata'))"

# Verify scheduler is running
ps aux | grep scheduler.py

# Check logs
tail -f logs/scheduler.log
```

### Issue 4: Date/Time Issues

**Error**: Job running at wrong time

**Solution**:
```bash
# Check system timezone
date
# Should show IST (UTC+5:30) as +0530

# Verify config timezone
grep -A2 '"schedule"' strategy-config.json

# Update if needed:
sudo timedatectl set-timezone Asia/Kolkata
```

### Issue 5: Permission Denied

**Error**: `Permission denied: logs/daily_pipeline.log`

**Solution**:
```bash
# Fix directory permissions
chmod -R 755 logs/
chmod -R 755 data/
chmod -R 755 cache/

# Or recreate directories
rm -rf logs data cache
mkdir -p logs data cache
```

---

## Production Deployment

### Option A: Linux Systemd Service

```bash
# Create service file
sudo nano /etc/systemd/system/mf-screener.service

# Add this content:
[Unit]
Description=Intelligent Mutual Fund Screener
After=network.target

[Service]
Type=simple
User=YOUR_USERNAME
WorkingDirectory=/path/to/mutual-fund-strategy
ExecStart=/path/to/venv/bin/python3 /path/to/scheduler.py --mode start
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target

# Enable and start service
sudo systemctl daemon-reload
sudo systemctl enable mf-screener
sudo systemctl start mf-screener

# Check status
sudo systemctl status mf-screener
```

### Option B: Docker Deployment

```dockerfile
# Create Dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python3", "scheduler.py", "--mode", "start"]
```

```bash
# Build and run Docker
docker build -t mf-screener .
docker run -d --name screener mf-screener
docker logs -f screener
```

### Option C: Cloud Deployment (AWS Lambda / Google Cloud Functions)

See `/docs/cloud-deployment.md` for detailed instructions.

### Option D: Cron Job (Traditional)

```bash
# Edit crontab
crontab -e

# Add this line (runs at 9:30 AM IST, skips weekends):
30 9 * * 1-5 cd /path/to/mutual-fund-strategy && /path/to/venv/bin/python3 scheduler.py --mode test >> /var/log/mf-screener.log 2>&1
```

---

## Monitoring & Maintenance

### Check Scheduler Status

```bash
# View logs
tail -f logs/scheduler.log
tail -f logs/daily_pipeline.log

# Check process
ps aux | grep scheduler.py

# Monitor resource usage
top -p $(pgrep -f scheduler.py)
```

### Rotate Logs

```bash
# Logs rotate automatically (see logging config)
# Manual cleanup:
find logs -type f -mtime +30 -delete
```

### Update System

```bash
# Pull latest changes
git pull origin main

# Update dependencies
pip install --upgrade -r requirements.txt

# Restart service
sudo systemctl restart mf-screener
```

---

## Support & Documentation

- **GitHub Issues**: Report bugs and request features
- **Documentation**: See `/docs` folder
- **Examples**: Check `/examples` folder
- **Forum**: Community discussions

---

## Security Checklist

- [ ] Changed default Gmail password
- [ ] 2FA enabled on Gmail
- [ ] Config file has restricted permissions (chmod 600)
- [ ] No credentials in Git (use .env file)
- [ ] HTTPS used for all API calls
- [ ] Regular backups of configuration
- [ ] Logs monitored for errors
- [ ] System kept up-to-date

---

## Success Indicators

✓ Configuration file loads without errors
✓ Email test sends successfully
✓ Scheduler shows job configured
✓ First email received at 9:30 AM IST
✓ Logs show no errors
✓ System runs consistently

---

**Last Updated**: January 3, 2026  
**Status**: Production Ready  
**Support**: GitHub Issues or Email
