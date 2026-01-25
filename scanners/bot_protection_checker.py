"""Bot protection detection module"""
from typing import Any, Dict, List

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class BotProtectionChecker:
    """Detect bot protection mechanisms (CAPTCHA, anti-bot, etc.)"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Known CAPTCHA providers
        self.captcha_providers = {
            'recaptcha': 'Google reCAPTCHA',
            'hcaptcha': 'hCaptcha',
            'funcaptcha': 'FunCaptcha (Arkose Labs)',
            'cloudflare': 'Cloudflare Turnstile',
            'captcha.com': 'Captcha.com',
            'solvemedia': 'Solve Media',
            'geetest': 'GeeTest',
            'amazon': 'AWS WAF CAPTCHA',
        }
        
        # Bot protection services
        self.protection_services = {
            'cloudflare': 'Cloudflare',
            'akamai': 'Akamai Bot Manager',
            'imperva': 'Imperva',
            'datadome': 'DataDome',
            'perimeterx': 'PerimeterX',
            'shape': 'Shape Security',
            'kasada': 'Kasada',
            'distil': 'Distil Networks',
        }
        
        # Headers that indicate bot protection
        self.protection_headers = [
            'cf-ray',  # Cloudflare
            'cf-mitigated',
            'x-akamai',
            'x-datadome',
            'x-px',  # PerimeterX
            'x-distil-cs',
        ]
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect bot protection mechanisms
        
        Returns:
            dict: {
                'has_protection': bool,
                'protection_type': str (captcha/waf/bot-detection/rate-limit),
                'providers': list,
                'captcha_detected': bool,
                'challenge_detected': bool,
                'confidence': str,
                'details': list
            }
        """
        logger.info(f"Checking bot protection for: {url}")
        
        result = {
            'has_protection': False,
            'protection_type': [],
            'providers': [],
            'captcha_detected': False,
            'challenge_detected': False,
            'confidence': 'low',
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
                
                # Check 1: HTTP status codes indicating protection
                if response.status_code in [403, 429, 503]:
                    result['has_protection'] = True
                    result['challenge_detected'] = True
                    result['details'].append(f"HTTP {response.status_code} - Access restricted")
                    if response.status_code == 429:
                        result['protection_type'].append('Rate Limiting')
                        result['confidence'] = 'high'
                
                # Check 2: Response headers
                headers_found = self._check_headers(response.headers)
                if headers_found:
                    result['has_protection'] = True
                    result['providers'].extend(headers_found)
                    result['details'].append(f"Protection headers: {', '.join(headers_found)}")
                    result['confidence'] = 'high'
                
                # Parse HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Check 3: CAPTCHA detection
                captcha_info = self._check_captcha(soup, response.text)
                if captcha_info:
                    result['has_protection'] = True
                    result['captcha_detected'] = True
                    result['providers'].extend(captcha_info)
                    result['protection_type'].append('CAPTCHA')
                    result['details'].append(f"CAPTCHA: {', '.join(captcha_info)}")
                    result['confidence'] = 'high'
                
                # Check 4: Cloudflare challenge page
                if self._check_cloudflare_challenge(soup, response.text):
                    result['has_protection'] = True
                    result['challenge_detected'] = True
                    result['providers'].append('Cloudflare Challenge')
                    result['protection_type'].append('Browser Challenge')
                    result['details'].append('Cloudflare browser challenge detected')
                    result['confidence'] = 'high'
                
                # Check 5: JavaScript challenges
                js_challenge = self._check_js_challenge(soup)
                if js_challenge:
                    result['has_protection'] = True
                    result['challenge_detected'] = True
                    result['protection_type'].append('JavaScript Challenge')
                    result['details'].append('JavaScript-based challenge detected')
                    if result['confidence'] == 'low':
                        result['confidence'] = 'medium'
                
                # Check 6: Rate limiting indicators
                if self._check_rate_limiting(response.headers, response.text):
                    result['has_protection'] = True
                    result['protection_type'].append('Rate Limiting')
                    result['details'].append('Rate limiting detected')
                    if result['confidence'] == 'low':
                        result['confidence'] = 'medium'
                
                # Check 7: Bot detection scripts
                bot_detection = self._check_bot_detection_scripts(soup, response.text)
                if bot_detection:
                    result['has_protection'] = True
                    result['providers'].extend(bot_detection)
                    result['protection_type'].append('Bot Detection')
                    result['details'].append(f"Bot detection: {', '.join(bot_detection)}")
                    result['confidence'] = 'high'
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking bot protection for {url}: {e}")
            result['error'] = str(e)
        
        # Clean up duplicates
        result['providers'] = list(set(result['providers']))
        result['protection_type'] = list(set(result['protection_type']))
        
        return result
    
    def _check_headers(self, headers: httpx.Headers) -> List[str]:
        """Check for bot protection headers"""
        found = []
        
        for header_key in headers.keys():
            header_lower = header_key.lower()
            
            if header_lower.startswith('cf-'):
                if 'Cloudflare' not in found:
                    found.append('Cloudflare')
            elif header_lower.startswith('x-akamai'):
                if 'Akamai' not in found:
                    found.append('Akamai')
            elif header_lower.startswith('x-datadome'):
                if 'DataDome' not in found:
                    found.append('DataDome')
            elif header_lower.startswith('x-px'):
                if 'PerimeterX' not in found:
                    found.append('PerimeterX')
        
        return found
    
    def _check_captcha(self, soup: BeautifulSoup, html: str) -> List[str]:
        """Check for CAPTCHA implementations"""
        found = []
        
        # Google reCAPTCHA
        if soup.find_all('div', class_='g-recaptcha') or 'grecaptcha' in html:
            found.append('Google reCAPTCHA')
        
        # hCaptcha
        if soup.find_all('div', class_='h-captcha') or 'hcaptcha' in html:
            found.append('hCaptcha')
        
        # Cloudflare Turnstile
        if 'turnstile' in html.lower() and 'cloudflare' in html.lower():
            found.append('Cloudflare Turnstile')
        
        # FunCaptcha
        if 'funcaptcha' in html.lower() or 'arkose' in html.lower():
            found.append('FunCaptcha')
        
        # GeeTest
        if 'geetest' in html.lower():
            found.append('GeeTest')
        
        # Check for CAPTCHA scripts
        for script in soup.find_all('script', src=True):
            src = script['src'].lower()
            if 'recaptcha' in src:
                if 'Google reCAPTCHA' not in found:
                    found.append('Google reCAPTCHA')
            elif 'hcaptcha' in src:
                if 'hCaptcha' not in found:
                    found.append('hCaptcha')
        
        return found
    
    def _check_cloudflare_challenge(self, soup: BeautifulSoup, html: str) -> bool:
        """Check for Cloudflare challenge page"""
        # Common Cloudflare challenge indicators
        if 'Checking your browser' in html:
            return True
        if 'Cloudflare Ray ID' in html:
            return True
        if soup.find('div', id='cf-error-details'):
            return True
        if 'cf-browser-verification' in html:
            return True
        
        return False
    
    def _check_js_challenge(self, soup: BeautifulSoup) -> bool:
        """Check for JavaScript-based challenges"""
        # Look for common JS challenge patterns
        for script in soup.find_all('script'):
            script_text = script.string or ''
            if any(keyword in script_text.lower() for keyword in [
                'challenge',
                'verify',
                'browser check',
                'anti-bot',
                'bot detection'
            ]):
                return True
        
        return False
    
    def _check_rate_limiting(self, headers: httpx.Headers, html: str) -> bool:
        """Check for rate limiting"""
        # Check for rate limit headers
        rate_limit_headers = [
            'x-ratelimit-limit',
            'x-rate-limit-limit',
            'ratelimit-limit',
            'retry-after'
        ]
        
        for header in rate_limit_headers:
            if header in [h.lower() for h in headers.keys()]:
                return True
        
        # Check for rate limit messages in HTML
        if any(msg in html.lower() for msg in [
            'rate limit',
            'too many requests',
            'slow down',
            'try again later'
        ]):
            return True
        
        return False
    
    def _check_bot_detection_scripts(self, soup: BeautifulSoup, html: str) -> List[str]:
        """Check for bot detection scripts"""
        found = []
        
        # Check script sources
        for script in soup.find_all('script', src=True):
            src = script['src'].lower()
            
            for service_key, service_name in self.protection_services.items():
                if service_key in src and service_name not in found:
                    found.append(service_name)
        
        # Check inline scripts and HTML
        html_lower = html.lower()
        for service_key, service_name in self.protection_services.items():
            if service_key in html_lower and service_name not in found:
                found.append(service_name)
        
        return found
