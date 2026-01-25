"""Mobile compatibility checker module"""
from typing import Any, Dict

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class MobileChecker:
    """Check mobile compatibility and responsive design"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check mobile compatibility
        
        Returns:
            dict: {
                'mobile_friendly': bool,
                'has_viewport': bool,
                'viewport_content': str,
                'responsive_design': bool,
                'has_amp': bool,
                'mobile_score': int (0-100),
                'details': list
            }
        """
        logger.info(f"Checking mobile compatibility for: {url}")
        
        result = {
            'mobile_friendly': False,
            'has_viewport': False,
            'viewport_content': None,
            'responsive_design': False,
            'has_amp': False,
            'mobile_score': 0,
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
                
                # Check viewport meta tag
                viewport = soup.find('meta', attrs={'name': 'viewport'})
                if viewport and viewport.get('content'):
                    result['has_viewport'] = True
                    result['viewport_content'] = viewport['content']
                    result['details'].append("Viewport meta tag: ✅")
                    
                    # Check if viewport is properly configured
                    content = viewport['content'].lower()
                    if 'width=device-width' in content:
                        result['responsive_design'] = True
                        result['details'].append("Responsive viewport detected")
                else:
                    result['details'].append("Missing viewport meta tag")
                
                # Check for responsive CSS
                html_lower = response.text.lower()
                if '@media' in html_lower or 'media query' in html_lower:
                    result['responsive_design'] = True
                    result['details'].append("Media queries detected")
                
                # Check for AMP (Accelerated Mobile Pages)
                if soup.find('html', attrs={'amp': True}) or soup.find('html', attrs={'⚡': True}):
                    result['has_amp'] = True
                    result['details'].append("AMP support: ✅")
                
                # Check for mobile-specific meta tags
                apple_mobile = soup.find('meta', attrs={'name': 'apple-mobile-web-app-capable'})
                if apple_mobile:
                    result['details'].append("iOS web app capable")
                
                # Check for touch icons
                touch_icons = soup.find_all('link', attrs={'rel': lambda x: x and 'icon' in x.lower() and 'touch' in x.lower()})
                if touch_icons:
                    result['details'].append(f"Touch icons: {len(touch_icons)}")
                
                # Determine mobile friendliness
                result['mobile_friendly'] = result['has_viewport'] and result['responsive_design']
                
                # Calculate mobile score
                result['mobile_score'] = self._calculate_mobile_score(result)
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking mobile for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _calculate_mobile_score(self, result: Dict[str, Any]) -> int:
        """Calculate mobile compatibility score"""
        score = 0
        
        if result['has_viewport']:
            score += 40
        if result['responsive_design']:
            score += 40
        if result['has_amp']:
            score += 20
        
        return min(score, 100)
