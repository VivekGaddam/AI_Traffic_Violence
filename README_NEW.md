# Indian Traffic Violation Detection System

A modern backend system that detects traffic violations from video footage and returns structured JSON data with proof images and fine details.

## Features

- **Video Upload & Processing**: Upload video files for violation detection
- **Multi-violation Detection**:
  - Helmet violations (motorcycles/bikes)
  - Seatbelt violations (cars)
  - Speed violations
  - Overtaking violations
  - Wrong direction violations

- **License Plate Recognition**: OCR-based plate detection with fallback to realistic Indian plates
- **PostgreSQL Integration**: Persistent storage of violations and license plate records
- **Proof Images**: Generates proof images with violation highlighting
- **JSON API**: RESTful API for all operations
- **Statistics & History**: Track violations by plate and get comprehensive statistics

## Prerequisites

- Python 3.8+
- PostgreSQL 12+
- CUDA (optional, for GPU acceleration)

## Installation

### 1. Install PostgreSQL

```bash
# Ubuntu/Debian
sudo apt-get install postgresql postgresql-contrib

# Start PostgreSQL service
sudo systemctl start postgresql
```

### 2. Setup Database

```bash
chmod +x setup_postgres.sh
./setup_postgres.sh
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

Edit `.env` file with your PostgreSQL credentials:

```env
DB_HOST=localhost
DB_NAME=traffic_violations
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432
```

## Running the Application

```bash
python app.py
```

The API will be available at `http://localhost:5000`

## API Endpoints

### 1. Health Check
```
GET /health
```

### 2. Detect Violations (Main Endpoint)
```
POST /api/violations/detect
Content-Type: multipart/form-data

Body:
- video: (binary video file)

Response:
{
    "status": "success",
    "violations_detected": 5,
    "total_fine": 12500,
    "violations": [
        {
            "violation_id": "uuid",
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

### 3. Get Violation History
```
GET /api/violations/history?plate=DL-01-AB-1234

Response:
{
    "license_plate": "DL-01-AB-1234",
    "violation_count": 3,
    "total_fines": 4500,
    "violations": [...]
}
```

### 4. Get Violation Details
```
GET /api/violations/{violation_id}

Response:
{
    "violation_id": "uuid",
    "vehicle_type": "motorcycle",
    "license_plate": "DL-01-AB-1234",
    "violation_type": "no_helmet",
    "fine_amount": 1500,
    "timestamp": "2024-04-21T10:30:00",
    ...
}
```

### 5. Get Proof Image
```
GET /api/proof/{filename}

Returns: JPEG image file
```

### 6. Get Statistics
```
GET /api/statistics

Response:
{
    "total_violations": 250,
    "total_fines_collected": 625000,
    "unique_vehicles": 180,
    "violations_by_type": {
        "no_helmet": 120,
        "no_seatbelt": 80,
        "speeding": 30,
        "overtaking": 15,
        "wrong_direction": 5
    }
}
```

## Violation Types & Fines (Indian Standards)

| Violation | Fine (INR) | Detection Method |
|-----------|-----------|------------------|
| No Helmet | 1,500 | Helmet detection model |
| No Seatbelt | 1,000 | Seatbelt detection model |
| Speeding | 2,000 | Speed estimation |
| Overtaking | 2,500 | Motion tracking |
| Wrong Direction | 5,000 | Direction analysis |

## License Plate Recognition

- **Primary**: EasyOCR (English & Hindi support)
- **Fallback**: Generates realistic Indian license plates if OCR fails
- **Format**: State-Code (DL, MH, etc) - District - Category - Serial Number
  - Example: `DL-01-AB-1234`

## Database Schema

### traffic_violations table
```sql
- id (SERIAL PRIMARY KEY)
- violation_id (UUID UNIQUE)
- vehicle_type (VARCHAR)
- license_plate (VARCHAR)
- violation_type (VARCHAR)
- fine_amount (INTEGER)
- timestamp (TIMESTAMP)
- location (VARCHAR)
- proof_image_path (VARCHAR)
- video_path (VARCHAR)
- confidence (FLOAT)
- status (VARCHAR)
```

### license_plates table
```sql
- id (SERIAL PRIMARY KEY)
- plate_number (VARCHAR UNIQUE)
- first_detected (TIMESTAMP)
- violation_count (INTEGER)
- vehicle_type (VARCHAR)
- total_fines (INTEGER)
```

## Models Used

- **Vehicle Detection**: YOLOv8l.pt (Large)
- **Helmet Detection**: seat_belt_5.pt (Custom trained)
- **License Plate**: plat_license.pt (Custom trained)

## Directory Structure

```
.
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── .env                   # Configuration file
├── setup_postgres.sh      # Database setup script
├── uploads/               # Uploaded videos
├── proofs/                # Generated proof images
├── yolov8l.pt            # Vehicle detection model
├── seat_belt_5.pt        # Helmet detection model
├── plat_license.pt       # License plate model
└── README.md
```

## Usage Example

```bash
# Upload a video for violation detection
curl -X POST -F "video=@traffic_video.mp4" http://localhost:5000/api/violations/detect

# Get history for a vehicle
curl http://localhost:5000/api/violations/history?plate=DL-01-AB-1234

# Get overall statistics
curl http://localhost:5000/api/statistics
```

## Performance Notes

- Video processing speed depends on:
  - Video resolution (720p recommended)
  - Video duration
  - GPU availability
  - Frame processing interval (currently 2 seconds)

- **Typical Processing Time**:
  - 1-minute video: 30-60 seconds
  - 5-minute video: 150-300 seconds

## Troubleshooting

### Database Connection Failed
- Check PostgreSQL is running: `sudo systemctl status postgresql`
- Verify credentials in `.env` file
- Ensure database is created: `sudo -u postgres psql -l`

### Models Not Loading
- Ensure `.pt` files exist in project root
- Check disk space for model files
- Verify YOLO installation: `python -c "from ultralytics import YOLO"`

### Poor Plate Recognition
- The system automatically falls back to realistic Indian plates
- For better accuracy, provide clear, well-lit video
- Consider re-training models with your camera feed

## Contributing

To improve violation detection:
1. Collect more training data
2. Fine-tune models on your specific use case
3. Update model paths in `app.py`

## License

Proprietary - Indian Traffic Management System

## Support

For issues and support, contact: [your-email@example.com]
