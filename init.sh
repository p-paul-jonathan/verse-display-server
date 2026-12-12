#!/usr/bin/env bash
set -e

echo "🚀 Setting up and starting Verse Display Server..."

# Check Python
if ! command -v python3 &> /dev/null; then
  echo "❌ Python3 not found. Please install Python 3 first."
  exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
  echo "📦 Creating virtual environment..."
  python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Upgrade pip and install dependencies
echo "⬆️  Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Ensure tmp directory exists
mkdir -p tmp
touch tmp/.gitkeep

export PORT="${PORT:-5050}"
export WEBSOCKET_PORT="${WEBSOCKET_PORT:-5051}"

echo ""
echo "✅ Setup complete!"
echo "🌐 Starting server at http://127.0.0.1:${PORT} (WebSocket: ${WEBSOCKET_PORT}) ..."
echo ""

# Start Flask and its companion WebSocket server.
python app.py
