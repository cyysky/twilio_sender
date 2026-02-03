#!/bin/bash
# Launcher script for WhatsApp Messenger Web App

echo "Starting WhatsApp Messenger Web App..."
echo ""

# Load environment variables
export $(grep -v '^#' .env | xargs)

# Check if dependencies are installed
if ! python3 -c "import flask" 2>/dev/null; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
fi

echo "Starting server on https://${HOST:-0.0.0.0}:${PORT:-12888}"
if [ -n "$DOMAIN" ]; then
    echo "Domain: https://${DOMAIN}:${PORT:-12888}"
fi
echo "Press Ctrl+C to stop"
echo ""

python3 app.py
