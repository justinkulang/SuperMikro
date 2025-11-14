#!/bin/bash

# Production startup script for Mikrotik Hotspot Manager

set -e

echo "=========================================="
echo "  Mikrotik Hotspot Manager - Production"
echo "=========================================="

# Create necessary directories
mkdir -p logs config ssl

# Check if .env file exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Copying from .env.example..."
    cp .env.example .env
    echo "📝 Please edit .env file with your configuration before running again."
    exit 1
fi

# Load environment variables
source .env

# Check if running as root (not recommended)
if [ "$EUID" -eq 0 ]; then
    echo "⚠️  Warning: Running as root is not recommended for production."
    echo "   Consider creating a dedicated user for the application."
fi

# Install/update dependencies
echo "📦 Installing production dependencies..."
pip install -r requirements-prod.txt

# Run database migrations or setup if needed
echo "🔧 Setting up application..."

# Start the application with Gunicorn
echo "🚀 Starting Mikrotik Hotspot Manager..."
echo "📍 Application will be available at: http://${SERVER_HOST:-0.0.0.0}:${SERVER_PORT:-5000}"
echo "📊 Logs will be written to: logs/"
echo ""
echo "Press Ctrl+C to stop the server"

exec gunicorn --config gunicorn.conf.py wsgi:app