#!/bin/bash
# PostgreSQL Database Setup Script

echo "Setting up PostgreSQL database for Traffic Violation Detection..."

# Create database
sudo -u postgres psql << EOF
-- Create database
CREATE DATABASE traffic_violations;

-- Connect to database and create tables
\c traffic_violations;

-- Create violations table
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
    status VARCHAR(20) DEFAULT 'detected',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create license plate records table
CREATE TABLE IF NOT EXISTS license_plates (
    id SERIAL PRIMARY KEY,
    plate_number VARCHAR(20) UNIQUE,
    first_detected TIMESTAMP,
    violation_count INTEGER DEFAULT 0,
    vehicle_type VARCHAR(50),
    total_fines INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indices for faster queries
CREATE INDEX idx_license_plate ON traffic_violations(license_plate);
CREATE INDEX idx_violation_type ON traffic_violations(violation_type);
CREATE INDEX idx_timestamp ON traffic_violations(timestamp);

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE traffic_violations TO postgres;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO postgres;

EOF

echo "PostgreSQL database setup completed!"
echo "Database name: traffic_violations"
echo "User: postgres"
