#!/bin/bash

# --- THE "KILL SWITCH" ---
# This ensures that when you press Ctrl+C, 
# it kills Python, React, and Redis processes automatically.
trap "trap - SIGTERM && kill -- -$$" SIGINT SIGTERM EXIT

echo "🚀 Launching AI Cluster Environment..."

# 1. Start Redis (Database)
echo "🗄️  Starting Redis..."
sudo service redis-server start

# 2. Start Python Backend (Background)
echo "🐍 Starting Python Backend (Port 8000)..."
# We run this in the background using '&'
python src/server.py &

# Give the backend a moment to breathe before starting UI
sleep 2

# 3. Start React Frontend (Background)
echo "⚛️  Starting React Dashboard (Port 3000)..."
cd web-dashboard/client
# 'BROWSER=none' prevents it from trying to open a Linux window causing errors
BROWSER=none npm start &

# 4. Keep script running to listen for Ctrl+C
wait