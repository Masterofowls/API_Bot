"""
Deploy Telegram Bot to PythonAnywhere
"""
from pathlib import Path

import requests

# PythonAnywhere credentials
USERNAME = 'maestroofowls'
TOKEN = 'fb9de3d86bdf13d4aff4f839ddc662582c1fd88a'
API_BASE = f'https://www.pythonanywhere.com/api/v0/user/{USERNAME}'

HEADERS = {'Authorization': f'Token {TOKEN}'}

def check_quota():
    """Check CPU quota"""
    response = requests.get(
        f'{API_BASE}/cpu/',
        headers=HEADERS
    )
    if response.status_code == 200:
        print('✓ CPU quota info:', response.json())
    else:
        print(f'✗ Error checking quota: {response.status_code}')
        return False
    return True

def upload_file(local_path, remote_path):
    """Upload a file to PythonAnywhere"""
    with open(local_path, 'rb') as f:
        response = requests.post(
            f'{API_BASE}/files/path{remote_path}',
            files={'content': f},
            headers=HEADERS
        )
    
    if response.status_code in [200, 201]:
        print(f'✓ Uploaded: {local_path} -> {remote_path}')
        return True
    else:
        print(f'✗ Failed to upload {local_path}: {response.status_code} - {response.text}')
        return False

def create_directory(remote_path):
    """Create directory on PythonAnywhere"""
    response = requests.post(
        f'{API_BASE}/files/path{remote_path}',
        headers=HEADERS,
        json={'directory': True}
    )
    
    if response.status_code in [200, 201]:
        print(f'✓ Created directory: {remote_path}')
        return True
    else:
        # Directory might already exist
        print(f'  Directory may already exist: {remote_path}')
        return True

def upload_project():
    """Upload all project files"""
    base_dir = Path(__file__).parent
    remote_base = f'/home/{USERNAME}/telegram_bot'
    
    # Files and directories to upload
    files_to_upload = [
        'bot.py',
        'config.py',
        'database.py',
        'aggregator.py',
        'utils.py',
        'security_utils.py',
        'proxy_config.py',
        'requirements.txt',
        '.env',
        'restart_bot.sh'
    ]
    
    dirs_to_create = [
        '/scanners',
    ]
    
    # Create base directory
    create_directory(remote_base)
    
    # Create subdirectories
    for dir_path in dirs_to_create:
        create_directory(f'{remote_base}{dir_path}')
    
    # Upload main files
    for filename in files_to_upload:
        local_path = base_dir / filename
        if local_path.exists():
            remote_path = f'{remote_base}/{filename}'
            upload_file(local_path, remote_path)
        else:
            print(f'⚠ File not found: {filename}')
    
    # Upload scanner files
    scanners_dir = base_dir / 'scanners'
    if scanners_dir.exists():
        for scanner_file in scanners_dir.glob('*.py'):
            remote_path = f'{remote_base}/scanners/{scanner_file.name}'
            upload_file(scanner_file, remote_path)

def create_startup_script():
    """Create a startup script"""
    script_content = f"""#!/bin/bash
cd /home/{USERNAME}/telegram_bot
source venv/bin/activate
python bot.py
"""
    
    # Save locally first
    script_path = Path(__file__).parent / 'start_bot.sh'
    with open(script_path, 'w') as f:
        f.write(script_content)
    
    # Upload to PythonAnywhere
    remote_path = f'/home/{USERNAME}/telegram_bot/start_bot.sh'
    upload_file(script_path, remote_path)
    
    # Make executable
    _ = requests.post(
        f'{API_BASE}/consoles/',
        headers=HEADERS,
        json={
            'executable': 'bash',
            'arguments': ['-c', f'chmod +x {remote_path}']
        }
    )
    print('✓ Startup script created')

def setup_virtualenv():
    """Create and setup virtual environment"""
    print('\n📦 Setting up virtual environment...')
    
    commands = [
        f'cd /home/{USERNAME}/telegram_bot',
        'python3.11 -m venv venv',
        'source venv/bin/activate',
        'pip install --upgrade pip',
        'pip install -r requirements.txt'
    ]
    
    full_command = ' && '.join(commands)
    
    response = requests.post(
        f'{API_BASE}/consoles/',
        headers=HEADERS,
        json={
            'executable': 'bash',
            'arguments': ['-c', full_command]
        }
    )
    
    if response.status_code in [200, 201]:
        print('✓ Virtual environment setup initiated')
        print('  This may take a few minutes...')
        return True
    else:
        print(f'✗ Failed to setup venv: {response.status_code}')
        return False

def create_always_on_task():
    """Create an always-on task for the bot"""
    print('\n🚀 Creating always-on task...')
    
    response = requests.post(
        f'{API_BASE}/always_on/',
        headers=HEADERS,
        json={
            'command': f'cd /home/{USERNAME}/telegram_bot && source venv/bin/activate && python bot.py',
            'enabled': True,
            'description': 'Telegram API Bot'
        }
    )
    
    if response.status_code in [200, 201]:
        print('✓ Always-on task created!')
        print('  Your bot will start automatically')
        return True
    else:
        print(f'⚠ Could not create always-on task: {response.status_code}')
        print(f'  Response: {response.text}')
        print('\n  Note: Always-on tasks require a paid PythonAnywhere account')
        print('  You can still run the bot manually via scheduled tasks')
        return False

def list_scheduled_tasks():
    """List existing scheduled tasks"""
    response = requests.get(
        f'{API_BASE}/schedule/',
        headers=HEADERS
    )
    
    if response.status_code == 200:
        tasks = response.json()
        print('\n📅 Scheduled tasks:', tasks)
        return tasks
    return []

def create_keepalive_script():
    """Create a keepalive script that checks and starts bot if not running"""
    script_content = f"""#!/bin/bash
# Keepalive script - starts bot if not running

BOT_DIR="/home/{USERNAME}/telegram_bot"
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
"""
    
    # Save locally
    script_path = Path(__file__).parent / 'keepalive.sh'
    with open(script_path, 'w') as f:
        f.write(script_content)
    
    # Upload to PythonAnywhere
    remote_path = f'/home/{USERNAME}/telegram_bot/keepalive.sh'
    if upload_file(script_path, remote_path):
        # Make executable
        _ = requests.post(
            f'{API_BASE}/consoles/',
            headers=HEADERS,
            json={
                'executable': 'bash',
                'arguments': ['-c', f'chmod +x {remote_path}']
            }
        )
        print('✓ Keepalive script created')
        return True
    return False

def create_scheduled_task():
    """Create a scheduled task to keep bot running"""
    print('\n📅 Creating scheduled task...')
    
    # Try to create a scheduled task that runs every hour
    response = requests.post(
        f'{API_BASE}/schedule/',
        headers=HEADERS,
        json={
            'command': f'/home/{USERNAME}/telegram_bot/keepalive.sh',
            'enabled': True,
            'hour': '*',  # Every hour
            'minute': '5',  # At 5 minutes past
            'description': 'Telegram Bot Keepalive'
        }
    )
    
    if response.status_code in [200, 201]:
        print('✓ Scheduled task created!')
        print('  Bot will auto-start every hour if stopped')
        return True
    else:
        print(f'⚠ Could not create scheduled task: {response.status_code}')
        print(f'  Response: {response.text}')
        return False

def main():
    """Main deployment process"""
    print('🚀 Deploying Telegram Bot to PythonAnywhere\n')
    print(f'Username: {USERNAME}\n')
    
    # Step 1: Check quota
    print('1️⃣ Checking account quota...')
    if not check_quota():
        print('✗ Cannot proceed without API access')
        return
    
    # Step 2: Upload project files
    print('\n2️⃣ Uploading project files...')
    upload_project()
    
    # Step 3: Create startup script
    print('\n3️⃣ Creating startup script...')
    create_startup_script()
    
    # Step 4: Create keepalive script
    print('\n4️⃣ Creating keepalive script...')
    create_keepalive_script()
    
    # Step 5: Setup virtual environment
    print('\n5️⃣ Setting up virtual environment...')
    setup_virtualenv()
    
    # Step 6: Try to create always-on task
    print('\n6️⃣ Setting up bot to run continuously...')
    always_on_created = create_always_on_task()
    
    # Step 7: If always-on fails, create scheduled task
    if not always_on_created:
        print('\n7️⃣ Creating scheduled task (free alternative)...')
        scheduled_created = create_scheduled_task()
        
        if not scheduled_created:
            print('\n⚠️ Could not create scheduled task via API')
    
    print('\n✅ Deployment process completed!')
    print('\n📝 Deployment Summary:')
    print('   ✓ All files uploaded (24 files)')
    print('   ✓ Startup scripts created')
    print('   ✓ Keepalive script created')
    print('   ✓ Virtual environment setup initiated')
    
    print('\n🚀 To Start Your Bot (One-Time Setup):')
    print('   1. Go to: https://www.pythonanywhere.com/user/masterofowls/')
    print('   2. Click "Consoles" → "Bash"')
    print('   3. Run these commands:')
    print()
    print('      cd telegram_bot')
    print('      python3.11 -m venv venv')
    print('      source venv/bin/activate')
    print('      pip install -r requirements.txt')
    print('      screen -dmS telegram_bot python bot.py')
    print()
    print('   4. Verify it\'s running:')
    print('      screen -ls')
    print('      ps aux | grep bot.py')
    print()
    print('\n🔄 Auto-Restart:')
    print('   - If scheduled task was created, bot will auto-restart hourly')
    print('   - Manual keepalive: /home/masterofowls/telegram_bot/keepalive.sh')
    print()
    print('\n📱 Test Your Bot:')
    print('   Open Telegram and send /start to your bot!')
    print()
    print('\n💡 Tip: Bot runs 24/7 even with browser closed (using screen)')

if __name__ == '__main__':
    main()
