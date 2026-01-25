"""CORS detection module"""
from typing import Any, Dict

import httpx
from loguru import logger

import config


class CORSChecker:
    """Check CORS (Cross-Origin Resource Sharing) configuration"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check CORS configuration
        
        Returns:
            dict: {
                'cors_enabled': bool,
                'allow_origin': str,
                'allow_methods': list,
                'allow_headers': list,
                'allow_credentials': bool,
                'max_age': int,
                'security_level': str (strict/moderate/permissive/unsafe),
                'details': list
            }
        """
        logger.info(f"Checking CORS for: {url}")
        
        result = {
            'cors_enabled': False,
            'allow_origin': None,
            'allow_methods': [],
            'allow_headers': [],
            'allow_credentials': False,
            'max_age': None,
            'security_level': 'unknown',
            'details': []
        }
        
        try:
            # Ensure URL has scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
                headers={
                    'User-Agent': config.USER_AGENT,
                    'Origin': 'https://example.com'  # Test CORS with fake origin
                }
            ) as client:
                # Try OPTIONS request (preflight)
                try:
                    options_response = await client.options(url, timeout=5)
                    headers = options_response.headers
                except Exception:
                    # If OPTIONS fails, try GET
                    response = await client.get(url)
                    headers = response.headers
                
                # Check CORS headers
                if 'access-control-allow-origin' in headers:
                    result['cors_enabled'] = True
                    result['allow_origin'] = headers['access-control-allow-origin']
                    result['details'].append(f"Origin: {result['allow_origin']}")
                
                if 'access-control-allow-methods' in headers:
                    result['allow_methods'] = [m.strip() for m in headers['access-control-allow-methods'].split(',')]
                    result['details'].append(f"Methods: {', '.join(result['allow_methods'])}")
                
                if 'access-control-allow-headers' in headers:
                    result['allow_headers'] = [h.strip() for h in headers['access-control-allow-headers'].split(',')]
                
                if 'access-control-allow-credentials' in headers:
                    result['allow_credentials'] = headers['access-control-allow-credentials'].lower() == 'true'
                    if result['allow_credentials']:
                        result['details'].append("Credentials: Allowed")
                
                if 'access-control-max-age' in headers:
                    try:
                        result['max_age'] = int(headers['access-control-max-age'])
                    except ValueError:
                        pass
                
                # Determine security level
                if result['cors_enabled']:
                    result['security_level'] = self._determine_security_level(result)
                    result['details'].append(f"Security: {result['security_level']}")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking CORS for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _determine_security_level(self, result: Dict[str, Any]) -> str:
        """Determine CORS security level"""
        origin = result.get('allow_origin', '')
        
        # Unsafe: allows all origins with credentials
        if origin == '*' and result.get('allow_credentials'):
            return 'unsafe'
        
        # Permissive: allows all origins
        if origin == '*':
            return 'permissive'
        
        # Strict: specific origin only
        if origin and origin != '*' and not result.get('allow_credentials'):
            return 'strict'
        
        # Moderate: specific origin with credentials
        if origin and origin != '*' and result.get('allow_credentials'):
            return 'moderate'
        
        return 'unknown'
