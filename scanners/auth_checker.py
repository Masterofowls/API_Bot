"""Authentication provider detection module"""
from typing import Any, Dict

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class AuthChecker:
    """Detect authentication providers"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Auth provider signatures
        self.auth_providers = {
            'Google OAuth': ['accounts.google.com', 'gsi/client', 'Sign in with Google'],
            'Facebook Login': ['facebook.com/login', 'fb-login', 'Login with Facebook'],
            'GitHub OAuth': ['github.com/login/oauth', 'Sign in with GitHub'],
            'Microsoft': ['login.microsoftonline.com', 'Sign in with Microsoft'],
            'Apple': ['appleid.apple.com', 'Sign in with Apple'],
            'Twitter': ['twitter.com/oauth', 'Sign in with Twitter'],
            'LinkedIn': ['linkedin.com/oauth', 'Sign in with LinkedIn'],
            'Auth0': ['auth0.com', 'auth0'],
            'Okta': ['okta.com', 'oktacdn'],
            'Firebase Auth': ['firebaseapp.com', 'firebase-auth'],
            'AWS Cognito': ['cognito', 'amazoncognito'],
        }
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect authentication providers
        
        Returns:
            dict: {
                'has_auth': bool,
                'auth_providers': list,
                'oauth_detected': bool,
                'sso_detected': bool,
                'details': list
            }
        """
        logger.info(f"Checking auth providers for: {url}")
        
        result = {
            'has_auth': False,
            'auth_providers': [],
            'oauth_detected': False,
            'sso_detected': False,
            'details': []
        }
        
        try:
            # Ensure URL has scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
                headers={'User-Agent': config.USER_AGENT}
            ) as client:
                response = await client.get(url)
                
                if response.status_code != 200:
                    result['error'] = f"HTTP {response.status_code}"
                    return result
                
                soup = BeautifulSoup(response.text, 'html.parser')
                html_lower = response.text.lower()
                
                # Detect auth providers
                for provider, signatures in self.auth_providers.items():
                    for signature in signatures:
                        if signature.lower() in html_lower:
                            result['auth_providers'].append(provider)
                            result['has_auth'] = True
                            break
                
                # Remove duplicates
                result['auth_providers'] = list(set(result['auth_providers']))
                
                # Check for OAuth
                if 'oauth' in html_lower or 'authorize' in html_lower:
                    result['oauth_detected'] = True
                
                # Check for SSO
                if 'sso' in html_lower or 'single sign' in html_lower or 'saml' in html_lower:
                    result['sso_detected'] = True
                
                # Check for login forms
                login_forms = soup.find_all('form')
                has_login_form = False
                for form in login_forms:
                    form_text = str(form).lower()
                    if any(kw in form_text for kw in ['login', 'signin', 'password', 'email']):
                        has_login_form = True
                        break
                
                if has_login_form:
                    result['has_auth'] = True
                    result['details'].append("Login form detected")
                
                # Add details
                if result['auth_providers']:
                    providers = ', '.join(result['auth_providers'][:3])
                    result['details'].append(f"Providers: {providers}")
                if result['oauth_detected']:
                    result['details'].append("OAuth supported")
                if result['sso_detected']:
                    result['details'].append("SSO detected")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking auth for {url}: {e}")
            result['error'] = str(e)
        
        return result
