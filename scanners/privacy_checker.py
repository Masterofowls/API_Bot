"""Privacy checker module"""
from typing import Any, Dict

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class PrivacyChecker:
    """Check privacy-related elements"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check privacy elements
        
        Returns:
            dict: {
                'has_privacy_policy': bool,
                'has_cookie_consent': bool,
                'has_terms': bool,
                'gdpr_compliant': bool,
                'cookie_count': int,
                'tracking_count': int,
                'privacy_score': int (0-100),
                'details': list
            }
        """
        logger.info(f"Checking privacy for: {url}")
        
        result = {
            'has_privacy_policy': False,
            'has_cookie_consent': False,
            'has_terms': False,
            'gdpr_compliant': False,
            'cookie_count': 0,
            'tracking_count': 0,
            'privacy_score': 0,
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
                
                # Check for privacy policy
                privacy_keywords = ['privacy policy', 'privacy-policy', 'privacypolicy', '/privacy']
                for link in soup.find_all('a', href=True):
                    href = link['href'].lower()
                    text = link.get_text().lower()
                    if any(kw in href or kw in text for kw in privacy_keywords):
                        result['has_privacy_policy'] = True
                        result['details'].append("Privacy policy link found")
                        break
                
                # Check for cookie consent banner
                cookie_keywords = ['cookie consent', 'cookie-consent', 'accept cookies', 'cookie policy', 'cookie notice']
                if any(kw in html_lower for kw in cookie_keywords):
                    result['has_cookie_consent'] = True
                    result['details'].append("Cookie consent detected")
                
                # Check for Terms of Service
                terms_keywords = ['terms of service', 'terms and conditions', '/terms', 'tos']
                for link in soup.find_all('a', href=True):
                    href = link['href'].lower()
                    text = link.get_text().lower()
                    if any(kw in href or kw in text for kw in terms_keywords):
                        result['has_terms'] = True
                        result['details'].append("Terms of Service found")
                        break
                
                # Check for GDPR compliance indicators
                gdpr_keywords = ['gdpr', 'general data protection', 'data protection', 'right to be forgotten']
                if any(kw in html_lower for kw in gdpr_keywords):
                    result['gdpr_compliant'] = True
                    result['details'].append("GDPR compliance mentioned")
                
                # Count cookies from response
                cookies = response.cookies
                result['cookie_count'] = len(cookies)
                
                # Count tracking scripts
                tracking_domains = [
                    'google-analytics.com',
                    'googletagmanager.com',
                    'facebook.net',
                    'doubleclick.net',
                    'analytics',
                    'tracking'
                ]
                
                tracking_count = 0
                for script in soup.find_all('script', src=True):
                    src = script['src'].lower()
                    if any(domain in src for domain in tracking_domains):
                        tracking_count += 1
                
                result['tracking_count'] = tracking_count
                if tracking_count > 0:
                    result['details'].append(f"Tracking scripts: {tracking_count}")
                
                # Calculate privacy score
                result['privacy_score'] = self._calculate_privacy_score(result)
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking privacy for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _calculate_privacy_score(self, result: Dict[str, Any]) -> int:
        """Calculate privacy score"""
        score = 0
        
        if result['has_privacy_policy']:
            score += 30
        if result['has_cookie_consent']:
            score += 25
        if result['has_terms']:
            score += 15
        if result['gdpr_compliant']:
            score += 20
        
        # Deduct for excessive tracking
        if result['tracking_count'] > 5:
            score -= 10
        
        return max(0, min(score, 100))
