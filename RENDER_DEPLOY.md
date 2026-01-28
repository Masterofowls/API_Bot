# Render.com Deployment Guide for Telegram Bot

## Prerequisites
- GitHub account
- Render.com account (free)
- Your bot code pushed to GitHub

## Deployment Steps

### 1. Push Code to GitHub
```bash
cd d:\API_Bot
git init
git add .
git commit -m "Initial commit - Telegram bot with 21 scanners"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/telegram-bot.git
git push -u origin main
```

### 2. Create Render Account
- Go to https://render.com
- Sign up with GitHub (recommended)
- Authorize Render to access your repositories

### 3. Deploy Bot

#### Option A: Using render.yaml (Auto-deploy)
1. Click "New" → "Blueprint"
2. Connect your GitHub repository
3. Render will auto-detect `render.yaml`
4. Add environment variable:
   - Key: `TELEGRAM_BOT_TOKEN`
   - Value: Your bot token from @BotFather
5. Click "Apply"

#### Option B: Manual Setup
1. Click "New" → "Web Service"
2. Connect your GitHub repository
3. Configure:
   - **Name**: telegram-bot
   - **Runtime**: Python 3
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python bot.py`
   - **Plan**: Free
4. Add environment variable:
   - Key: `TELEGRAM_BOT_TOKEN`
   - Value: Your bot token
5. Click "Create Web Service"

### 4. Monitor Deployment
- Render will install dependencies and start your bot
- Check logs in real-time from the dashboard
- Bot stays running 24/7 on free tier!

## Free Tier Features
✅ 750 hours/month (enough for 24/7)
✅ Automatic deploys from GitHub
✅ SSL included
✅ No credit card required
⚠️ Spins down after 15 min inactivity (but restarts on first request)

## Advantages over PythonAnywhere
- No 2-hour kill limit
- Auto-deploy from GitHub
- Better logging
- No manual scheduled tasks needed
- Easier setup

## Keep-Alive (Optional)
Render free tier spins down after 15 min of no HTTP requests. To keep it alive:

1. Set up UptimeRobot (free) to ping your service every 5 minutes
2. Or use GitHub Actions to ping periodically

Note: Telegram bots don't need HTTP endpoints, so spin-down won't affect functionality!

## Troubleshooting

### Bot not responding?
Check logs: Dashboard → Your Service → Logs tab

### Environment variables not loading?
Make sure `.env` file is NOT in `.gitignore` OR add all variables in Render dashboard

### Dependencies failing?
Check `requirements.txt` has all packages with correct versions
