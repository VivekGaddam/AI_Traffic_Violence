# Deployment Guide

## Option 1: Local Setup (Linux/macOS)

### Prerequisites
- Python 3.8+
- PostgreSQL 12+
- 8GB RAM (minimum)

### Installation

```bash
# Clone/navigate to project
cd /home/vivek/Desktop/AI-Trafic-Violence

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Setup PostgreSQL
chmod +x setup_postgres.sh
./setup_postgres.sh

# Configure environment
nano .env  # Update DB credentials if needed

# Run application
python app.py
```

Server runs at: `http://localhost:5000`

---

## Option 2: Docker Deployment (Recommended)

### Prerequisites
- Docker
- Docker Compose

### Installation

```bash
# Navigate to project
cd /home/vivek/Desktop/AI-Trafic-Violence

# Start services
docker-compose up -d

# Check logs
docker-compose logs -f app

# Stop services
docker-compose down
```

Server runs at: `http://localhost:5000`
PostgreSQL at: `localhost:5432`

**Database credentials:**
- User: postgres
- Password: postgres
- Database: traffic_violations

---

## Option 3: Production Deployment (Gunicorn + Nginx)

### Prerequisites
- Linux server
- Python 3.8+
- PostgreSQL
- Nginx

### Installation

```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv postgresql nginx

# Clone project
git clone <repo> /var/www/traffic_violations
cd /var/www/traffic_violations

# Setup virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python packages
pip install -r requirements.txt gunicorn

# Setup PostgreSQL
sudo -u postgres psql < setup.sql

# Create systemd service file
sudo nano /etc/systemd/system/traffic_violations.service
```

Add to service file:
```ini
[Unit]
Description=Traffic Violations Detection API
After=network.target postgresql.service

[Service]
Type=notify
User=www-data
WorkingDirectory=/var/www/traffic_violations
Environment="PATH=/var/www/traffic_violations/venv/bin"
Environment="FLASK_APP=app.py"
ExecStart=/var/www/traffic_violations/venv/bin/gunicorn \
    --workers 4 \
    --worker-class sync \
    --bind 127.0.0.1:8000 \
    --timeout 120 \
    --access-logfile - \
    --error-logfile - \
    app:app

[Install]
WantedBy=multi-user.target
```

Start service:
```bash
sudo systemctl daemon-reload
sudo systemctl start traffic_violations
sudo systemctl enable traffic_violations
```

### Nginx Configuration

Create `/etc/nginx/sites-available/traffic_violations`:

```nginx
upstream traffic_api {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your_domain.com;

    client_max_body_size 500M;

    location / {
        proxy_pass http://traffic_api;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }

    location /proofs/ {
        alias /var/www/traffic_violations/proofs/;
    }
}
```

Enable site:
```bash
sudo ln -s /etc/nginx/sites-available/traffic_violations \
    /etc/nginx/sites-enabled/traffic_violations

sudo nginx -t
sudo systemctl restart nginx
```

---

## Performance Tuning

### PostgreSQL Optimization

```sql
-- Connect to database
psql -U postgres -d traffic_violations

-- Add indexes
CREATE INDEX idx_plate_date ON traffic_violations(license_plate, timestamp DESC);
CREATE INDEX idx_violation_type_date ON traffic_violations(violation_type, timestamp DESC);

-- Optimize settings
ALTER SYSTEM SET shared_buffers = '256MB';
ALTER SYSTEM SET effective_cache_size = '1GB';
```

### GPU Acceleration

If NVIDIA GPU available:

```bash
# Install CUDA
sudo apt-get install nvidia-cuda-toolkit

# Update requirements
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

Modify `app.py`:
```python
import torch
device = 0 if torch.cuda.is_available() else -1
vehicle_model = YOLO('yolov8l.pt').to(device)
```

---

## Monitoring

### Log Monitoring
```bash
# Local
python app.py 2>&1 | tee app.log

# Docker
docker-compose logs -f

# Systemd
sudo journalctl -u traffic_violations -f
```

### Database Monitoring
```bash
# Connect to PostgreSQL
psql -U postgres -d traffic_violations

# Check table sizes
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) 
FROM pg_tables 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

# Active connections
SELECT * FROM pg_stat_activity;
```

---

## Backup & Recovery

### Database Backup
```bash
# Backup
pg_dump -U postgres traffic_violations > backup.sql

# Restore
psql -U postgres traffic_violations < backup.sql

# Automated daily backup
0 2 * * * pg_dump -U postgres traffic_violations > /backups/traffic_$(date +\%Y\%m\%d).sql
```

### Files Backup
```bash
# Backup uploads and proofs
tar -czf backup_$(date +%Y%m%d).tar.gz uploads/ proofs/
```

---

## Troubleshooting

### Connection Issues
```bash
# Test PostgreSQL connection
psql -h localhost -U postgres -d traffic_violations

# Test Flask API
curl http://localhost:5000/health
```

### Port Already in Use
```bash
# Find process using port 5000
lsof -i :5000
# Kill process
kill -9 <PID>
```

### Out of Memory
```bash
# Monitor memory
watch -n 1 free -h

# Increase swap
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

---

## Security Hardening

1. **Change default PostgreSQL password:**
```sql
ALTER USER postgres WITH PASSWORD 'strong_password';
```

2. **Restrict PostgreSQL access:**
```bash
sudo nano /etc/postgresql/*/main/pg_hba.conf
# Change: host    all             all             127.0.0.1/32            md5
```

3. **Enable HTTPS with Let's Encrypt:**
```bash
sudo apt-get install certbot python3-certbot-nginx
sudo certbot --nginx -d your_domain.com
```

4. **Firewall rules:**
```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

---

## Support

For issues:
1. Check logs
2. Verify database connection
3. Test API endpoints with cURL
4. Check system resources (CPU, memory, disk)
