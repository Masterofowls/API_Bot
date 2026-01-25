"""Paywall detector module - detects if resource is behind a paywall"""
from typing import Any, Dict

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class PaywallChecker:
    """Detect if resource is behind a paywall"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        self.paywall_indicators = config.PAYWALL_KEYWORDS
        
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check if resource is behind a paywall
        
        Returns:
            dict: {
                'detected': bool,
                'confidence': float,  # 0.0 to 1.0
                'indicators': list,
                'type': str,  # 'hard', 'soft', 'metered', 'none'
                'message': str
            }
        """
        logger.info(f"Checking paywall for: {url}")
        
        result = {
            'detected': False,
            'confidence': 0.0,
            'indicators': [],
            'type': 'none',
            'message': 'No paywall detected',
            'status': 'OK'
        }
        
        try:
            # Ensure URL has scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            async with httpx.AsyncClient(
                timeout=self.timeout,
                verify=False,
                follow_redirects=True
            ) as client:
                # Make request
                response = await client.get(
                    url,
                    headers={'User-Agent': config.USER_AGENT}
                )
                
                # Check status code
                if response.status_code == 402:
                    result['detected'] = True
                    result['confidence'] = 1.0
                    result['type'] = 'hard'
                    result['indicators'].append('HTTP 402 Payment Required')
                    result['message'] = 'Hard paywall detected (HTTP 402)'
                    return result
                
                # Parse content
                soup = BeautifulSoup(response.text, 'html.parser')
                text_content = soup.get_text().lower()
                
                # Check for paywall indicators in content
                found_indicators = []
                for keyword in self.paywall_indicators:
                    if keyword.lower() in text_content:
                        found_indicators.append(keyword)
                
                # Check for paywall-specific elements
                paywall_elements = soup.find_all(
                    class_=lambda x: x and any(
                        word in str(x).lower() 
                        for word in ['paywall', 'subscription', 'premium', 'locked']
                    )
                )
                
                if paywall_elements:
                    found_indicators.append(f"{len(paywall_elements)} paywall-related elements")
                
                # Check for registration walls
                registration_forms = soup.find_all('form', 
                    class_=lambda x: x and any(
                        word in str(x).lower() 
                        for word in ['register', 'signup', 'login']
                    )
                )
                
                # Check meta tags
                meta_tags = soup.find_all('meta')
                for meta in meta_tags:
                    content = meta.get('content', '').lower()
                    if any(word in content for word in ['premium', 'subscriber', 'paywall']):
                        found_indicators.append('Paywall meta tag found')
                        break
                
                # Calculate confidence and type
                if found_indicators:
                    result['detected'] = True
                    result['indicators'] = found_indicators
                    result['confidence'] = min(len(found_indicators) / 5.0, 1.0)
                    
                    # Determine paywall type
                    if 'register' in text_content or registration_forms:
                        result['type'] = 'soft'
                        result['message'] = 'Soft paywall detected (registration required)'
                    elif 'articles remaining' in text_content or 'free articles' in text_content:
                        result['type'] = 'metered'
                        result['message'] = 'Metered paywall detected'
                    else:
                        result['type'] = 'hard'
                        result['message'] = 'Paywall likely present'
                
                # Check if content is severely limited (might indicate paywall)
                if len(response.text) < 1000 and response.status_code == 200:
                    result['indicators'].append('Very limited content (possible paywall)')
                    result['confidence'] = max(result['confidence'], 0.3)
                    
        except httpx.TimeoutException:
            result['status'] = 'TIMEOUT'
            result['message'] = 'Request timed out'
            logger.warning(f"Timeout checking paywall for {url}")
            
        except Exception as e:
            result['status'] = 'ERROR'
            result['message'] = f'Error: {str(e)}'
            logger.error(f"Error checking paywall for {url}: {e}")
        
        return result
    
    async def check_with_different_agents(self, url: str) -> Dict[str, Any]:
        """Check with different user agents to detect paywalls"""
        user_agents = [
            config.USER_AGENT,
            'Googlebot/2.1 (+http://www.google.com/bot.html)',  # Google bot
            'Mozilla/5.0 (compatible; Bingbot/2.0; +http://www.bing.com/bingbot.htm)',  # Bing bot
        ]
        
        results = {}
        
        async with httpx.AsyncClient(timeout=self.timeout, verify=False) as client:
            for i, ua in enumerate(user_agents):
                try:
                    response = await client.get(url, headers={'User-Agent': ua})
                    results[f'agent_{i}'] = {
                        'status_code': response.status_code,
                        'content_length': len(response.text)
                    }
                except Exception as e:
                    results[f'agent_{i}'] = {'error': str(e)}
        
        # If bots get more content, likely a soft paywall
        if len(results) > 1:
            lengths = [
                r.get('content_length', 0) 
                for r in results.values() 
                if 'content_length' in r
            ]
            if lengths and max(lengths) > min(lengths) * 2:
                return {
                    'bot_advantage': True,
                    'message': 'Bots receive more content - soft paywall likely'
                }
        
        return {'bot_advantage': False}
