#!/usr/bin/env python3
"""
Alternative Keep-Alive Script (Backup Solution)
Can be deployed to:
- PythonAnywhere (free tier)
- Heroku free tier
- Any Python hosting
- Local machine (for testing)

This pings your bot every 5 minutes to prevent Render sleep.
Use GitHub Actions as primary, this as backup.
"""
import asyncio
import httpx
from datetime import datetime
import sys

# Your Render bot URL
BOT_URL = "https://api-bot-in6q.onrender.com"
PING_INTERVAL = 300  # 5 minutes in seconds

class KeepAlivePinger:
    """Pings the bot periodically"""
    
    def __init__(self, url: str, interval: int = 300):
        self.url = url
        self.interval = interval
        self.ping_count = 0
        self.success_count = 0
        self.fail_count = 0
        self.start_time = datetime.now()
    
    async def ping(self) -> bool:
        """Send a single ping"""
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                # Try health endpoint first
                response = await client.get(f"{self.url}/health")
                
                if response.status_code == 200:
                    data = response.json()
                    uptime = data.get('uptime_formatted', 'N/A')
                    print(f"✅ Ping #{self.ping_count} successful | Bot uptime: {uptime}")
                    return True
                else:
                    print(f"⚠️ Ping #{self.ping_count} returned {response.status_code}")
                    return False
                    
        except Exception as e:
            print(f"❌ Ping #{self.ping_count} failed: {e}")
            return False
    
    async def run(self):
        """Main loop - ping forever"""
        print("=" * 60)
        print("🚀 Keep-Alive Pinger Started")
        print(f"📍 Target: {self.url}")
        print(f"⏱️  Interval: {self.interval}s ({self.interval // 60} minutes)")
        print(f"🕐 Started at: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        print()
        
        try:
            while True:
                self.ping_count += 1
                timestamp = datetime.now().strftime('%H:%M:%S')
                print(f"[{timestamp}] Sending ping #{self.ping_count}...")
                
                success = await self.ping()
                
                if success:
                    self.success_count += 1
                else:
                    self.fail_count += 1
                
                # Show stats every 10 pings
                if self.ping_count % 10 == 0:
                    runtime = datetime.now() - self.start_time
                    runtime_str = str(runtime).split('.')[0]  # Remove microseconds
                    success_rate = (self.success_count / self.ping_count) * 100
                    
                    print()
                    print("-" * 60)
                    print(f"📊 Statistics (Runtime: {runtime_str})")
                    print(f"   Total pings: {self.ping_count}")
                    print(f"   Successful: {self.success_count}")
                    print(f"   Failed: {self.fail_count}")
                    print(f"   Success rate: {success_rate:.1f}%")
                    print("-" * 60)
                    print()
                
                # Wait for next ping
                await asyncio.sleep(self.interval)
                
        except KeyboardInterrupt:
            print()
            print("=" * 60)
            print("🛑 Keep-Alive Pinger Stopped (Ctrl+C)")
            print(f"📊 Final Stats:")
            print(f"   Total pings: {self.ping_count}")
            print(f"   Successful: {self.success_count}")
            print(f"   Failed: {self.fail_count}")
            print(f"   Runtime: {datetime.now() - self.start_time}")
            print("=" * 60)
            sys.exit(0)

async def main():
    """Entry point"""
    pinger = KeepAlivePinger(BOT_URL, PING_INTERVAL)
    await pinger.run()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
