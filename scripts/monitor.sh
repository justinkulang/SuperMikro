#!/bin/bash

# Simple monitoring script for Mikrotik Hotspot Manager

SERVICE_URL="http://localhost:5000/health"
LOG_FILE="logs/monitor.log"
PID_FILE="logs/app.pid"

# Create logs directory if it doesn't exist
mkdir -p logs

# Function to log messages
log_message() {
    echo "$(date '+%Y-%m-%d %H:%M:%S') - $1" | tee -a "$LOG_FILE"
}

# Function to check service health
check_health() {
    if curl -f -s "$SERVICE_URL" > /dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# Function to check if process is running
check_process() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null 2>&1; then
            return 0
        fi
    fi
    return 1
}

# Main monitoring loop
log_message "Monitor started"

while true; do
    if check_health; then
        log_message "✅ Service is healthy"
    else
        log_message "❌ Service health check failed"
        
        if ! check_process; then
            log_message "🔄 Process not running, attempting restart..."
            # Add restart logic here if needed
        fi
    fi
    
    # Check disk space
    DISK_USAGE=$(df . | tail -1 | awk '{print $5}' | sed 's/%//')
    if [ "$DISK_USAGE" -gt 90 ]; then
        log_message "⚠️  Disk usage is high: ${DISK_USAGE}%"
    fi
    
    # Check log file size
    if [ -f "logs/app.log" ]; then
        LOG_SIZE=$(du -m logs/app.log | cut -f1)
        if [ "$LOG_SIZE" -gt 100 ]; then
            log_message "⚠️  Log file is large: ${LOG_SIZE}MB"
        fi
    fi
    
    sleep 60  # Check every minute
done