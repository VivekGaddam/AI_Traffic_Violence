#!/bin/bash

echo "🚀 Traffic Violation Detection System - Startup"
echo "=============================================="

# Check Python
python3 --version || { echo "❌ Python 3 not found"; exit 1; }

# Check PostgreSQL
sudo systemctl status postgresql > /dev/null 2>&1 || {
    echo "⚠️  PostgreSQL not running. Starting..."
    sudo systemctl start postgresql
}

# Check venv
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate venv
echo "🔄 Activating virtual environment..."
source venv/bin/activate

# Install requirements
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt 2>/dev/null

# Create directories
mkdir -p uploads static/proofs templates

# Run app
echo ""
echo "✅ Everything ready!"
echo "🌐 Starting server..."
echo ""
echo "   URL: http://localhost:5000"
echo ""
echo "   Press Ctrl+C to stop"
echo ""

python app.py
