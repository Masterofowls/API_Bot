#!/bin/bash
# Keepalive script - starts bot if not running

BOT_DIR="/home/maestroofowls/telegram_bot"
BOT_NAME="bot.py"
SCREEN_NAME="telegram_bot"

# Check if bot process is running
if pgrep -f "$BOT_NAME" > /dev/null; then
    echo "Bot is already running"
    exit 0
fi

# Check if screen session exists but bot is dead
if screen -ls | grep -q "$SCREEN_NAME"; then
    echo "Cleaning up dead screen session"
    screen -S "$SCREEN_NAME" -X quit 2>/dev/null
fi

# Start bot in screen
echo "Starting bot in screen session"
cd "$BOT_DIR"
source venv/bin/activate
screen -dmS "$SCREEN_NAME" python "$BOT_NAME"

if [ $? -eq 0 ]; then
    echo "Bot started successfully"
else
    echo "Failed to start bot"
    exit 1
fi
