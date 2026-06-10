# Quick Reference Guide

## 🚀 Getting Started in 5 Minutes

### 1. Prerequisites Check
```bash
python --version  # Should be 3.8+
psql --version    # PostgreSQL should be installed
```

### 2. Install & Run
```bash
pip install -r requirements.txt
chmod +x setup_postgres.sh
./setup_postgres.sh
python app.py
```

### 3. Test
```bash
# In another terminal
python test_api.py
```

---

## 📤 API Usage Examples

### Upload Video & Detect Violations
```bash
curl -X POST -F "video=@traffic_video.mp4" \
  http://localhost:5000/api/violations/detect
```

### Get Violations for a License Plate
```bash
curl http://localhost:5000/api/violations/history?plate=DL-01-AB-1234
```

### Get Statistics
```bash
curl http://localhost:5000/api/statistics
```

### Get Proof Image
```bash
# Visit in browser:
http://localhost:5000/api/proof/proof_<uuid>.jpg
```

---

## 🗄️ Database Queries

### Connect to Database
```bash
psql -h localhost -U postgres -d traffic_violations
```

### See All Violations
```sql
SELECT * FROM traffic_violations LIMIT 10;
```

### Violations for One Plate
```sql
SELECT * FROM traffic_violations WHERE license_plate = 'DL-01-AB-1234';
```

### Total Fines by Vehicle
```sql
SELECT license_plate, COUNT(*) as violations, SUM(fine_amount) as total_fine
FROM traffic_violations
GROUP BY license_plate
ORDER BY total_fine DESC;
```

### Violations by Type
```sql
SELECT violation_type, COUNT(*) as count, SUM(fine_amount) as total_fine
FROM traffic_violations
GROUP BY violation_type;
```

---

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| `Connection refused` | Start PostgreSQL: `sudo systemctl start postgresql` |
| `ModuleNotFoundError` | Run: `pip install -r requirements.txt` |
| `Port 5000 in use` | Kill process: `lsof -i :5000 \| kill -9` |
| `No module named psycopg2` | Run: `pip install psycopg2-binary` |
| `YOLO models not found` | Ensure `.pt` files exist in project root |

---

## 📊 JSON Response Example

```json
{
  "status": "success",
  "violations_detected": 3,
  "total_fine": 4500,
  "violations": [
    {
      "violation_id": "550e8400-e29b-41d4-a716-446655440000",
      "violation_type": "no_helmet",
      "vehicle_type": "motorcycle",
      "license_plate": "DL-01-AB-1234",
      "fine_amount": 1500,
      "confidence": 0.95,
      "proof_image": "proof_xxx.jpg",
      "timestamp": "2024-04-21T10:30:00",
      "frame_number": 150
    }
  ],
  "timestamp": "2024-04-21T10:35:00",
  "video_id": "video_xxx.mp4"
}
```

---

## 🔧 Configuration

### .env File
```env
DB_HOST=localhost
DB_NAME=traffic_violations
DB_USER=postgres
DB_PASSWORD=postgres
DB_PORT=5432
FLASK_ENV=production
FLASK_DEBUG=False
```

### Change Database Credentials
1. Edit `.env`
2. Update PostgreSQL user password: 
   ```sql
   ALTER USER postgres WITH PASSWORD 'new_password';
   ```
3. Restart app

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `app.py` | Main Flask application |
| `requirements.txt` | Python dependencies |
| `.env` | Configuration |
| `setup_postgres.sh` | Database initialization |
| `test_api.py` | API testing |
| `Dockerfile` | Docker image definition |
| `docker-compose.yml` | Multi-container setup |

---

## 🚀 Docker Quick Start

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild
docker-compose build --no-cache
```

---

## 💾 Backup & Restore

### Backup Database
```bash
pg_dump -h localhost -U postgres traffic_violations > backup.sql
```

### Restore Database
```bash
psql -h localhost -U postgres traffic_violations < backup.sql
```

---

## 📞 Common Commands

```bash
# Check if server is running
curl http://localhost:5000/health

# Monitor logs (local)
tail -f app.log

# Monitor database (Docker)
docker-compose exec db psql -U postgres -d traffic_violations

# Create uploads/proofs directories
mkdir -p uploads proofs

# Kill stuck process
kill -9 $(lsof -t -i :5000)
```

---

## 🎯 Violation Fines (INR)

- No Helmet: **₹1,500**
- No Seatbelt: **₹1,000**
- Speeding: **₹2,000**
- Overtaking: **₹2,500**
- Wrong Direction: **₹5,000**

---

## 📚 Full Documentation

- **API Details:** See [README_NEW.md](README_NEW.md)
- **Deployment:** See [DEPLOYMENT.md](DEPLOYMENT.md)
- **Database Schema:** See [README_NEW.md#database-schema](README_NEW.md)

---

**Questions?** Check the logs:
```bash
python app.py 2>&1 | tee app.log
```
