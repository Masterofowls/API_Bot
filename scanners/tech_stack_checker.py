"""Technology stack detection module"""
from typing import Any, Dict, List

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class TechStackChecker:
    """Detect technology stack used by web resources"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Technology signatures
        self.technologies = {
            # CMS
            'WordPress': ['wp-content', 'wp-includes', '/wp-json/'],
            'Drupal': ['/sites/default/', 'Drupal.settings', '/misc/drupal.js'],
            'Joomla': ['/components/com_', '/modules/mod_', 'Joomla!'],
            'Magento': ['/skin/frontend/', 'Mage.Cookies', '/magento_version'],
            'Shopify': ['cdn.shopify.com', 'shopify-analytics'],
            'Wix': ['wix.com', 'wixstatic.com'],
            'Squarespace': ['squarespace.com', 'squarespace-cdn'],
            'Webflow': ['webflow.io', 'webflow.com'],
            
            # Frameworks
            'React': ['react', '_jsx', '__react', 'react-dom'],
            'Vue.js': ['vue.js', '__vue__', 'vue-router'],
            'Angular': ['ng-version', 'angular', '@angular'],
            'Next.js': ['__NEXT_DATA__', '_next/static'],
            'Nuxt.js': ['__NUXT__', '_nuxt/'],
            'Gatsby': ['gatsby', '___gatsby'],
            'Svelte': ['svelte'],
            
            # JavaScript Libraries
            'jQuery': ['jquery', 'jQuery'],
            'Bootstrap': ['bootstrap', 'Bootstrap'],
            'Tailwind CSS': ['tailwindcss', 'tailwind'],
            
            # Analytics
            'Google Analytics': ['google-analytics.com/analytics.js', 'GoogleAnalyticsObject', 'gtag'],
            'Google Tag Manager': ['googletagmanager.com/gtm.js', 'GTM-'],
            'Facebook Pixel': ['facebook.net/en_US/fbevents.js', 'fbq('],
            'Hotjar': ['hotjar.com', 'hjid'],
            
            # E-commerce
            'WooCommerce': ['woocommerce', 'wc-'],
            'PrestaShop': ['prestashop', '/modules/'],
            
            # Server Software (from headers)
            'Nginx': [],
            'Apache': [],
            'Microsoft-IIS': [],
            'LiteSpeed': [],
        }
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect technology stack
        
        Returns:
            dict: {
                'technologies': list,
                'cms': str,
                'framework': str,
                'server': str,
                'analytics': list,
                'details': list
            }
        """
        logger.info(f"Checking tech stack for: {url}")
        
        result = {
            'technologies': [],
            'cms': None,
            'framework': None,
            'server': None,
            'analytics': [],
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
                
                # Check server from headers
                server_header = response.headers.get('server', '').lower()
                if server_header:
                    for tech in ['nginx', 'apache', 'microsoft-iis', 'litespeed']:
                        if tech in server_header:
                            result['server'] = tech.title()
                            result['technologies'].append(result['server'])
                            break
                
                # Check X-Powered-By header
                powered_by = response.headers.get('x-powered-by', '')
                if powered_by:
                    result['details'].append(f"Powered by: {powered_by}")
                    result['technologies'].append(powered_by)
                
                # Parse HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                html_content = response.text.lower()
                
                # Detect technologies
                detected = self._detect_technologies(soup, html_content)
                result['technologies'].extend(detected)
                result['technologies'] = list(set(result['technologies']))  # Remove duplicates
                
                # Categorize
                cms_list = ['WordPress', 'Drupal', 'Joomla', 'Magento', 'Shopify', 'Wix', 'Squarespace', 'Webflow']
                framework_list = ['React', 'Vue.js', 'Angular', 'Next.js', 'Nuxt.js', 'Gatsby', 'Svelte']
                analytics_list = ['Google Analytics', 'Google Tag Manager', 'Facebook Pixel', 'Hotjar']
                
                for tech in result['technologies']:
                    if tech in cms_list and not result['cms']:
                        result['cms'] = tech
                    if tech in framework_list and not result['framework']:
                        result['framework'] = tech
                    if tech in analytics_list:
                        result['analytics'].append(tech)
                
                # Add details
                if result['cms']:
                    result['details'].append(f"CMS: {result['cms']}")
                if result['framework']:
                    result['details'].append(f"Framework: {result['framework']}")
                if result['server']:
                    result['details'].append(f"Server: {result['server']}")
                if result['analytics']:
                    result['details'].append(f"Analytics: {', '.join(result['analytics'][:2])}")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking tech stack for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _detect_technologies(self, soup: BeautifulSoup, html: str) -> List[str]:
        """Detect technologies from HTML content"""
        detected = []
        
        for tech, signatures in self.technologies.items():
            for signature in signatures:
                if signature.lower() in html:
                    detected.append(tech)
                    break
        
        return detected
