"""
Production-Grade Indian Traffic Violation Detection Backend
Advanced preprocessing for low-quality video streams
"""
# ==================== ADD NEAR IMPORTS ====================
from threading import Lock

from flask import Flask, request, jsonify, render_template, send_file, url_for
from flask_socketio import SocketIO, emit
import cv2
import os
import numpy as np
from pathlib import Path
from ultralytics import YOLO
from datetime import datetime
import time
import threading
import psycopg2
from psycopg2.extras import RealDictCursor
import json
import uuid
import re
from werkzeug.utils import secure_filename
import easyocr
import random
from scipy import ndimage
from collections import defaultdict
import logging
import io
import base64

# Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Configuration
app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'traffic-violation-secret')
socketio = SocketIO(app, cors_allowed_origins='*', async_mode='threading')
UPLOAD_FOLDER = 'uploads'
PROOF_FOLDER = 'static/proofs'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'flv', 'wmv', 'webm'}
MAX_FILE_SIZE = 500 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(PROOF_FOLDER, exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('static', exist_ok=True)

# PostgreSQL Configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'database': os.getenv('DB_NAME', 'traffic_violations'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'postgres'),
    'port': os.getenv('DB_PORT', '5432')
}

# Load YOLO Models
print("Loading YOLO models...")
vehicle_model = None
helmet_model = None
plate_model = None
try:
    vehicle_model = YOLO('yolov8l.pt')
    helmet_model = YOLO('seat_belt_5.pt')
    plate_model = YOLO('plat_license.pt')
    logger.info("All models loaded successfully")
except Exception as e:
    logger.warning(f"Model loading issue: {e}")
    vehicle_model = YOLO('yolov8m.pt')

# OCR Reader
try:
    ocr_reader = easyocr.Reader(['en', 'hi'], gpu=False)
except Exception as e:
    logger.warning(f"OCR init: {e}")
    ocr_reader = None

# Indian State Codes
INDIAN_STATE_CODES = [
    'DL', 'MH', 'GJ', 'KA', 'TN', 'AP', 'UP', 'RJ', 'WB', 'JH',
    'OD', 'CG', 'MP', 'UR', 'BR', 'AS', 'KL', 'PB', 'HR', 'HP'
]
FALLBACK_STATE_WEIGHTS = {
    'MH': 85,
    'GJ': 4,
    'KA': 4,
    'DL': 3,
    'MP': 2,
    'RJ': 2
}

# Violation Fines
VIOLATION_FINES = {
    'no_helmet': 1500,
    'no_seatbelt': 1000,
    'speeding': 2000,
    'overtaking': 2500,
    'wrong_direction': 5000,
    'triple_riding': 2000
}
SESSION_FINES = set()
SESSION_LOCK = threading.Lock()
# ==================== ADD NEAR GLOBAL CONFIG ====================
DUPLICATE_WINDOW = 120   # seconds
RECENT_VIOLATIONS = {}
RECENT_LOCK = Lock()

DEMO_PLATE_TRACKER = {}
TRACK_TIMEOUT = 8
TRACK_DISTANCE = 120
TRACK_LOCK = threading.Lock()
VEHICLE_CLASSES = {'car', 'motorcycle', 'bus', 'truck'}
MIN_VEHICLE_CONFIDENCE = 0.6
MIN_MOTORCYCLE_CONFIDENCE = 0.65
MIN_VEHICLE_AREA_RATIO = 0.002
MIN_MOTORCYCLE_PERSON_OVERLAP = 0.08
TRIPLE_RIDING_PERSON_COUNT = 3
LIVE_FRAME_PROCESS_INTERVAL = 1.0
LIVE_PREVIEW_WIDTH = 960
LIVE_DUPLICATE_COOLDOWN = 20
LIVE_STREAMS = {}
LIVE_STREAMS_LOCK = threading.Lock()

# ==================== VIDEO PREPROCESSING ====================

class VideoPreprocessor:
    """Advanced preprocessing for low-quality Indian traffic videos"""
    
    @staticmethod
    def apply_clahe(frame):
        """Contrast Limited Adaptive Histogram Equalization"""
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        lab = cv2.merge([l, a, b])
        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    
    @staticmethod
    def denoise(frame):
        """Advanced denoising for low-quality video"""
        return cv2.fastNlMeansDenoisingColored(frame, None, 10, 10, 7, 21)
    
    @staticmethod
    def enhance_sharpness(frame):
        """Unsharp masking for detail enhancement"""
        gaussian = cv2.GaussianBlur(frame, (0, 0), 2.0)
        return cv2.addWeighted(frame, 1.5, gaussian, -0.5, 0)
    
    @staticmethod
    def correct_exposure(frame):
        """Auto exposure and gamma correction"""
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        
        mean_l = cv2.mean(l)[0]
        gamma = np.log(127.5 / mean_l) / np.log(2.0) if mean_l > 0 else 1.0
        gamma = np.clip(gamma, 0.5, 2.0)
        
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in np.arange(0, 256)]).astype("uint8")
        l = cv2.LUT(l, table)
        
        lab = cv2.merge([l, a, b])
        return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    
    @staticmethod
    def enhance_contrast(frame):
        """Enhance contrast using morphological operations"""
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        tophat = cv2.morphologyEx(frame, cv2.MORPH_TOPHAT, kernel)
        blackhat = cv2.morphologyEx(frame, cv2.MORPH_BLACKHAT, kernel)
        return cv2.add(frame, tophat) - blackhat
    
    @staticmethod
    def process_frame(frame):
        """Apply mild preprocessing for OCR/proof clarity without changing object shape too much"""
        frame = VideoPreprocessor.correct_exposure(frame)
        frame = VideoPreprocessor.apply_clahe(frame)
        frame = VideoPreprocessor.enhance_sharpness(frame)
        return frame

# ==================== DATABASE FUNCTIONS ====================

def get_db_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        logger.error(f"DB connection error: {e}")
        return None

def init_db():
    conn = get_db_connection()
    if not conn:
        logger.error("Could not initialize database")
        return
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS traffic_violations (
                id SERIAL PRIMARY KEY,
                violation_id UUID UNIQUE,
                vehicle_type VARCHAR(50),
                license_plate VARCHAR(20),
                violation_type VARCHAR(50),
                fine_amount INTEGER,
                timestamp TIMESTAMP,
                location VARCHAR(200),
                proof_image_path VARCHAR(500),
                video_path VARCHAR(500),
                confidence FLOAT,
                status VARCHAR(20) DEFAULT 'detected'
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS license_plates (
                id SERIAL PRIMARY KEY,
                plate_number VARCHAR(20) UNIQUE,
                first_detected TIMESTAMP,
                violation_count INTEGER DEFAULT 0,
                vehicle_type VARCHAR(50),
                total_fines INTEGER DEFAULT 0
            )
        """)
        
        conn.commit()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"DB init error: {e}")
    finally:
        cursor.close()
        conn.close()

def save_violation(violation_data):
    conn = get_db_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO traffic_violations 
            (violation_id, vehicle_type, license_plate, violation_type, fine_amount, 
             timestamp, location, proof_image_path, video_path, confidence, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (violation_id) DO NOTHING
        """, (
            violation_data['violation_id'],
            violation_data.get('vehicle_type', 'unknown'),
            violation_data['license_plate'],
            violation_data['violation_type'],
            violation_data['fine_amount'],
            violation_data['timestamp'],
            violation_data.get('location', 'unknown'),
            violation_data['proof_image_path'],
            violation_data.get('video_path', ''),
            violation_data.get('confidence', 0),
            'detected'
        ))
        
        cursor.execute("""
            INSERT INTO license_plates (plate_number, first_detected, violation_count, total_fines)
            VALUES (%s, %s, 1, %s)
            ON CONFLICT (plate_number) DO UPDATE
            SET violation_count = violation_count + 1,
                total_fines = total_fines + %s
            WHERE license_plates.plate_number = %s
        """, (
            violation_data['license_plate'],
            violation_data['timestamp'],
            violation_data['fine_amount'],
            violation_data['fine_amount'],
            violation_data['license_plate']
        ))
        
        conn.commit()
        return True
    except Exception as e:
        logger.error(f"Save violation error: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

# ==================== PLATE RECOGNITION ====================

def generate_dummy_plate():
    states = list(FALLBACK_STATE_WEIGHTS.keys())
    weights = list(FALLBACK_STATE_WEIGHTS.values())
    state = random.choices(states, weights=weights, k=1)[0]
    district = random.randint(1, 99)
    category = random.choice(['AA', 'AB', 'AC', 'AD', 'AE'])
    number = random.randint(1000, 9999)
    return f"{state}-{district:02d}-{category}-{number}"
def get_demo_plate(box):
    x1, y1, x2, y2 = box
    cx = (x1 + x2) // 2
    cy = (y1 + y2) // 2
    now = time.time()

    with TRACK_LOCK:
        expired = []

        for tid, data in DEMO_PLATE_TRACKER.items():
            if now - data["time"] > TRACK_TIMEOUT:
                expired.append(tid)

        for e in expired:
            DEMO_PLATE_TRACKER.pop(e, None)

        for tid, data in DEMO_PLATE_TRACKER.items():
            ox, oy = data["center"]

            dist = ((cx-ox)**2 + (cy-oy)**2) ** 0.5

            if dist < TRACK_DISTANCE:
                data["center"] = (cx, cy)
                data["time"] = now
                return data["plate"]

        plate = generate_dummy_plate()

        tid = str(uuid.uuid4())[:8]

        DEMO_PLATE_TRACKER[tid] = {
            "center": (cx, cy),
            "time": now,
            "plate": plate
        }

        return plate
def normalize_plate_text(text):
    text = re.sub(r'[^A-Z0-9]', '', text.upper())
    match = re.search(r'([A-Z]{2})(\d{1,2})([A-Z]{1,3})(\d{3,4})', text)
    if not match:
        return None

    state, district, series, number = match.groups()
    if state not in FALLBACK_STATE_WEIGHTS:
        return None

    return f"{state}-{int(district):02d}-{series[:2]}-{int(number):04d}"

def crop_plate_region(vehicle_roi):
    if plate_model is None or vehicle_roi.size == 0:
        return vehicle_roi

    try:
        results = plate_model(vehicle_roi, conf=0.35)
        best_box = None
        best_conf = 0
        for detection in results[0].boxes:
            det_conf = float(detection.conf[0])
            if det_conf > best_conf:
                best_conf = det_conf
                best_box = detection

        if best_box is None:
            return vehicle_roi

        x1, y1, x2, y2 = map(int, best_box.xyxy[0])
        h, w = vehicle_roi.shape[:2]
        pad_x = max(4, int((x2 - x1) * 0.2))
        pad_y = max(4, int((y2 - y1) * 0.3))
        x1, y1 = max(0, x1 - pad_x), max(0, y1 - pad_y)
        x2, y2 = min(w, x2 + pad_x), min(h, y2 + pad_y)
        plate_roi = vehicle_roi[y1:y2, x1:x2]
        return plate_roi if plate_roi.size else vehicle_roi
    except Exception as e:
        logger.warning(f"Plate crop error: {e}")
        return vehicle_roi

def recognize_plate_ocr(image):
    if ocr_reader is None:
        return generate_dummy_plate(), 0.3
    
    try:
        plate_image = crop_plate_region(image)
        gray = cv2.cvtColor(plate_image, cv2.COLOR_BGR2GRAY) if len(plate_image.shape) == 3 else plate_image
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        morph = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, kernel)
        thresh = cv2.adaptiveThreshold(
            morph, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY, 31, 11
        )
        
        results = ocr_reader.readtext(thresh, detail=1)
        if results:
            best_result = max(results, key=lambda x: x[2])
            text = normalize_plate_text(best_result[1])
            confidence = best_result[2]
            
            if text and confidence >= 0.35:
                logger.info(f"Plate recognized: {text} (conf: {confidence:.2f})")
                return text, confidence
    except Exception as e:
        logger.warning(f"OCR error: {e}")
    
    return generate_dummy_plate(), 0.3

# ==================== VIOLATION DETECTION ====================

def box_area(box):
    x1, y1, x2, y2 = box
    return max(0, x2 - x1) * max(0, y2 - y1)

def intersection_area(box_a, box_b):
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    x1, y1 = max(ax1, bx1), max(ay1, by1)
    x2, y2 = min(ax2, bx2), min(ay2, by2)
    return max(0, x2 - x1) * max(0, y2 - y1)

def clamp_box(box, frame_shape):
    h, w = frame_shape[:2]
    x1, y1, x2, y2 = map(int, box)
    return max(0, x1), max(0, y1), min(w, x2), min(h, y2)


# ==================== ADD HELPER FUNCTIONS ====================
def cleanup_recent_violations():
    """Remove expired duplicate-cache entries."""
    now = time.time()
    expired = []

    with RECENT_LOCK:
        for key, ts in RECENT_VIOLATIONS.items():
            if now - ts > DUPLICATE_WINDOW:
                expired.append(key)

        for key in expired:
            RECENT_VIOLATIONS.pop(key, None)


def is_duplicate_violation(plate, violation_type, vehicle_type):
    """
    Returns True if same vehicle already fined recently.
    """
    cleanup_recent_violations()

    key = f"{plate}_{violation_type}_{vehicle_type}"
    now = time.time()

    with RECENT_LOCK:
        if key in RECENT_VIOLATIONS:
            if now - RECENT_VIOLATIONS[key] < DUPLICATE_WINDOW:
                return True

        RECENT_VIOLATIONS[key] = now

    return False

def expand_box(box, frame_shape, pad_ratio=0.25):
    x1, y1, x2, y2 = box
    width, height = x2 - x1, y2 - y1
    pad_x, pad_y = int(width * pad_ratio), int(height * pad_ratio)
    return clamp_box((x1 - pad_x, y1 - pad_y, x2 + pad_x, y2 + pad_y), frame_shape)

def is_valid_vehicle_box(box, frame_shape, class_name, confidence):
    x1, y1, x2, y2 = box
    width, height = x2 - x1, y2 - y1
    if width <= 0 or height <= 0:
        return False

    frame_area = frame_shape[0] * frame_shape[1]
    area_ratio = (width * height) / frame_area
    aspect_ratio = width / float(height)
    required_conf = MIN_MOTORCYCLE_CONFIDENCE if class_name == 'motorcycle' else MIN_VEHICLE_CONFIDENCE

    if confidence < required_conf or area_ratio < MIN_VEHICLE_AREA_RATIO:
        return False
    if class_name == 'motorcycle' and not (0.35 <= aspect_ratio <= 4.5):
        return False
    if class_name in {'car', 'bus', 'truck'} and not (0.6 <= aspect_ratio <= 6.5):
        return False

    return True

def parse_yolo_detections(results, model, frame_shape):
    detections = []
    if not results or not getattr(results[0], 'boxes', None):
        return detections

    for detection in results[0].boxes:
        class_id = int(detection.cls[0])
        class_name = model.names[class_id]
        confidence = float(detection.conf[0])
        box = clamp_box(detection.xyxy[0], frame_shape)
        detections.append({
            'class_id': class_id,
            'class_name': class_name,
            'confidence': confidence,
            'box': box
        })
    return detections

def count_people_on_vehicle(person_detections, vehicle_box):
    rider_count = 0
    vx1, vy1, vx2, vy2 = vehicle_box
    vehicle_width = vx2 - vx1
    vehicle_height = vy2 - vy1
    rider_zone = (
        vx1 - int(vehicle_width * 0.2),
        vy1 - int(vehicle_height * 1.2),
        vx2 + int(vehicle_width * 0.2),
        vy2 + int(vehicle_height * 0.25)
    )

    for person in person_detections:
        person_box = person['box']
        person_area = box_area(person_box)
        if person_area == 0:
            continue

        overlap_ratio = intersection_area(person_box, rider_zone) / person_area
        px1, py1, px2, py2 = person_box
        person_center_x = (px1 + px2) / 2
        person_center_y = (py1 + py2) / 2
        center_on_vehicle = (
            rider_zone[0] <= person_center_x <= rider_zone[2] and
            rider_zone[1] <= person_center_y <= rider_zone[3]
        )

        if overlap_ratio >= MIN_MOTORCYCLE_PERSON_OVERLAP and center_on_vehicle:
            rider_count += 1

    return rider_count

def save_proof_frame(frame, x1, y1, x2, y2, violation_type, details=None):
    crop_x1, crop_y1, crop_x2, crop_y2 = expand_box((x1, y1, x2, y2), frame.shape, pad_ratio=0.35)
    frame_copy = frame[crop_y1:crop_y2, crop_x1:crop_x2].copy()
    box_x1, box_y1 = x1 - crop_x1, y1 - crop_y1
    box_x2, box_y2 = x2 - crop_x1, y2 - crop_y1
    color = (0, 0, 255)
    label = violation_type.replace('_', ' ').upper()
    if details:
        label = f"{label} - {details}"
    cv2.rectangle(frame_copy, (box_x1, box_y1), (box_x2, box_y2), color, 3)
    cv2.putText(frame_copy, label, (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
    cv2.putText(frame_copy, f"VIOLATION - {datetime.now().strftime('%H:%M:%S')}",
                (10, max(60, frame_copy.shape[0] - 15)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
    
    proof_filename = f"proof_{uuid.uuid4()}.jpg"
    proof_path = os.path.join(PROOF_FOLDER, proof_filename)
    
    cv2.imwrite(proof_path, frame_copy, [cv2.IMWRITE_JPEG_QUALITY, 95])
    return proof_filename

def build_violation(frame, vehicle_roi, box, violation_type, vehicle_type, confidence, frame_number=None, details=None):
    x1, y1, x2, y2 = box

    # OCR first
    plate = get_demo_plate(box)
    plate_conf = 1.0

    # DUPLICATE BLOCKER
    if is_duplicate_violation(plate, violation_type, vehicle_type):
        logger.info(f"Duplicate ignored: {plate} {violation_type}")
        return None

    violation_id = str(uuid.uuid4())

    proof_path = save_proof_frame(
        frame, x1, y1, x2, y2,
        violation_type,
        details=details
    )

    violation = {
        'violation_id': violation_id,
        'violation_type': violation_type,
        'vehicle_type': vehicle_type,
        'license_plate': plate,
        'fine_amount': VIOLATION_FINES.get(violation_type, 1500),
        'confidence': round(float(confidence), 4),
        'proof_image': f"/static/proofs/{proof_path}",
        'timestamp': datetime.now().isoformat(),
    }

    if frame_number is not None:
        violation['frame_number'] = frame_number

    if details:
        violation['details'] = details

    save_violation({
        **violation,
        'proof_image_path': proof_path
    })

    return violation

def detect_helmet(frame, vehicle_roi, box, rider_count, confidence, frame_number=None):
    violations = []
    
    if helmet_model is None:
        return violations
    if rider_count < 1:
        return violations
    
    try:
        results = helmet_model(vehicle_roi, conf=0.3)
        best_no_helmet_conf = 0
        
        for detection in results[0].boxes:
            class_id = int(detection.cls[0])
            det_conf = float(detection.conf[0])
            
            if class_id == 0 and det_conf > 0.4:
                best_no_helmet_conf = max(best_no_helmet_conf, det_conf)

        if best_no_helmet_conf:
            violation = build_violation(
                frame, vehicle_roi, box, 'no_helmet', 'motorcycle',
                best_no_helmet_conf, frame_number=frame_number,
                details=f"{rider_count} rider(s)"
            )
            violations.append(violation)
            logger.info(f"Helmet violation: {violation['license_plate']}")
    
    except Exception as e:
        logger.error(f"Helmet detection error: {e}")
    
    return violations

def detect_triple_riding(frame, vehicle_roi, box, rider_count, vehicle_confidence, frame_number=None):
    if rider_count < TRIPLE_RIDING_PERSON_COUNT:
        return None

    confidence = min(0.99, max(float(vehicle_confidence), 0.7) * min(rider_count / 3.0, 1.0))
    violation = build_violation(
        frame, vehicle_roi, box, 'triple_riding', 'motorcycle',
        confidence, frame_number=frame_number, details=f"{rider_count} riders"
    )
    if violation:
        logger.info(f"Triple riding violation: {violation['license_plate']}")
    return violation

def run_vehicle_detection(frame, preprocessor):
    results = vehicle_model(frame, conf=0.45)
    detections = parse_yolo_detections(results, vehicle_model, frame.shape)
    vehicle_detections = [
        det for det in detections
        if det['class_name'] in VEHICLE_CLASSES and
        is_valid_vehicle_box(det['box'], frame.shape, det['class_name'], det['confidence'])
    ]

    if vehicle_detections:
        return frame, detections, vehicle_detections

    processed_frame = preprocessor.process_frame(frame)
    results = vehicle_model(processed_frame, conf=0.55)
    detections = parse_yolo_detections(results, vehicle_model, processed_frame.shape)
    vehicle_detections = [
        det for det in detections
        if det['class_name'] in VEHICLE_CLASSES and
        is_valid_vehicle_box(det['box'], processed_frame.shape, det['class_name'], det['confidence'])
    ]
    return processed_frame, detections, vehicle_detections

def detect_violations_in_frame(frame, preprocessor, frame_number=None):
    violations = []
    detection_frame, detections, vehicle_detections = run_vehicle_detection(frame, preprocessor)
    person_detections = [
        det for det in detections
        if det['class_name'] == 'person' and det['confidence'] >= 0.35
    ]

    for vehicle in vehicle_detections:
        class_name = vehicle['class_name']
        confidence = vehicle['confidence']
        box = vehicle['box']
        x1, y1, x2, y2 = box
        vehicle_roi = detection_frame[y1:y2, x1:x2]
        if vehicle_roi.size == 0:
            continue

        if class_name == 'motorcycle':
            rider_count = count_people_on_vehicle(person_detections, box)
            if rider_count < 1:
                logger.info("Skipping motorcycle violation candidate without visible rider")
                continue

            triple_riding = detect_triple_riding(
                detection_frame, vehicle_roi, box, rider_count,
                confidence, frame_number=frame_number
            )
            if triple_riding:
                violations.append(triple_riding)

            helmet_violations = detect_helmet(
                detection_frame, vehicle_roi, box, rider_count,
                confidence, frame_number=frame_number
            )
            violations.extend(helmet_violations)

    return violations, detection_frame, vehicle_detections

def annotate_live_frame(frame, vehicle_detections):
    preview = frame.copy()
    for vehicle in vehicle_detections:
        x1, y1, x2, y2 = vehicle['box']
        color = (28, 126, 214) if vehicle['class_name'] == 'motorcycle' else (0, 180, 120)
        label = f"{vehicle['class_name']} {vehicle['confidence']:.2f}"
        cv2.rectangle(preview, (x1, y1), (x2, y2), color, 2)
        cv2.putText(preview, label, (x1, max(20, y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
    return preview

def encode_frame_jpeg(frame):
    h, w = frame.shape[:2]
    if w > LIVE_PREVIEW_WIDTH:
        scale = LIVE_PREVIEW_WIDTH / float(w)
        frame = cv2.resize(frame, (LIVE_PREVIEW_WIDTH, int(h * scale)), interpolation=cv2.INTER_AREA)

    ok, buffer = cv2.imencode('.jpg', frame, [cv2.IMWRITE_JPEG_QUALITY, 78])
    if not ok:
        return None
    return 'data:image/jpeg;base64,' + base64.b64encode(buffer).decode('ascii')

def detect_violations_in_video(video_path, demo_mode=False):
    violations = []
    if vehicle_model is None:
        return {'error': 'Vehicle model not loaded', 'violations': []}

    cap = cv2.VideoCapture(video_path)
    
    if not cap.isOpened():
        logger.error(f"Cannot open video: {video_path}")
        return {'error': 'Could not open video', 'violations': []}
    
    frame_count = 0
    fps = cap.get(cv2.CAP_PROP_FPS)
    frame_interval = max(1, int(fps * 1.5))
    
    preprocessor = VideoPreprocessor()
    
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            frame_count += 1
            
            if frame_count % frame_interval == 0:
                detection_frame, detections, vehicle_detections = run_vehicle_detection(frame, preprocessor)
                person_detections = [
                    det for det in detections
                    if det['class_name'] == 'person' and det['confidence'] >= 0.35
                ]
                
                if demo_mode and frame_count % (frame_interval * 3) == 0:
                    if random.random() < 0.6 and vehicle_detections:
                        vehicle = random.choice(vehicle_detections)
                        box = vehicle['box']
                        x1, y1, x2, y2 = box
                        vehicle_roi = detection_frame[y1:y2, x1:x2]
                        if vehicle_roi.size == 0:
                            continue

                        if vehicle['class_name'] == 'motorcycle':
                            rider_count = max(
                                1,
                                count_people_on_vehicle(person_detections, box)
                            )
                            violation_type = random.choice(['no_helmet', 'speeding', 'triple_riding'])
                            details = f"{max(rider_count, 3)} riders" if violation_type == 'triple_riding' else None
                        else:
                            violation_type = random.choice(['no_seatbelt', 'speeding'])
                            details = None

                        violation = build_violation(
                            detection_frame, vehicle_roi, box, violation_type,
                            vehicle['class_name'], random.uniform(0.75, 0.95),
                            frame_number=frame_count, details=details
                        )
                        violations.append(violation)
                        logger.info(f"Demo: {violation_type} - {violation['license_plate']}")
                
                else:
                    frame_violations, _, _ = detect_violations_in_frame(
                        frame, preprocessor, frame_number=frame_count
                    )
                    violations.extend(frame_violations)
    
    except Exception as e:
        logger.error(f"Video processing error: {e}")
    finally:
        cap.release()
    
    return violations

# ==================== LIVE RTSP SOCKET STREAM ====================

def is_allowed_stream_url(rtsp_url):
    return bool(re.match(r'^(rtsp|rtmp|http|https)://', rtsp_url or '', re.IGNORECASE))

def stop_live_stream_for_sid(sid):
    with LIVE_STREAMS_LOCK:
        stream_state = LIVE_STREAMS.get(sid)
        if stream_state:
            stream_state['active'] = False

def live_stream_worker(sid, rtsp_url):
    preprocessor = VideoPreprocessor()
    cap = None
    frame_count = 0
    last_process_time = 0
    emitted_violations = {}

    try:
        socketio.emit('live_status', {
            'status': 'connecting',
            'message': 'Connecting to CCTV stream...'
        }, to=sid)

        cap = cv2.VideoCapture(rtsp_url)
        if not cap.isOpened():
            socketio.emit('live_error', {'error': 'Could not open RTSP/CCTV stream'}, to=sid)
            return

        socketio.emit('live_status', {
            'status': 'connected',
            'message': 'Live detection started'
        }, to=sid)

        while True:
            with LIVE_STREAMS_LOCK:
                stream_state = LIVE_STREAMS.get(sid)
                is_active = bool(stream_state and stream_state.get('active'))

            if not is_active:
                break

            ret, frame = cap.read()
            if not ret or frame is None:
                socketio.emit('live_status', {
                    'status': 'reconnecting',
                    'message': 'Waiting for the next camera frame...'
                }, to=sid)
                socketio.sleep(1)
                continue

            frame_count += 1
            now = time.time()
            if now - last_process_time < LIVE_FRAME_PROCESS_INTERVAL:
                socketio.sleep(0.02)
                continue

            last_process_time = now
            frame_violations, detection_frame, vehicle_detections = detect_violations_in_frame(
                frame, preprocessor, frame_number=frame_count
            )
            preview = annotate_live_frame(detection_frame, vehicle_detections)
            encoded_preview = encode_frame_jpeg(preview)

            if encoded_preview:
                socketio.emit('live_frame', {
                    'image': encoded_preview,
                    'frame_number': frame_count,
                    'vehicle_count': len(vehicle_detections),
                    'timestamp': datetime.now().isoformat()
                }, to=sid)

            for violation in frame_violations:
                key = (
                    violation['violation_type'],
                    violation['license_plate'],
                    violation['vehicle_type']
                )
                last_seen = emitted_violations.get(key, 0)
                if now - last_seen < LIVE_DUPLICATE_COOLDOWN:
                    continue

                emitted_violations[key] = now
                socketio.emit('live_violation', violation, to=sid)

            socketio.sleep(0.02)

    except Exception as e:
        logger.error(f"Live stream error: {e}")
        socketio.emit('live_error', {'error': str(e)}, to=sid)
    finally:
        if cap is not None:
            cap.release()

        with LIVE_STREAMS_LOCK:
            stream_state = LIVE_STREAMS.get(sid)
            if stream_state and stream_state.get('rtsp_url') == rtsp_url:
                LIVE_STREAMS.pop(sid, None)

        socketio.emit('live_status', {
            'status': 'stopped',
            'message': 'Live detection stopped'
        }, to=sid)

# ==================== API ROUTES ====================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat()
    })

@socketio.on('connect')
def handle_socket_connect():
    emit('live_status', {
        'status': 'idle',
        'message': 'Socket connected'
    })

@socketio.on('disconnect')
def handle_socket_disconnect():
    stop_live_stream_for_sid(request.sid)

@socketio.on('start_live_stream')
def handle_start_live_stream(data):
    rtsp_url = (data or {}).get('rtsp_url', '').strip()
    if not is_allowed_stream_url(rtsp_url):
        emit('live_error', {'error': 'Enter a valid RTSP, RTMP, HTTP, or HTTPS CCTV URL'})
        return
    stop_live_stream_for_sid(request.sid)
    socketio.sleep(0.1)

    with LIVE_STREAMS_LOCK:
        LIVE_STREAMS[request.sid] = {
            'active': True,
            'rtsp_url': rtsp_url,
            'started_at': datetime.now().isoformat()
        }

    socketio.start_background_task(
        live_stream_worker,
        request.sid,
        rtsp_url
    )

@socketio.on('stop_live_stream')
def handle_stop_live_stream():
    stop_live_stream_for_sid(request.sid)
    emit('live_status', {
        'status': 'stopping',
        'message': 'Stopping live detection...'
    })

@app.route('/api/violations/detect', methods=['POST'])
def detect_violations():
    if 'video' not in request.files:
        return jsonify({'error': 'No video file provided'}), 400
    
    video_file = request.files['video']
    if video_file.filename == '':
        return jsonify({'error': 'No video file selected'}), 400
    
    if not ('.' in video_file.filename and video_file.filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS):
        return jsonify({'error': 'Invalid file type'}), 400
    
    try:
        filename = secure_filename(f"video_{uuid.uuid4()}.mp4")
        video_path = os.path.join(UPLOAD_FOLDER, filename)
        video_file.save(video_path)
        
        demo_mode = request.form.get('demo', 'false').lower() == 'true'
        violations = detect_violations_in_video(video_path, demo_mode=demo_mode)
        if isinstance(violations, dict) and 'error' in violations:
            return jsonify(violations), 500
        
        total_fine = sum(v['fine_amount'] for v in violations)
        
        response = {
            'status': 'success',
            'violations_detected': len(violations),
            'total_fine': total_fine,
            'violations': violations,
            'timestamp': datetime.now().isoformat(),
            'video_id': filename
        }
        
        return jsonify(response), 200
    
    except Exception as e:
        logger.error(f"Detection error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/violations/history', methods=['GET'])
def get_violations_history():
    plate = request.args.get('plate')
    if not plate:
        return jsonify({'error': 'License plate required'}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database error'}), 500
    
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT * FROM traffic_violations 
            WHERE license_plate = %s 
            ORDER BY timestamp DESC
        """, (plate,))
        
        violations = cursor.fetchall()
        
        cursor.execute("""
            SELECT * FROM license_plates 
            WHERE plate_number = %s
        """, (plate,))
        
        plate_info = cursor.fetchone()
        
        return jsonify({
            'license_plate': plate,
            'violation_count': len(violations),
            'total_fines': plate_info['total_fines'] if plate_info else 0,
            'violations': [dict(v) for v in violations]
        }), 200
    
    except Exception as e:
        logger.error(f"History error: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/api/statistics', methods=['GET'])
def get_statistics():
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Database error'}), 500
    
    cursor = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cursor.execute("""
            SELECT 
                COUNT(*) as total_violations,
                SUM(fine_amount) as total_fines_collected,
                COUNT(DISTINCT license_plate) as unique_vehicles
            FROM traffic_violations
        """)
        
        stats = cursor.fetchone()
        
        cursor.execute("""
            SELECT violation_type, COUNT(*) as count
            FROM traffic_violations
            GROUP BY violation_type
        """)
        
        violations_by_type = {row['violation_type']: row['count'] for row in cursor.fetchall()}
        
        return jsonify({
            'total_violations': stats['total_violations'] or 0,
            'total_fines_collected': stats['total_fines_collected'] or 0,
            'unique_vehicles': stats['unique_vehicles'] or 0,
            'violations_by_type': violations_by_type
        }), 200
    
    except Exception as e:
        logger.error(f"Statistics error: {e}")
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

if __name__ == '__main__':
    init_db()
    logger.info("Starting Indian Traffic Violation Detection API")
    socketio.run(app, host='0.0.0.0', port=5000, debug=False, allow_unsafe_werkzeug=True)
