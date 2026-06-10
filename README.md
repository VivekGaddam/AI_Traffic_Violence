# Indian Traffic Violation Detection System - Backend API

This is the modernized Flask backend API for detecting traffic violations from video feeds and storing violation records in PostgreSQL.

## ⚡ Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Setup PostgreSQL database
chmod +x setup_postgres.sh
./setup_postgres.sh

# 3. Configure environment
# Edit .env with your PostgreSQL credentials

# 4. Run the server
python app.py

# 5. Test the API
python test_api.py
```

## 🎯 Main Endpoint

**Upload Video:** `POST /api/violations/detect`

Upload video → Get JSON with violations, proof images, and fines

## 📚 Complete Documentation

See [README_NEW.md](README_NEW.md) for:
- ✓ Complete API reference (6 endpoints)
- ✓ Installation & setup guide
- ✓ PostgreSQL database schema
- ✓ Violation types & Indian fines
- ✓ License plate recognition system
- ✓ Usage examples & cURL commands
- ✓ Troubleshooting guide

## ✨ Features

✅ Video processing for traffic violations  
✅ Helmet detection (motorcycles)  
✅ Seatbelt detection (cars)  
✅ License plate recognition with OCR  
✅ Fallback to realistic Indian plates  
✅ Proof images with violation highlighting  
✅ PostgreSQL database integration  
✅ RESTful JSON API responses  
✅ Violation history & statistics  
✅ Fines calculation (Indian standards)

## 🤖 Models

- **YOLOv8l**: Vehicle detection and classification
- **seat_belt_5.pt**: Helmet/seatbelt detection
- **plat_license.pt**: License plate detection
- **EasyOCR**: License plate text recognition (English & Hindi)

## 📋 Detected Violations

| Violation | Fine (₹) |
|-----------|----------|
| No Helmet | 1,500 |
| No Seatbelt | 1,000 |
| Speeding | 2,000 |
| Overtaking | 2,500 |
| Wrong Direction | 5,000 |

## 🗄️ Database

**PostgreSQL** with 2 main tables:
- `traffic_violations`: Stores detected violations with proof images
- `license_plates`: Tracks plates and total fines

## 🚀 Deploy

```bash
# Development
python app.py

# Production (with Gunicorn)
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## 📁 Project Structure

```
.
├── app.py                    # Main Flask application
├── requirements.txt          # Python dependencies
├── .env                      # Configuration (PostgreSQL credentials)
├── setup_postgres.sh         # Database setup script
├── test_api.py               # API testing script
├── README_NEW.md             # Full documentation
├── uploads/                  # Uploaded videos
├── proofs/                   # Generated proof images
└── *.pt                      # Pre-trained YOLO models
```

## 🔧 Configuration

Edit `.env`:
```env
DB_HOST=localhost
DB_NAME=traffic_violations
DB_USER=postgres
DB_PASSWORD=your_password
DB_PORT=5432
```

---

**For detailed API documentation and examples, see [README_NEW.md](README_NEW.md)**


## 🚀 Installation & Setup

### 1️⃣ **Download Full Directory**
📥 Download the full directory containing `.exe` files and dependencies from Google Drive:

[🔗 Download Directory](https://drive.google.com/file/d/1zEBnQUcYz4C9ExlL_4W57DHypXcI55RV/view?usp=drivesdk)

This directory includes all necessary files and is ready to run directly.

### 2️⃣ **Running the Application**

| File         | Function                                  |
|-------------|-------------------------------------------|
| `main.exe`  | Runs the traffic violation detection system |
| `server.exe`| Starts the local web interface for monitoring |

### 3️⃣ **Important Notes**
📌 The GitHub repository only contains the source code and **does not** include `.exe` files. Download the full package from Google Drive.

### 4️⃣ **System Requirements**

✅ **VGA**: Graphics card with **8GB VRAM** or more recommended.  
✅ **RAM**: Minimum **16GB RAM** suggested for optimal performance.  

### 5️⃣ **Troubleshooting**

⚠ **File Size Limitations**: Certain files are too large for GitHub; the full package is available via Google Drive.

---

## 🎬 Running Instructions

### 🔹 Running `main.exe`

#### 📡 Displaying IP Camera
```bash
https://<IP_ADDRESS>:<PORT>/<STREAM_PATH>
```

#### 📡 Displaying Hikvision Camera (RTSP)
```bash
rtsp://<USERNAME>:<PASSWORD>@<IP_ADDRESS>:<PORT>/<STREAM_PATH>
```

#### ▶ Running Default Video
```bash
./cctv example/5.mp4
```
- Press **Connect to Camera** to start.
- Press again to **stop**.

#### 🎯 Setting Custom Video
1. **Remove all areas**: Press **Undo Area** until cleared.
2. **Create new monitoring areas**:
   - **POINT_A** → Marks vehicle’s start position.
   - **POINT_B** → Marks vehicle’s end position for speed measurement.
   - **LEFT** → Defines left lane for wrong-way detection.
   - **RIGHT** → Defines right lane for wrong-way detection.

📷 **Example Area Setup:**  
![Example Area Setup](https://drive.google.com/uc?id=1lrbDVIgVlaDQztWEwS24pkGwOQpgqnUP)

---

### 🔹 Running `server.exe`
- **Username**: `admin`  
- **Password**: `admin`

📌 **Ensure** `server.exe` is running for web-based monitoring and logging of detected violations.
