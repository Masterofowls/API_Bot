#!/bin/bash
# Auto-restart script for Telegram Bot on PythonAnywhere
# Run this via Scheduled Tasks every hour

cd /home/maestroofowls/telegram_bot

# Kill existing bot process
pkill -f "python bot.py"
pkill -f "python3 bot.py"

# Wait for process to fully stop
sleep 2

# Activate virtual environment and start bot
source venv/bin/activate

# Check if bot.py exists
if [ ! -f "bot.py" ]; then
    echo "ERROR: bot.py not found!"
    exit 1
fi

# Start bot in background (no screen needed for scheduled tasks)
nohup python bot.py >> bot.log 2>&1 &

# Log restart time
echo "Bot restarted at $(date)" >> restart.log
