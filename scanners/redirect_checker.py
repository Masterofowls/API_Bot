"""Redirect Chain Checker - Analyzes redirect paths and security"""
import httpx
from loguru import logger
from urllib.parse import urlparse


class RedirectChecker:
    """Check redirect chains and analyze patterns"""
    
    def __init__(self):
        self.max_redirects = 10
    
    async def check(self, url: str) -> dict:
        """Check redirect chain"""
        try:
            async with httpx.AsyncClient(
                follow_redirects=False,
                timeout=30.0,
                verify=False
            ) as client:
                redirects = []
                current_url = url
                redirect_count = 0
                
                while redirect_count < self.max_redirects:
                    try:
                        response = await client.get(
                            current_url,
                            headers={'User-Agent': 'Mozilla/5.0'}
                        )
                        
                        # Store redirect info
                        redirect_info = {
                            'url': current_url,
                            'status_code': response.status_code,
                            'method': 'GET',
                            'protocol_change': None
                        }
                        
                        # Check for redirect
                        if response.status_code in [301, 302, 303, 307, 308]:
                            location = response.headers.get('location', '')
                            
                            # Detect protocol changes
                            current_parsed = urlparse(current_url)
                            next_parsed = urlparse(location)
                            
                            if current_parsed.scheme != next_parsed.scheme:
                                redirect_info['protocol_change'] = f"{current_parsed.scheme} → {next_parsed.scheme}"
                            
                            redirects.append(redirect_info)
                            
                            # Handle relative URLs
                            if not location.startswith('http'):
                                from urllib.parse import urljoin
                                location = urljoin(current_url, location)
                            
                            current_url = location
                            redirect_count += 1
                        else:
                            # Final destination
                            redirects.append(redirect_info)
                            break
                            
                    except Exception as e:
                        logger.warning(f"Redirect check error at {current_url}: {e}")
                        break
                
                # Analyze redirect chain
                analysis = self._analyze_redirects(url, redirects)
                
                return {
                    'has_redirects': len(redirects) > 1,
                    'redirect_count': len(redirects) - 1,
                    'chain': redirects,
                    'final_url': redirects[-1]['url'] if redirects else url,
                    'http_to_https': analysis['http_to_https'],
                    'www_redirect': analysis['www_redirect'],
                    'suspicious': analysis['suspicious'],
                    'redirect_type': analysis['redirect_type'],
                    'open_redirect_risk': analysis['open_redirect_risk']
                }
                
        except Exception as e:
            logger.error(f"Redirect checker error: {e}")
            return {
                'has_redirects': False,
                'redirect_count': 0,
                'chain': [],
                'error': str(e)
            }
    
    def _analyze_redirects(self, original_url: str, redirects: list) -> dict:
        """Analyze redirect patterns"""
        analysis = {
            'http_to_https': False,
            'www_redirect': False,
            'suspicious': False,
            'redirect_type': 'none',
            'open_redirect_risk': False
        }
        
        if len(redirects) <= 1:
            return analysis
        
        first = urlparse(original_url)
        last = urlparse(redirects[-1]['url'])
        
        # Check HTTP to HTTPS upgrade
        if first.scheme == 'http' and last.scheme == 'https':
            analysis['http_to_https'] = True
            analysis['redirect_type'] = 'security_upgrade'
        
        # Check www redirect
        if ('www.' in first.netloc and 'www.' not in last.netloc) or \
           ('www.' not in first.netloc and 'www.' in last.netloc):
            analysis['www_redirect'] = True
            analysis['redirect_type'] = 'www_canonicalization'
        
        # Check for suspicious patterns
        if len(redirects) > 5:
            analysis['suspicious'] = True
        
        # Check for domain changes (potential open redirect)
        if first.netloc != last.netloc:
            analysis['open_redirect_risk'] = True
            analysis['suspicious'] = True
        
        # Check for multiple protocol changes
        protocol_changes = sum(1 for r in redirects if r.get('protocol_change'))
        if protocol_changes > 1:
            analysis['suspicious'] = True
        
        return analysis
