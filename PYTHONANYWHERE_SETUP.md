# PythonAnywhere Deployment - Manual Setup Guide

## ✅ Files Uploaded Successfully!
All bot files have been uploaded to: `/home/masterofowls/telegram_bot/`

## 📋 Next Steps (Manual Setup Required)

### Step 1: Open PythonAnywhere Dashboard
Go to: https://www.pythonanywhere.com/user/masterofowls/

### Step 2: Open a Bash Console
1. Click on "Consoles" tab
2. Click "Bash" to start a new console

### Step 3: Set Up Virtual Environment
Run these commands in the Bash console:

```bash
cd telegram_bot
python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

This will take a few minutes to install all dependencies.

### Step 4: Test the Bot
Once installation is complete, test the bot:

```bash
python bot.py
```

You should see:
- ✓ Bot initialized successfully
- ✓ 19 scanners loaded
- ✓ Bot status updated

Press `Ctrl+C` to stop when you're done testing.

### Step 5: Run Bot 24/7 (Choose ONE option)

#### Option A: Keep Console Open (Simplest)
- Just leave the Bash console running with `python bot.py`
- **Cons**: If you close browser, bot stops
- **Pros**: No setup needed

#### Option B: Use Screen (Recommended for Free Accounts)
```bash
screen -S telegram_bot
cd /home/masterofowls/telegram_bot
source venv/bin/activate
python bot.py
```
- Press `Ctrl+A` then `D` to detach (bot keeps running)
- Reconnect anytime: `screen -r telegram_bot`
- Stop bot: `screen -r telegram_bot` then `Ctrl+C`

#### Option C: Always-On Task (Requires Paid Account)
- Go to "Tasks" tab
- Create new "Always-on" task
- Command: `/home/masterofowls/telegram_bot/venv/bin/python /home/masterofowls/telegram_bot/bot.py`
- **Cost**: $5/month minimum

#### Option D: Scheduled Task (Free, but bot restarts hourly)
1. Go to "Tasks" tab
2. Create new scheduled task
3. Time: Every hour (00 past the hour)
4. Command: `/home/masterofowls/telegram_bot/start_bot.sh`
5. This restarts the bot every hour (not ideal for uptime tracking)

## 🔍 Troubleshooting

### Check if Bot is Running
```bash
ps aux | grep bot.py
```

### View Bot Logs
```bash
cd /home/masterofowls/telegram_bot
cat bot.log
```

### Check Files Were Uploaded
```bash
ls -la /home/masterofowls/telegram_bot/
ls -la /home/masterofowls/telegram_bot/scanners/
```

### Verify Environment Variables
```bash
cd /home/masterofowls/telegram_bot
cat .env
```
Make sure `TELEGRAM_BOT_TOKEN` is present.

### Reinstall Dependencies
```bash
cd /home/masterofowls/telegram_bot
source venv/bin/activate
pip install --upgrade -r requirements.txt --force-reinstall
```

## 📊 Monitor Your Bot

### Check CPU Usage
Your account has:
- Daily limit: 100 seconds
- Currently used: 1.6 seconds
- Resets at: 03:22:47 UTC

### View Live Logs
```bash
tail -f /home/masterofowls/telegram_bot/bot.log
```

### Stop the Bot
If using screen:
```bash
screen -r telegram_bot
# Press Ctrl+C
```

If running directly:
```bash
pkill -f bot.py
```

## 🎯 Recommended Setup

For **free account** (best option):
1. Use **Screen** to keep bot running
2. Set up a **scheduled task** that runs every 6 hours to restart if needed:
   ```bash
   #!/bin/bash
   if ! pgrep -f "bot.py" > /dev/null; then
       cd /home/masterofowls/telegram_bot
       source venv/bin/activate
       screen -dmS telegram_bot python bot.py
   fi
   ```

## 📱 Test Your Bot
1. Open Telegram
2. Search for your bot
3. Send `/start`
4. You should see:
   - 🟢 Active status
   - Real-time uptime
   - 👥 User count
   - 19 scanners ready

## ⚠️ Important Notes

- **Free accounts** have CPU time limits (100 seconds/day)
- Your bot uses minimal CPU when idle
- Scanning URLs uses CPU quota
- Consider upgrading if you have many users
- Always-on tasks require paid account ($5/month)

## 🚀 Upgrading to Paid Account

Benefits:
- Always-on tasks (no need for screen/manual start)
- More CPU time
- Higher daily limits
- Better reliability

Cost: $5/month (minimum)
Link: https://www.pythonanywhere.com/pricing/

## 📞 Support

If you encounter issues:
1. Check PythonAnywhere forums: https://www.pythonanywhere.com/forums/
2. Check bot.log for errors
3. Verify all dependencies installed
4. Check .env file has correct token

## ✅ Success Checklist

- [ ] Files uploaded (all 24 files)
- [ ] Virtual environment created
- [ ] Dependencies installed
- [ ] .env file has TELEGRAM_BOT_TOKEN
- [ ] Bot runs without errors
- [ ] Bot responds to /start in Telegram
- [ ] Chose run method (screen/always-on/scheduled)
- [ ] Bot is running 24/7

---

**Current Status**: Files uploaded, manual setup required
**Next Action**: Follow steps above to complete setup
