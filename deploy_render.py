"""
Deploy Telegram Bot to Render.com using API
"""
import requests
import json
from pathlib import Path

# Render API Configuration
API_KEY = 'rnd_NFW3mtRJty97THVedLHx3Rpr3mL6'
PROJECT_NAME = 'API_bot'
BASE_URL = 'https://api.render.com/v1'

HEADERS = {
    'Authorization': f'Bearer {API_KEY}',
    'Content-Type': 'application/json'
}

def check_services():
    """List all existing services"""
    print('📋 Checking existing services...')
    response = requests.get(
        f'{BASE_URL}/services',
        headers=HEADERS
    )
    
    if response.status_code == 200:
        services = response.json()
        print(f'✓ Found {len(services)} service(s)')
        for service in services:
            print(f"  - {service.get('name')} ({service.get('id')})")
        return services
    else:
        print(f'✗ Error: {response.status_code} - {response.text}')
        return []

def create_service():
    """Create new Render service"""
    print(f'\n🚀 Creating service: {PROJECT_NAME}...')
    
    # Read environment variables from .env
    env_vars = []
    env_file = Path(__file__).parent / '.env'
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    env_vars.append({
                        'key': key.strip(),
                        'value': value.strip()
                    })
    
    service_data = {
        'type': 'web_service',
        'name': PROJECT_NAME,
        'runtime': 'python',
        'plan': 'free',
        'buildCommand': 'pip install -r requirements.txt',
        'startCommand': 'python bot.py',
        'envVars': env_vars,
        'autoDeploy': True,
        'serviceDetails': {
            'disk': None,
            'env': 'python',
            'envSpecificDetails': {
                'pythonVersion': '3.11'
            }
        }
    }
    
    response = requests.post(
        f'{BASE_URL}/services',
        headers=HEADERS,
        json=service_data
    )
    
    if response.status_code in [200, 201]:
        service = response.json()
        print(f'✓ Service created successfully!')
        print(f"  ID: {service.get('id')}")
        print(f"  Name: {service.get('name')}")
        print(f"  URL: {service.get('url', 'N/A')}")
        return service
    else:
        print(f'✗ Error creating service: {response.status_code}')
        print(f'  Response: {response.text}')
        return None

def deploy_from_github(repo_url):
    """Deploy from GitHub repository"""
    print(f'\n📦 Deploying from GitHub: {repo_url}...')
    
    service_data = {
        'type': 'web_service',
        'name': PROJECT_NAME,
        'runtime': 'python',
        'plan': 'free',
        'repo': repo_url,
        'buildCommand': 'pip install -r requirements.txt',
        'startCommand': 'python bot.py',
        'autoDeploy': True
    }
    
    response = requests.post(
        f'{BASE_URL}/services',
        headers=HEADERS,
        json=service_data
    )
    
    if response.status_code in [200, 201]:
        service = response.json()
        print(f'✓ Service deployed!')
        print(f"  Dashboard: https://dashboard.render.com/web/{service.get('id')}")
        return service
    else:
        print(f'✗ Error: {response.status_code} - {response.text}')
        return None

def get_owner_id():
    """Get owner ID for account"""
    print('\n🔍 Getting owner ID...')
    response = requests.get(
        f'{BASE_URL}/owners',
        headers=HEADERS
    )
    
    if response.status_code == 200:
        owners = response.json()
        if owners:
            owner_id = owners[0].get('id')
            print(f'✓ Owner ID: {owner_id}')
            return owner_id
    
    print(f'✗ Error getting owner: {response.status_code}')
    return None

def main():
    print('🎨 Render.com Deployment Tool\n')
    print(f'Project: {PROJECT_NAME}')
    print(f'API Key: {API_KEY[:20]}...\n')
    
    # Check existing services
    services = check_services()
    
    # Get owner ID
    owner_id = get_owner_id()
    
    if not owner_id:
        print('\n⚠️  Could not get owner ID. Please deploy manually:')
        print('   1. Go to https://dashboard.render.com')
        print('   2. Click "New +" → "Web Service"')
        print('   3. Connect your GitHub repository')
        print('   4. Configure:')
        print(f'      - Name: {PROJECT_NAME}')
        print('      - Runtime: Python 3')
        print('      - Build Command: pip install -r requirements.txt')
        print('      - Start Command: python bot.py')
        print('      - Plan: Free')
        print('   5. Add TELEGRAM_BOT_TOKEN environment variable')
        return
    
    print('\n📝 Deployment Options:')
    print('1. Manual deployment (recommended)')
    print('2. Deploy from GitHub (requires repo URL)')
    print('\nNote: Render requires GitHub/GitLab repository for deployments.')
    print('API-only deployments without git are not supported.\n')
    
    print('✅ Next Steps:')
    print('1. Push code to GitHub:')
    print('   git init')
    print('   git add .')
    print('   git commit -m "Deploy bot"')
    print('   git remote add origin https://github.com/YOUR_USERNAME/telegram-bot.git')
    print('   git push -u origin main')
    print()
    print('2. Deploy on Render Dashboard:')
    print('   → https://dashboard.render.com/create?type=web')
    print(f'   → Connect your GitHub repo')
    print(f'   → Name: {PROJECT_NAME}')
    print('   → Runtime: Python 3')
    print('   → Build: pip install -r requirements.txt')
    print('   → Start: python bot.py')
    print()
    print('Your bot will be live in ~2 minutes! 🚀')

if __name__ == '__main__':
    main()
