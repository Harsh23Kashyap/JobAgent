# Deployment Guide

This guide covers deployment options for the Resume Matcher system across different environments.

## Table of Contents

- [Environment Setup](#environment-setup)
- [Local Development](#local-development)
- [Production Deployment](#production-deployment)
- [Docker Deployment](#docker-deployment)
- [Cloud Deployment](#cloud-deployment)
- [Configuration Management](#configuration-management)
- [Monitoring and Logging](#monitoring-and-logging)
- [Security Considerations](#security-considerations)
- [Troubleshooting](#troubleshooting)

## Environment Setup

### Prerequisites

- Python 3.8+
- pip 21.0+
- Virtual environment manager (venv, conda, or poetry)
- Git
- Optional: Docker, Redis, PostgreSQL

### System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install python3 python3-pip python3-venv git
```

**CentOS/RHEL:**
```bash
sudo yum install python3 python3-pip git
# or for newer versions:
sudo dnf install python3 python3-pip git
```

**macOS:**
```bash
# Using Homebrew
brew install python3 git
```

## Local Development

### 1. Repository Setup

```bash
# Clone repository
git clone <repository-url>
cd Matcher

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install -r requirements-test.txt
```

### 2. Configuration

```bash
# Create local configuration (optional)
cp config/resume_fields.json config/resume_fields.local.json
cp config/scoring_weights.json config/scoring_weights.local.json

# Set environment variables
export ENVIRONMENT=development
export LOG_LEVEL=DEBUG
export CONFIG_DIR=$(pwd)/config
```

### 3. Development Server

```bash
# Using Makefile
make dev

# Direct execution
python api.py

# With auto-reload
uvicorn src.api.api:app --reload --host 0.0.0.0 --port 8000
```

### 4. Development Tools

```bash
# Setup pre-commit hooks
make dev-setup

# Run tests
make test

# Code quality
make lint format type-check
```

## Production Deployment

### 1. Server Preparation

**System Requirements:**
- 2+ CPU cores
- 4+ GB RAM
- 20+ GB disk space
- Ubuntu 20.04+ or CentOS 8+

**Package Installation:**
```bash
# Ubuntu
sudo apt-get update
sudo apt-get install -y python3 python3-pip python3-venv nginx supervisor git

# CentOS
sudo dnf install -y python3 python3-pip nginx supervisor git
```

### 2. Application Setup

```bash
# Create application directory
sudo mkdir -p /opt/resume-matcher
sudo chown $USER:$USER /opt/resume-matcher

# Clone and setup
cd /opt/resume-matcher
git clone <repository-url> .
python -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

# Create production user
sudo useradd -r -s /bin/false resume-matcher
sudo chown -R resume-matcher:resume-matcher /opt/resume-matcher
```

### 3. Configuration Files

**Environment Configuration (`/opt/resume-matcher/.env`):**
```bash
ENVIRONMENT=production
LOG_LEVEL=INFO
CONFIG_DIR=/opt/resume-matcher/config
HOST=0.0.0.0
PORT=8000
WORKERS=4
```

**Production Config (`/opt/resume-matcher/config/production.json`):**
```json
{
  "database": {
    "url": "postgresql://user:password@localhost/resume_matcher"
  },
  "redis": {
    "url": "redis://localhost:6379"
  },
  "logging": {
    "level": "INFO",
    "file": "/var/log/resume-matcher/app.log"
  },
  "security": {
    "secret_key": "your-secret-key-here",
    "cors_origins": ["https://yourdomain.com"]
  }
}
```

### 4. Systemd Service

**Service File (`/etc/systemd/system/resume-matcher.service`):**
```ini
[Unit]
Description=Resume Matcher API
After=network.target

[Service]
Type=exec
User=resume-matcher
Group=resume-matcher
WorkingDirectory=/opt/resume-matcher
Environment=PATH=/opt/resume-matcher/venv/bin
Environment=PYTHONPATH=/opt/resume-matcher
EnvironmentFile=/opt/resume-matcher/.env
ExecStart=/opt/resume-matcher/venv/bin/gunicorn src.api.api:app -c gunicorn.conf.py
ExecReload=/bin/kill -s HUP $MAINPID
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
```

**Gunicorn Configuration (`/opt/resume-matcher/gunicorn.conf.py`):**
```python
import multiprocessing
import os

# Server socket
bind = f"{os.getenv('HOST', '0.0.0.0')}:{os.getenv('PORT', '8000')}"
backlog = 2048

# Worker processes
workers = int(os.getenv('WORKERS', multiprocessing.cpu_count() * 2 + 1))
worker_class = "uvicorn.workers.UvicornWorker"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 50
timeout = 30
keepalive = 2

# Logging
accesslog = "/var/log/resume-matcher/access.log"
errorlog = "/var/log/resume-matcher/error.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'

# Process naming
proc_name = 'resume_matcher'

# Server mechanics
daemon = False
pidfile = '/var/run/resume-matcher.pid'
user = 'resume-matcher'
group = 'resume-matcher'
tmp_upload_dir = None

# SSL (if needed)
# keyfile = '/path/to/keyfile'
# certfile = '/path/to/certfile'
```

### 5. Nginx Configuration

**Nginx Config (`/etc/nginx/sites-available/resume-matcher`):**
```nginx
server {
    listen 80;
    server_name your-domain.com;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;

    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;

    location / {
        limit_req zone=api burst=20 nodelay;

        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;

        # Timeouts
        proxy_connect_timeout 30s;
        proxy_send_timeout 30s;
        proxy_read_timeout 30s;
    }

    # Static files (if any)
    location /static/ {
        alias /opt/resume-matcher/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }

    # Health check
    location /health {
        proxy_pass http://127.0.0.1:8000/health;
        access_log off;
    }
}
```

### 6. SSL Configuration

**Install Certbot:**
```bash
sudo apt-get install certbot python3-certbot-nginx
```

**Get SSL Certificate:**
```bash
sudo certbot --nginx -d your-domain.com
```

### 7. Service Management

```bash
# Enable and start services
sudo systemctl enable resume-matcher
sudo systemctl start resume-matcher

# Enable nginx
sudo systemctl enable nginx
sudo systemctl start nginx

# Check status
sudo systemctl status resume-matcher
sudo systemctl status nginx
```

## Docker Deployment

### 1. Dockerfile

```dockerfile
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create app directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt requirements-prod.txt ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements-prod.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app && \
    chown -R app:app /app
USER app

# Create necessary directories
RUN mkdir -p logs test_reports

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run application
CMD ["gunicorn", "src.api.api:app", "-c", "gunicorn.conf.py"]
```

### 2. Docker Compose

**Development (`docker-compose.yml`):**
```yaml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENVIRONMENT=development
      - LOG_LEVEL=DEBUG
    volumes:
      - .:/app
      - ./logs:/app/logs
    command: uvicorn src.api.api:app --reload --host 0.0.0.0 --port 8000

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=resume_matcher
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

**Production (`docker-compose.prod.yml`):**
```yaml
version: '3.8'

services:
  app:
    build: .
    environment:
      - ENVIRONMENT=production
      - LOG_LEVEL=INFO
    volumes:
      - ./config:/app/config:ro
      - ./logs:/app/logs
    depends_on:
      - redis
      - postgres
    restart: unless-stopped

  nginx:
    image: nginx:alpine
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/nginx.conf:ro
      - ./ssl:/etc/ssl/certs:ro
    depends_on:
      - app
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data
    restart: unless-stopped

  postgres:
    image: postgres:15-alpine
    environment:
      - POSTGRES_DB=resume_matcher
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
```

### 3. Docker Commands

```bash
# Build and run development
docker-compose up --build

# Production deployment
docker-compose -f docker-compose.prod.yml up -d

# View logs
docker-compose logs -f app

# Scale application
docker-compose -f docker-compose.prod.yml up -d --scale app=3
```

## Cloud Deployment

### AWS Deployment

**1. EC2 Instance:**
```bash
# Launch instance with User Data script
#!/bin/bash
yum update -y
yum install -y python3 python3-pip git nginx

# Clone and setup application
cd /opt
git clone <repository-url> resume-matcher
cd resume-matcher
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Setup systemd service (see above)
systemctl enable resume-matcher nginx
systemctl start resume-matcher nginx
```

**2. Application Load Balancer:**
- Create ALB with health checks on `/health`
- Configure SSL termination
- Setup auto-scaling group

**3. RDS Database:**
- PostgreSQL instance
- Multi-AZ deployment for production
- Automated backups

**4. ElastiCache Redis:**
- Redis cluster for caching
- Configure security groups

### Google Cloud Platform

**1. Compute Engine:**
```bash
# Create instance with startup script
gcloud compute instances create resume-matcher \
    --image-family=ubuntu-2004-lts \
    --image-project=ubuntu-os-cloud \
    --metadata-from-file startup-script=startup.sh
```

**2. Cloud SQL:**
```bash
# Create PostgreSQL instance
gcloud sql instances create resume-matcher-db \
    --database-version=POSTGRES_13 \
    --tier=db-f1-micro \
    --region=us-central1
```

### Azure Deployment

**1. App Service:**
```bash
# Create resource group
az group create --name resume-matcher-rg --location eastus

# Create app service plan
az appservice plan create --name resume-matcher-plan \
    --resource-group resume-matcher-rg --sku B1 --is-linux

# Create web app
az webapp create --resource-group resume-matcher-rg \
    --plan resume-matcher-plan --name resume-matcher-app \
    --runtime "PYTHON|3.11"
```

## Configuration Management

### Environment Variables

```bash
# Required
ENVIRONMENT=production|development|staging
LOG_LEVEL=DEBUG|INFO|WARNING|ERROR
CONFIG_DIR=/path/to/config

# Optional
HOST=0.0.0.0
PORT=8000
WORKERS=4
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
SECRET_KEY=your-secret-key
CORS_ORIGINS=["https://domain.com"]
```

### Configuration Files

**Production Configuration Structure:**
```
config/
├── production/
│   ├── resume_fields.json
│   ├── job_fields.json
│   ├── scoring_weights.json
│   ├── plugins.json
│   └── app_config.json
├── staging/
│   └── ...
└── development/
    └── ...
```

### Secrets Management

**Using HashiCorp Vault:**
```python
import hvac

client = hvac.Client(url='https://vault.example.com:8200')
client.token = os.environ['VAULT_TOKEN']

secret = client.secrets.kv.v2.read_secret_version(path='resume-matcher/prod')
db_password = secret['data']['data']['db_password']
```

**Using AWS Secrets Manager:**
```python
import boto3

client = boto3.client('secretsmanager')
secret = client.get_secret_value(SecretId='resume-matcher/prod')
config = json.loads(secret['SecretString'])
```

## Monitoring and Logging

### Application Metrics

**Prometheus Configuration (`prometheus.yml`):**
```yaml
scrape_configs:
  - job_name: 'resume-matcher'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

**Grafana Dashboard:**
- Request rate and latency
- Error rates
- Resource utilization
- Plugin performance

### Log Management

**ELK Stack Configuration:**
```yaml
# Filebeat configuration
filebeat.inputs:
- type: log
  paths:
    - /var/log/resume-matcher/*.log
  fields:
    service: resume-matcher
  fields_under_root: true

output.elasticsearch:
  hosts: ["elasticsearch:9200"]
```

**Structured Logging:**
```python
import structlog

logger = structlog.get_logger()
logger.info("Resume matched",
           resume_id="123",
           job_id="456",
           match_score=0.85)
```

## Security Considerations

### 1. Network Security

```bash
# Firewall rules (UFW)
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw deny 8000/tcp   # Block direct app access
sudo ufw enable
```

### 2. Application Security

**Rate Limiting:**
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

@app.post("/api/v1/match")
@limiter.limit("10/minute")
async def calculate_match(request: Request, ...):
    pass
```

**Input Validation:**
```python
from pydantic import BaseModel, validator

class ResumeCreate(BaseModel):
    name: str
    email: EmailStr

    @validator('name')
    def name_must_be_valid(cls, v):
        if len(v.strip()) < 2:
            raise ValueError('Name too short')
        return v.strip()
```

### 3. Data Protection

```bash
# File permissions
chmod 600 /opt/resume-matcher/.env
chmod 640 /opt/resume-matcher/config/*.json
chown resume-matcher:resume-matcher /opt/resume-matcher/config/*.json

# Log rotation
cat > /etc/logrotate.d/resume-matcher << EOF
/var/log/resume-matcher/*.log {
    daily
    missingok
    rotate 30
    compress
    notifempty
    create 640 resume-matcher resume-matcher
}
EOF
```

## Troubleshooting

### Common Issues

**1. Service Won't Start:**
```bash
# Check logs
sudo journalctl -u resume-matcher -f
tail -f /var/log/resume-matcher/error.log

# Check configuration
python -c "from src.data.config_manager import ConfigurationManager; cm = ConfigurationManager()"

# Check permissions
ls -la /opt/resume-matcher/
```

**2. High Memory Usage:**
```bash
# Monitor memory
htop
cat /proc/$(pgrep -f gunicorn)/status

# Adjust worker count
# In gunicorn.conf.py:
workers = 2  # Reduce workers
```

**3. Database Connection Issues:**
```bash
# Test connection
python -c "import psycopg2; conn = psycopg2.connect('postgresql://...')"

# Check database logs
sudo tail -f /var/log/postgresql/postgresql-*.log
```

### Performance Tuning

**1. Application Optimization:**
```python
# Enable connection pooling
from sqlalchemy import create_engine

engine = create_engine(
    DATABASE_URL,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True
)
```

**2. System Optimization:**
```bash
# Increase file limits
echo "resume-matcher soft nofile 65536" >> /etc/security/limits.conf
echo "resume-matcher hard nofile 65536" >> /etc/security/limits.conf

# Optimize kernel parameters
echo "net.core.somaxconn = 1024" >> /etc/sysctl.conf
echo "net.ipv4.tcp_max_syn_backlog = 1024" >> /etc/sysctl.conf
sysctl -p
```

### Backup and Recovery

**Database Backup:**
```bash
#!/bin/bash
# backup.sh
pg_dump -h localhost -U user resume_matcher > \
    backup_$(date +%Y%m%d_%H%M%S).sql
aws s3 cp backup_*.sql s3://backup-bucket/
```

**Configuration Backup:**
```bash
#!/bin/bash
# config-backup.sh
tar -czf config_backup_$(date +%Y%m%d).tar.gz config/
aws s3 cp config_backup_*.tar.gz s3://config-backups/
```

**Recovery Process:**
```bash
# Restore database
psql -h localhost -U user -d resume_matcher < backup_20240115_120000.sql

# Restore configuration
tar -xzf config_backup_20240115.tar.gz
sudo systemctl restart resume-matcher
```

This deployment guide provides comprehensive instructions for deploying the Resume Matcher system across different environments and platforms. Choose the deployment method that best fits your infrastructure requirements and scaling needs.