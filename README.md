# API Resource Availability Bot 🤖

A comprehensive Telegram bot for testing web API and resource availability with **21 advanced scanners** running in parallel, featuring DNS analysis, protocol detection, paywall detection, security scanning, geolocation, and much more.

## ✨ Features

### 🔍 21 Advanced Scanners (All Run in Parallel!)

#### Core Scanners
- 🌐 **Availability Testing** - Check if resources are accessible, measure response time and latency
- 🔍 **DNS Analysis** - Resolve DNS records, IPv4/IPv6, nameservers, MX records, DNSSEC
- 🔒 **Protocol Detection** - Identify HTTP/HTTPS/FTP protocols, SSL/TLS versions
- 💰 **Paywall Detection** - Detect hard/soft paywalls and subscription requirements
- 🛡️ **Security Scanning** - Check SSL certificates, security headers, vulnerabilities
- ☁️ **Hosting Provider Detection** - Identify hosting providers (AWS, Azure, GCP, Cloudflare, Netlify, Vercel, etc.)
- 🔌 **API Detection** - Check if resource provides an API (REST, GraphQL, SOAP, WebSocket)

#### Performance & SEO
- ⚡ **Performance Checker** - Load time, TTFB, resource analysis
- 📊 **SEO Analyzer** - Meta tags, sitemap, robots.txt, Open Graph
- 📱 **Mobile Optimization** - Responsive design, viewport, mobile-friendliness

#### Security & Privacy
- 🔐 **Authentication Detector** - OAuth, SSO, 2FA, login forms
- 🍪 **Privacy Checker** - Cookie compliance, GDPR, privacy policies
- 🌍 **CORS Checker** - Cross-origin resource sharing configuration
- 🔓 **Insecure Content Detector** - Mixed content, HTTP resources

#### Advanced Technical Analysis
- 🛠️ **Tech Stack Detector** - **ENHANCED** with deep scanning:
  - CMS detection (WordPress, Drupal, Joomla, Shopify, etc.)
  - Frontend frameworks (React, Vue, Angular, Next.js, Svelte, etc.)
  - Backend frameworks (Laravel, Django, Flask, Rails, etc.)
  - CSS frameworks (Bootstrap, Tailwind, Material-UI, etc.)
  - Build tools (Webpack, Vite, Rollup)
  - **Hidden technology detection** via JavaScript analysis
  - CDN providers (Cloudflare, Akamai, Fastly)
  - Analytics platforms (GA, GTM, Mixpanel, etc.)
  - Version detection for frameworks
  
- 💾 **Database Detector** - MySQL, PostgreSQL, MongoDB, Redis indicators
- 💳 **Payment Provider Detector** - Stripe, PayPal, Square integration
- 🔄 **Redirect Analyzer** - **NEW!**
  - Follows redirect chains (up to 10 hops)
  - Detects HTTP→HTTPS upgrades
  - Identifies www canonicalization
  - Open redirect vulnerability detection
  - Suspicious redirect patterns
  
- 🌍 **Geolocation & Network** - **NEW!**
  - IP address resolution (IPv4/IPv6)
  - Geolocation (country, region, city, coordinates)
  - ASN information
  - ISP and organization detection
  - Reverse DNS lookup
  - Network type classification (cloud/CDN/standard)
  - MAC address detection capabilities

- 📺 **Advertising Detection** - Detect ads, ad networks, tracking pixels
- 🤖 **Bot Protection** - CAPTCHA, WAF, rate limiting detection
- 🤖 **MCP Support** - Model Context Protocol endpoint detection

### 🎯 Bot Features

#### User Interface
- 📚 **Bookmarks** - Save and organize your favorite resources
- 🟢🔴 **Real-time Status** - Live bot status with uptime tracking
- 📊 **Statistics** - Track your scanning history
- ⚙️ **Settings** - Customize bot behavior and report formats
- 📋 **History** - View scan logs for each resource
- 🔄 **Auto-refresh** - Keep bookmark statuses up to date
- 🎯 **Persistent Menu** - Quick access to main features

#### 🌐 Telegram Mini App (WebApp)
- **NEW!** Web-based scanner interface
- Beautiful, responsive design
- Quick-scan popular sites (GitHub, Google, Amazon, Twitter)
- Real-time statistics display
- Share results directly in Telegram
- Native Telegram theme integration

#### 🔒 Security Features
- **Advanced Input Validation** - Prevents XSS, injection attacks
- **Rate Limiting** - Per-user request limits (10 req/60s)
- **URL Sanitization** - Removes dangerous patterns
- **Security Headers** - HSTS, CSP, X-Frame-Options
- **Sensitive Data Redaction** - API keys, passwords masked in logs

#### ⚡ Performance Optimizations
- **Parallel Scanner Execution** - All 21 scanners run simultaneously via asyncio
- **Rate Limiting & Retry Logic** - Handles web host restrictions
- **Proxy Support** - (Optional) Rotate proxies to bypass limits
- **Exponential Backoff** - Smart retry mechanism
- **Request Protection** - Built-in flood control

#### 💾 Data Management
- **Telegram Context Storage** - Complete user data isolation
- **No Shared Database** - Each user's data stored separately in Telegram
- **GDPR Compliant** - `/cleardata` command to delete all user data
- **100-scan History** - Automatic old scan cleanup
- **Persistent Across Restarts** - PicklePersistence integration

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))

### Installation

1. **Clone or download the project**
```bash
cd d:\API_Bot
```

2. **Create virtual environment**
```bash
python -m venv venv
venv\Scripts\activate  # On Windows
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Install Playwright browsers** (required for advanced scanning)
```bash
playwright install chromium
```

5. **Configure environment**
```bash
copy .env.example .env
```

Edit `.env` and add your Telegram bot token:
```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
```

6. **Run the bot**
```bash
python bot.py
```

## 📖 Usage

### Basic Commands

- `/start` - Start the bot and see welcome message
- `/help` - Display help information
- `/bookmarks` - View all your bookmarked resources
- `/stats` - View your scanning statistics
- `/settings` - Configure bot preferences

### Scanning a Resource

Simply send any URL to the bot:
```
https://example.com
example.com/api
api.github.com
```

The bot will automatically:
1. Test availability and response time
2. Resolve DNS records
3. Check protocols and SSL/TLS
4. Detect paywalls
5. Analyze security status
6. Present results in a formatted table

### Using Bookmarks

After scanning, you can:
- 🔖 Add to bookmarks for quick access
- 🔄 Rescan to update status
- 📋 View scan history logs
- 📤 Share results with others

Bookmarks show status indicators:
- 🟢 Resource is accessible
- 🔴 Resource is not accessible

### Settings

Configure your preferences:
- **Detailed Reports** - Show full detailed reports or compact tables
- **Auto Bookmark** - Automatically bookmark scanned URLs
- **Notifications** - Enable/disable notifications

## 📊 Scan Results

The bot provides comprehensive information:

### Availability
- ✅ Available / ❌ Unavailable
- ⏱️ Response time
- 🔐 Authentication required
- 🌍 Region blocked
- 🚫 IP blocked

### DNS Information
- IPv4 and IPv6 addresses
- CNAME records
- Nameservers
- MX records
- Resolution time

### Protocol & Security
- HTTP/HTTPS/FTP detection
- SSL/TLS version
- Certificate information
- HTTP version (HTTP/1.1, HTTP/2, HTTP/3)
- Security headers analysis
- Security score (0-100)

### Paywall Detection
- Hard paywall (402 Payment Required)
- Soft paywall (registration required)
- Metered paywall (limited free articles)
- Confidence score

### Security Status
- ✅ Secure
- ⚠️ Leaked (found in breach databases)
- ⚠️ Outdated security
- ℹ️ No information available

## 🔧 Configuration

Edit `config.py` to customize:

```python
# Scanning
MAX_PARALLEL_SCANS = 5  # Max concurrent scans
REQUEST_TIMEOUT = 30     # Timeout in seconds
MAX_RETRIES = 3          # Retry attempts

# DNS Servers
DNS_SERVERS = ['8.8.8.8', '1.1.1.1', '208.67.222.222']

# Rate Limiting
RATE_LIMIT_REQUESTS = 10
RATE_LIMIT_PERIOD = 60
```

## 📁 Project Structure

```
API_Bot/
├── bot.py                   # Main bot application
├── config.py                # Configuration settings
├── database.py              # Database operations
├── aggregator.py            # Result aggregation and formatting
├── utils.py                 # Utility functions
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables (create from .env.example)
├── .env.example            # Example environment file
└── scanners/               # Scanner modules
    ├── __init__.py
    ├── availability_checker.py
    ├── dns_checker.py
    ├── protocol_checker.py
    ├── paywall_checker.py
    └── security_checker.py
```

## 🛠️ Technical Details

### Scanner Modules

Each scanner runs independently and in parallel:

1. **AvailabilityChecker** - Tests HTTP availability, response times, status codes
2. **DNSChecker** - Resolves all DNS record types (A, AAAA, CNAME, NS, MX, TXT)
3. **ProtocolChecker** - Detects protocols, SSL/TLS, security headers
4. **PaywallChecker** - Analyzes content for paywall indicators
5. **SecurityChecker** - Checks SSL validity, security headers, vulnerabilities

### Result Aggregation

The `ResultAggregator` class:
- Runs all scanners in parallel using `asyncio.gather()`
- Combines results from all modules
- Deduplicates data across scanners
- Formats results as tables or detailed reports
- Generates summary status

### Database

SQLite database with tables:
- **bookmarks** - User bookmarks with status tracking
- **scan_history** - Complete scan results history
- **user_preferences** - User settings and preferences

## 🔐 Security & Privacy

- All scans are performed from your server
- No data is sent to third parties
- SSL verification can be configured
- User data stored locally in SQLite
- Bot token should be kept secure

## 🐛 Troubleshooting

### Bot doesn't respond
- Check if bot is running: `python bot.py`
- Verify bot token in `.env` file
- Check logs in `bot.log`

### Scan timeouts
- Increase `REQUEST_TIMEOUT` in `config.py`
- Some resources may be slow or block automated requests
- Check your internet connection

### DNS resolution fails
- Verify DNS servers in `config.py`
- Some domains may not have all record types
- Check if domain exists

### Import errors
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Activate virtual environment
- Install Playwright browsers: `playwright install chromium`

## 📝 Development

### Adding New Scanners

1. Create new scanner in `scanners/` directory
2. Implement async `check()` method returning dict
3. Add to `scanners/__init__.py`
4. Import in `aggregator.py` and add to parallel execution

### Extending Database

Add new tables or fields in `database.py` `initialize()` method.

### Custom Formatters

Modify `aggregator.py` formatting methods for custom output.

## 📄 License

This project is open source and available for educational and personal use.

## 🤝 Contributing

Contributions are welcome! Areas for improvement:
- Additional scanner modules
- Enhanced paywall detection algorithms
- Integration with breach checking APIs
- Multi-language support
- Advanced caching mechanisms

## ⚠️ Disclaimer

This tool is for educational and testing purposes. Please:
- Respect robots.txt and website terms of service
- Don't use for malicious purposes
- Be mindful of rate limiting
- Use responsibly

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review logs in `bot.log`
3. Check Telegram Bot API status

## 🎯 Roadmap

- [ ] Integrate with HaveIBeenPwned API
- [ ] Add custom alert notifications
- [ ] Implement scheduled bookmark scanning
- [ ] Add export functionality (CSV, JSON)
- [ ] Create web dashboard
- [ ] Add more protocol support (WebSocket, gRPC)
- [ ] Implement caching for frequent scans
- [ ] Add visual charts and graphs

---

**Made with ❤️ for the API testing community**
