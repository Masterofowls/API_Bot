"""Advertising detection module"""
from typing import Any, Dict, List

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class AdvertisingChecker:
    """Detect advertising on web resources"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Common ad network domains and patterns
        self.ad_networks = [
            'doubleclick.net',
            'googlesyndication.com',
            'googleadservices.com',
            'adservice.google.com',
            'amazon-adsystem.com',
            'advertising.com',
            'adnxs.com',  # AppNexus
            'adsrvr.org',  # The Trade Desk
            'rubiconproject.com',
            'pubmatic.com',
            'criteo.com',
            'taboola.com',
            'outbrain.com',
            'media.net',
            'bing.com/ads',
            'facebook.net/ads',
            'ads.twitter.com',
            'ads.linkedin.com',
            'ads.pinterest.com',
            'ads.tiktok.com',
            'ad.plus',
            'admob.com',
            'adcolony.com',
            'inmobi.com',
            'mopub.com',
            'chartboost.com',
        ]
        
        # Ad-related keywords in HTML/JS
        self.ad_keywords = [
            'advertisement',
            'google_ad',
            'adsense',
            'ad-slot',
            'ad-container',
            'ad-banner',
            'adsbygoogle',
            'sponsored-content',
            'native-ad',
            'promotional-content',
        ]
        
        # Common ad element classes/IDs
        self.ad_selectors = [
            '.advertisement',
            '.ad-banner',
            '.ad-container',
            '.google-ad',
            '.sponsored',
            '#ad-slot',
            '[id*="google_ads"]',
            '[class*="adsbygoogle"]',
            'ins.adsbygoogle',
            'iframe[src*="doubleclick"]',
            'iframe[src*="googlesyndication"]',
            'div[data-ad-slot]',
        ]
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect advertising on web resource
        
        Returns:
            dict: {
                'has_ads': bool,
                'ad_networks': list,
                'ad_count': int,
                'ad_types': list (display, video, native, etc.),
                'confidence': str,
                'details': list
            }
        """
        logger.info(f"Checking advertising for: {url}")
        
        result = {
            'has_ads': False,
            'ad_networks': [],
            'ad_count': 0,
            'ad_types': [],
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
                
                if response.status_code != 200:
                    result['error'] = f"HTTP {response.status_code}"
                    return result
                
                # Parse HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                
                # Check 1: Scan for ad network domains in scripts/iframes
                ad_networks_found = self._check_ad_networks(soup, response.text)
                if ad_networks_found:
                    result['has_ads'] = True
                    result['ad_networks'] = ad_networks_found
                    result['confidence'] = 'high'
                    result['details'].append(f"Ad networks detected: {', '.join(ad_networks_found[:5])}")
                
                # Check 2: Look for ad-related elements
                ad_elements = self._check_ad_elements(soup)
                if ad_elements > 0:
                    result['has_ads'] = True
                    result['ad_count'] = ad_elements
                    result['details'].append(f"Found {ad_elements} ad element(s)")
                    if result['confidence'] == 'low':
                        result['confidence'] = 'medium'
                
                # Check 3: Detect ad keywords in HTML
                ad_keywords_found = self._check_ad_keywords(response.text)
                if ad_keywords_found:
                    result['has_ads'] = True
                    result['details'].append(f"Ad keywords: {', '.join(ad_keywords_found[:3])}")
                    if result['confidence'] == 'low':
                        result['confidence'] = 'medium'
                
                # Check 4: Identify ad types
                ad_types = self._identify_ad_types(soup, response.text)
                if ad_types:
                    result['ad_types'] = ad_types
                    result['details'].append(f"Ad types: {', '.join(ad_types)}")
                
                # Check 5: Google AdSense specific detection
                if self._check_google_adsense(soup, response.text):
                    if 'Google AdSense' not in result['ad_networks']:
                        result['ad_networks'].append('Google AdSense')
                    result['has_ads'] = True
                    result['confidence'] = 'high'
                    result['details'].append('Google AdSense detected')
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking advertising for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _check_ad_networks(self, soup: BeautifulSoup, html: str) -> List[str]:
        """Check for known ad network domains"""
        found_networks = []
        
        # Check script sources
        for script in soup.find_all('script', src=True):
            src = script['src'].lower()
            for network in self.ad_networks:
                if network in src and network not in found_networks:
                    found_networks.append(network)
        
        # Check iframe sources
        for iframe in soup.find_all('iframe', src=True):
            src = iframe['src'].lower()
            for network in self.ad_networks:
                if network in src and network not in found_networks:
                    found_networks.append(network)
        
        # Check in HTML content
        html_lower = html.lower()
        for network in self.ad_networks:
            if network in html_lower and network not in found_networks:
                found_networks.append(network)
        
        return found_networks
    
    def _check_ad_elements(self, soup: BeautifulSoup) -> int:
        """Count ad-related elements"""
        count = 0
        
        for selector in self.ad_selectors:
            try:
                elements = soup.select(selector)
                count += len(elements)
            except Exception:
                continue
        
        return count
    
    def _check_ad_keywords(self, html: str) -> List[str]:
        """Check for ad-related keywords"""
        found_keywords = []
        html_lower = html.lower()
        
        for keyword in self.ad_keywords:
            if keyword in html_lower and keyword not in found_keywords:
                found_keywords.append(keyword)
        
        return found_keywords
    
    def _identify_ad_types(self, soup: BeautifulSoup, html: str) -> List[str]:
        """Identify types of ads present"""
        ad_types = []
        
        # Display ads
        if soup.find_all('ins', class_='adsbygoogle'):
            ad_types.append('Display')
        
        # Video ads
        if 'video-ad' in html.lower() or 'videoad' in html.lower():
            ad_types.append('Video')
        
        # Native ads
        if 'native-ad' in html.lower() or 'sponsored-content' in html.lower():
            ad_types.append('Native')
        
        # Banner ads
        if 'ad-banner' in html.lower() or 'banner-ad' in html.lower():
            ad_types.append('Banner')
        
        # Popup/Interstitial
        if 'popup-ad' in html.lower() or 'interstitial' in html.lower():
            ad_types.append('Popup/Interstitial')
        
        return ad_types
    
    def _check_google_adsense(self, soup: BeautifulSoup, html: str) -> bool:
        """Specific check for Google AdSense"""
        # Check for AdSense script
        for script in soup.find_all('script', src=True):
            if 'adsbygoogle.js' in script['src']:
                return True
        
        # Check for AdSense elements
        if soup.find_all('ins', class_='adsbygoogle'):
            return True
        
        # Check in HTML
        if 'adsbygoogle' in html.lower():
            return True
        
        return False
