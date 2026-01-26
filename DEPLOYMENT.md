# 🚀 Quick Deployment Guide

## Step 1: Test Locally

```bash
# Activate virtual environment
cd d:\API_Bot
venv\Scripts\activate

# Run bot
python bot.py
```

Test commands:
- `/start` - Should show "21 Scanners" and WebApp button
- Send a URL (e.g., `github.com`) - Should scan with new features
- Check for rate limiting, security validation

## Step 2: Deploy WebApp (Choose One)

### Option A: GitHub Pages (Recommended - Free)

1. Create new GitHub repository: `your-username/bot-webapp`
2. Upload `webapp/index.html` to the repo
3. Go to Settings → Pages → Enable GitHub Pages from main branch
4. Your WebApp URL: `https://your-username.github.io/bot-webapp/`

### Option B: Netlify (Easy - Free)

1. Go to [netlify.com](https://netlify.com)
2. Drag & drop `webapp` folder
3. Get URL: `https://your-app-name.netlify.app`

### Option C: Vercel (Fast - Free)

1. Go to [vercel.com](https://vercel.com)
2. Import `webapp` folder
3. Get URL: `https://your-app-name.vercel.app`

## Step 3: Update Bot Configuration

Edit `bot.py`:

```python
# Find this line in start_command():
web_app=WebAppInfo(url="https://your-domain.com/webapp/index.html")

# Replace with your actual URL:
web_app=WebAppInfo(url="https://your-username.github.io/bot-webapp/index.html")
```

## Step 4: Deploy to PythonAnywhere

### Method 1: Automated Deployment

```bash
python deploy_pythonanywhere.py
```

### Method 2: Manual Deployment

1. **Upload Files via PythonAnywhere Web Interface:**
   - Go to Files tab
   - Upload all files including new ones:
     - `proxy_config.py`
     - `security_utils.py`
     - `scanners/redirect_checker.py`
     - `scanners/geolocation_checker.py`
   
2. **Update Existing Files:**
   - `bot.py` (enhanced with security)
   - `aggregator.py` (21 scanners)
   - `scanners/__init__.py` (new exports)
   - `scanners/tech_stack_checker.py` (enhanced detection)

3. **Restart Bot:**
   ```bash
   # In PythonAnywhere console
   cd ~/API_Bot
   
   # Kill existing bot
   pkill -f bot.py
   
   # Start in screen
   screen -dmS apibot python bot.py
   
   # Check if running
   screen -ls
   ```

## Step 5: Verify Deployment

### Test Bot Commands:
1. `/start` - Check for "21 Scanners" and WebApp button
2. Send `github.com` - Should scan successfully
3. Send 11 URLs quickly - Should hit rate limit on 11th
4. Send `javascript:alert('xss')` - Should be rejected

### Test WebApp:
1. Click "🌐 Open Web Scanner" button
2. Should open Telegram Mini App
3. Test quick-scan buttons
4. Theme should match Telegram (light/dark)

### Check Logs:
```bash
# In PythonAnywhere console
screen -r apibot

# See logs
# Ctrl+A, D to detach
```

## Step 6: (Optional) Configure Proxies

If you have proxies, edit `proxy_config.py`:

```python
class ProxyManager:
    def _load_proxies(self):
        self.proxies = [
            'http://proxy1.example.com:8080',
            'http://proxy2.example.com:8080',
            'socks5://proxy3.example.com:1080',
        ]
```

## Troubleshooting

### Bot Not Starting?
```bash
# Check Python version
python --version  # Should be 3.9+

# Check dependencies
pip list | grep -E 'telegram|httpx|beautifulsoup4'

# Install missing dependencies
pip install -r requirements.txt
```

### WebApp Not Loading?
- Check URL is correct (no typos)
- Verify HTTPS (Telegram requires HTTPS)
- Check browser console for errors
- Try incognito/private mode

### Rate Limiting Not Working?
```python
# Test in Python console
from security_utils import check_rate_limit

for i in range(15):
    is_allowed, msg = check_rate_limit(12345)  # Test user ID
    print(f"Request {i+1}: {is_allowed} - {msg}")
```

### Scanners Timing Out?
```python
# Increase timeout in config.py
HTTP_TIMEOUT = 15.0  # Instead of 10.0
```

### Geolocation API Limit Hit?
The bot uses ip-api.com (free tier: 45 req/min).

If you hit limits:
1. Wait 60 seconds
2. Or register for higher limits
3. Or use alternative API (requires code change)

## Performance Tips

### For Heavy Usage:
1. **Enable proxies** - Distribute requests across multiple IPs
2. **Increase rate limits** - If hosting on powerful server
3. **Cache results** - Add caching for frequently scanned URLs
4. **Use Redis** - For distributed rate limiting

### For Memory Optimization:
```python
# In bot.py, reduce history size
if len(context.user_data['scan_history']) > 50:  # Instead of 100
    context.user_data['scan_history'] = context.user_data['scan_history'][-50:]
```

## Security Checklist

✅ Rate limiting enabled (10 req/60s per user)
✅ Input validation active
✅ XSS protection enabled
✅ URL sanitization working
✅ Sensitive data redaction enabled
✅ HTTPS enforced for WebApp
✅ Security headers configured

## Monitoring

### Check Bot Status:
```bash
# PythonAnywhere console
screen -r apibot

# Press Ctrl+C to see latest logs
# Ctrl+A, D to detach
```

### Monitor Performance:
```python
# Add to bot.py for metrics
import time

scan_start = time.time()
results = await self.aggregator.scan_url(url)
scan_time = time.time() - scan_start

logger.info(f"Scan completed in {scan_time:.2f}s")
```

## Support

### Common Issues:
1. **Import errors** - Check all files uploaded
2. **Rate limit issues** - Adjust in `security_utils.py`
3. **Timeout errors** - Increase `HTTP_TIMEOUT` in `config.py`
4. **Memory errors** - Reduce history size

### Debug Mode:
```python
# In bot.py, add:
import logging
logging.basicConfig(level=logging.DEBUG)
```

## Updates & Maintenance

### Keep Bot Updated:
```bash
# Update dependencies
pip install --upgrade python-telegram-bot httpx beautifulsoup4

# Restart bot
pkill -f bot.py
screen -dmS apibot python bot.py
```

### Monitor Logs:
```bash
# Check for errors
grep -i error ~/.screenrc
grep -i warning ~/.screenrc
```

### Backup User Data:
```bash
# PythonAnywhere console
cd ~/API_Bot
cp telegram_storage.pickle telegram_storage.backup.pickle
```

## Success Metrics

After deployment, verify:
- ✅ Bot responds to /start
- ✅ WebApp button appears
- ✅ Scans complete in 2-4 seconds
- ✅ All 21 scanners return data
- ✅ Rate limiting works
- ✅ Security validation blocks bad input
- ✅ WebApp loads and is responsive
- ✅ No errors in logs

## Ready for Production! 🎉

Your enhanced bot with 21 scanners is now:
- 🔒 Secure (5-layer protection)
- ⚡ Fast (parallel execution)
- 🌐 Feature-rich (WebApp, geolocation, etc.)
- 🛡️ Protected (rate limiting, validation)
- 📊 Comprehensive (150+ technologies detected)

**Happy scanning!** 🚀
