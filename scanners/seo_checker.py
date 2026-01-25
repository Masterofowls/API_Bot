"""SEO analyzer module"""
from typing import Any, Dict

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class SEOChecker:
    """Analyze SEO elements of web pages"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Analyze SEO elements
        
        Returns:
            dict: {
                'has_title': bool,
                'title_length': int,
                'has_description': bool,
                'description_length': int,
                'has_keywords': bool,
                'has_og_tags': bool,
                'has_twitter_card': bool,
                'has_canonical': bool,
                'has_robots_txt': bool,
                'has_sitemap': bool,
                'heading_structure': dict,
                'seo_score': int (0-100),
                'issues': list,
                'details': list
            }
        """
        logger.info(f"Checking SEO for: {url}")
        
        result = {
            'has_title': False,
            'title_length': 0,
            'has_description': False,
            'description_length': 0,
            'has_keywords': False,
            'has_og_tags': False,
            'has_twitter_card': False,
            'has_canonical': False,
            'has_robots_txt': False,
            'has_sitemap': False,
            'heading_structure': {},
            'seo_score': 0,
            'issues': [],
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
                
                # Check title
                title = soup.find('title')
                if title and title.string:
                    result['has_title'] = True
                    result['title_length'] = len(title.string.strip())
                    if result['title_length'] < 30 or result['title_length'] > 60:
                        result['issues'].append(f"Title length ({result['title_length']}) not optimal (30-60 chars)")
                else:
                    result['issues'].append("Missing title tag")
                
                # Check meta description
                description = soup.find('meta', attrs={'name': 'description'})
                if description and description.get('content'):
                    result['has_description'] = True
                    result['description_length'] = len(description['content'])
                    if result['description_length'] < 120 or result['description_length'] > 160:
                        result['issues'].append(f"Description length ({result['description_length']}) not optimal (120-160 chars)")
                else:
                    result['issues'].append("Missing meta description")
                
                # Check meta keywords (less important now)
                keywords = soup.find('meta', attrs={'name': 'keywords'})
                result['has_keywords'] = bool(keywords and keywords.get('content'))
                
                # Check Open Graph tags
                og_tags = soup.find_all('meta', property=lambda x: x and x.startswith('og:'))
                result['has_og_tags'] = len(og_tags) > 0
                if not result['has_og_tags']:
                    result['issues'].append("Missing Open Graph tags")
                
                # Check Twitter Card
                twitter_tags = soup.find_all('meta', attrs={'name': lambda x: x and x.startswith('twitter:')})
                result['has_twitter_card'] = len(twitter_tags) > 0
                
                # Check canonical URL
                canonical = soup.find('link', attrs={'rel': 'canonical'})
                result['has_canonical'] = bool(canonical and canonical.get('href'))
                
                # Check heading structure
                result['heading_structure'] = self._analyze_headings(soup)
                if result['heading_structure'].get('h1', 0) == 0:
                    result['issues'].append("Missing H1 tag")
                elif result['heading_structure'].get('h1', 0) > 1:
                    result['issues'].append(f"Multiple H1 tags ({result['heading_structure']['h1']})")
                
                # Check robots.txt
                from urllib.parse import urljoin
                robots_url = urljoin(url, '/robots.txt')
                try:
                    robots_response = await client.get(robots_url, timeout=5)
                    result['has_robots_txt'] = robots_response.status_code == 200
                except Exception:
                    pass
                
                # Check sitemap
                sitemap_url = urljoin(url, '/sitemap.xml')
                try:
                    sitemap_response = await client.get(sitemap_url, timeout=5)
                    result['has_sitemap'] = sitemap_response.status_code == 200
                except Exception:
                    pass
                
                # Calculate SEO score
                result['seo_score'] = self._calculate_seo_score(result)
                
                # Add details
                if result['has_title']:
                    result['details'].append(f"Title: {result['title_length']} chars")
                if result['has_description']:
                    result['details'].append(f"Description: {result['description_length']} chars")
                if result['has_og_tags']:
                    result['details'].append("Open Graph: ✅")
                if result['has_canonical']:
                    result['details'].append("Canonical URL: ✅")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking SEO for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _analyze_headings(self, soup: BeautifulSoup) -> Dict[str, int]:
        """Analyze heading structure"""
        return {
            'h1': len(soup.find_all('h1')),
            'h2': len(soup.find_all('h2')),
            'h3': len(soup.find_all('h3')),
            'h4': len(soup.find_all('h4')),
        }
    
    def _calculate_seo_score(self, result: Dict[str, Any]) -> int:
        """Calculate overall SEO score"""
        score = 0
        
        # Title (20 points)
        if result['has_title']:
            score += 10
            if 30 <= result['title_length'] <= 60:
                score += 10
        
        # Description (20 points)
        if result['has_description']:
            score += 10
            if 120 <= result['description_length'] <= 160:
                score += 10
        
        # Open Graph (15 points)
        if result['has_og_tags']:
            score += 15
        
        # Canonical (10 points)
        if result['has_canonical']:
            score += 10
        
        # Headings (15 points)
        h1_count = result['heading_structure'].get('h1', 0)
        if h1_count == 1:
            score += 15
        elif h1_count > 0:
            score += 5
        
        # Robots.txt (10 points)
        if result['has_robots_txt']:
            score += 10
        
        # Sitemap (10 points)
        if result['has_sitemap']:
            score += 10
        
        # Twitter Card (10 points)
        if result['has_twitter_card']:
            score += 10
        
        return min(score, 100)
