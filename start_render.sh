#!/bin/bash
# Render.com startup script

echo "Starting Telegram Bot on Render..."

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Run bot
python bot.py
