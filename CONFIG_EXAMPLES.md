# Configuration Examples

## Development Environment

Create `.env.development`:
```env
DB_HOST=localhost
DB_NAME=traffic_violations_dev
DB_USER=postgres
DB_PASSWORD=dev_password
DB_PORT=5432
FLASK_ENV=development
FLASK_DEBUG=True
```

Run:
```bash
python app.py
```

---

## Production Environment

Create `.env.production`:
```env
DB_HOST=prod-db.example.com
DB_NAME=traffic_violations_prod
DB_USER=traffic_user
DB_PASSWORD=<strong_random_password>
DB_PORT=5432
FLASK_ENV=production
FLASK_DEBUG=False
```

Run with Gunicorn:
```bash
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

---

## Docker Environment

The `docker-compose.yml` automatically configures:
- PostgreSQL: localhost:5432
- API: localhost:5000
- Database: traffic_violations
- User: postgres
- Password: postgres

To change, edit `docker-compose.yml`:
```yaml
services:
  db:
    environment:
      POSTGRES_PASSWORD: your_secure_password
  app:
    environment:
      DB_PASSWORD: your_secure_password
```

---

## AWS Deployment

### RDS PostgreSQL

Update `.env`:
```env
DB_HOST=your-instance.rds.amazonaws.com
DB_NAME=traffic_violations
DB_USER=postgres
DB_PASSWORD=your_rds_password
DB_PORT=5432
```

### EC2 + Load Balancer

1. Deploy with Gunicorn + Nginx
2. Configure security groups:
   - Port 80 (HTTP)
   - Port 443 (HTTPS)
   - Port 5432 (PostgreSQL from app only)

### S3 for Proof Images

Modify `app.py` to use boto3 for S3 storage instead of local filesystem.

---

## Google Cloud Deployment

### Cloud SQL + App Engine

1. Create Cloud SQL PostgreSQL instance
2. Update `.env` with Cloud SQL proxy connection

### Cloud Storage for Images

Replace local `proofs/` with Cloud Storage bucket.

---

## Azure Deployment

### Azure Database for PostgreSQL

Update `.env`:
```env
DB_HOST=your-server.postgres.database.azure.com
DB_USER=postgres@your-server
DB_PASSWORD=your_password
```

### Azure App Service

Deploy container using `Dockerfile`.

---

## Kubernetes Deployment

Create `k8s-deployment.yaml`:
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: traffic-violations-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: traffic-violations
  template:
    metadata:
      labels:
        app: traffic-violations
    spec:
      containers:
      - name: api
        image: traffic-violations:latest
        ports:
        - containerPort: 5000
        env:
        - name: DB_HOST
          valueFrom:
            configMapKeyRef:
              name: traffic-config
              key: db-host
        - name: DB_PASSWORD
          valueFrom:
            secretKeyRef:
              name: traffic-secrets
              key: db-password
        resources:
          requests:
            memory: "1Gi"
            cpu: "500m"
          limits:
            memory: "2Gi"
            cpu: "1000m"
```

Deploy:
```bash
kubectl apply -f k8s-deployment.yaml
```

---

## Multi-GPU Setup

For servers with multiple GPUs, update `app.py`:

```python
import torch
from concurrent.futures import ThreadPoolExecutor

device_count = torch.cuda.device_count()
devices = [torch.device(f'cuda:{i}') for i in range(device_count)]
executor = ThreadPoolExecutor(max_workers=device_count)

# Load models on different GPUs
models = [YOLO('yolov8l.pt').to(devices[i]) for i in range(device_count)]
```

---

## High-Traffic Configuration

For handling 1000+ requests/minute:

### PostgreSQL Optimization
```sql
-- Increase connection pool
ALTER SYSTEM SET max_connections = 500;
ALTER SYSTEM SET shared_buffers = '1GB';
ALTER SYSTEM SET effective_cache_size = '4GB';
```

### Flask Configuration
```python
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.pool import QueuePool

app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'poolclass': QueuePool,
    'pool_size': 50,
    'pool_recycle': 3600,
    'max_overflow': 100,
}
```

### Load Balancer (Nginx)
```nginx
upstream api_backend {
    least_conn;
    server api1.local:5000;
    server api2.local:5000;
    server api3.local:5000;
}

server {
    location / {
        proxy_pass http://api_backend;
        proxy_http_version 1.1;
        proxy_set_header Connection "";
        proxy_buffering off;
    }
}
```

---

## Monitoring & Logging

### Prometheus Metrics

Add to `app.py`:
```python
from prometheus_client import Counter, Histogram, generate_latest

violations_detected = Counter('violations_detected', 'Total violations detected')
processing_time = Histogram('processing_time_seconds', 'Video processing time')

@app.route('/metrics')
def metrics():
    return generate_latest()
```

### ELK Stack (Elasticsearch, Logstash, Kibana)

Send logs to ELK:
```python
import logging
from pythonjsonlogger import jsonlogger

handler = logging.FileHandler('app.log')
formatter = jsonlogger.JsonFormatter()
handler.setFormatter(formatter)
logger.addHandler(handler)
```

---

## Security Configuration

### SSL/TLS

```python
from flask_talisman import Talisman

Talisman(app, force_https=True)
```

### Rate Limiting

```python
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

limiter = Limiter(app, key_func=get_remote_address)

@app.route('/api/violations/detect', methods=['POST'])
@limiter.limit("10 per minute")
def detect_violations():
    # ...
```

### CORS

```python
from flask_cors import CORS

CORS(app, resources={
    r"/api/*": {
        "origins": ["https://yourdomain.com"],
        "methods": ["GET", "POST"],
        "allow_headers": ["Content-Type"]
    }
})
```

---

## Caching Configuration

### Redis Cache

```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'redis'})

@app.route('/api/statistics')
@cache.cached(timeout=300)
def get_statistics():
    # ...
```

---

## Database Migration

### Alembic Setup

```bash
pip install alembic
alembic init migrations
```

Update `migrations/env.py` to use your models, then:

```bash
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```

---

**Choose the configuration that matches your deployment environment!**
