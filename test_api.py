#!/usr/bin/env python3
"""
Test script for Traffic Violation Detection API
"""

import requests
import json
from pathlib import Path

BASE_URL = "http://localhost:5000"

def test_health():
    """Test health endpoint"""
    print("\n=== Testing Health Check ===")
    try:
        response = requests.get(f"{BASE_URL}/health")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_violation_detection(video_path):
    """Test violation detection"""
    print("\n=== Testing Violation Detection ===")
    
    if not Path(video_path).exists():
        print(f"Error: Video file not found: {video_path}")
        return False
    
    try:
        with open(video_path, 'rb') as f:
            files = {'video': f}
            response = requests.post(f"{BASE_URL}/api/violations/detect", files=files)
        
        print(f"Status: {response.status_code}")
        data = response.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        
        if response.status_code == 200:
            print(f"\n✓ Violations detected: {data.get('violations_detected', 0)}")
            print(f"✓ Total fine: ₹{data.get('total_fine', 0)}")
            return True
    except Exception as e:
        print(f"Error: {e}")
    
    return False

def test_violation_history(plate):
    """Test violation history"""
    print(f"\n=== Testing Violation History for {plate} ===")
    
    try:
        response = requests.get(f"{BASE_URL}/api/violations/history?plate={plate}")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_statistics():
    """Test statistics endpoint"""
    print("\n=== Testing Statistics ===")
    
    try:
        response = requests.get(f"{BASE_URL}/api/statistics")
        print(f"Status: {response.status_code}")
        print(f"Response: {json.dumps(response.json(), indent=2)}")
        return response.status_code == 200
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    print("Traffic Violation Detection API - Test Suite")
    print("=" * 50)
    
    # Test health
    health_ok = test_health()
    
    if not health_ok:
        print("\n❌ Health check failed. Make sure the server is running:")
        print("   python app.py")
        exit(1)
    
    # Test statistics
    test_statistics()
    
    # Test violation history (using example plate)
    test_violation_history("DL-01-AB-1234")
    
    # Test with video (if available)
    test_video_path = "test_video.mp4"
    if Path(test_video_path).exists():
        test_violation_detection(test_video_path)
    else:
        print(f"\n⚠ To test violation detection, place a video file at: {test_video_path}")
    
    print("\n" + "=" * 50)
    print("Testing complete!")
