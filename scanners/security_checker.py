"""Security checker module - checks for security issues, leaks, vulnerabilities"""
from typing import Any, Dict

import httpx
from loguru import logger

import config


class SecurityChecker:
    """Check security status and potential leaks"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check security status of resource
        
        Returns:
            dict: {
                'status': str,  # SECURE, LEAKED, OUTDATED, NO_INFO
                'leaked': bool,
                'ssl_valid': bool,
                'security_headers': dict,
                'vulnerabilities': list,
                'warnings': list,
                'recommendations': list
            }
        """
        logger.info(f"Checking security for: {url}")
        
        from urllib.parse import urlparse
        parsed = urlparse(url if url.startswith('http') else f'https://{url}')
        hostname = parsed.netloc or parsed.path.split('/')[0]
        
        result = {
            'status': 'NO_INFO',
            'leaked': False,
            'ssl_valid': False,
            'security_headers': {},
            'vulnerabilities': [],
            'warnings': [],
            'recommendations': [],
            'breach_check': {},
            'overall_score': 0
        }
        
        # Check SSL validity
        ssl_check = await self._check_ssl_validity(url)
        result['ssl_valid'] = ssl_check['valid']
        if not ssl_check['valid']:
            result['vulnerabilities'].append('Invalid or expired SSL certificate')
        
        # Check security headers
        headers_check = await self._check_security_headers(url)
        result['security_headers'] = headers_check
        if headers_check.get('score', 0) < 3:
            result['warnings'].append('Missing critical security headers')
        
        # Check for common vulnerabilities
        vuln_check = await self._check_common_vulnerabilities(url)
        result['vulnerabilities'].extend(vuln_check)
        
        # Check if domain is in breach databases (simulated)
        breach_check = await self._check_breach_databases(hostname)
        result['breach_check'] = breach_check
        if breach_check.get('found', False):
            result['leaked'] = True
            result['status'] = 'LEAKED'
        
        # Calculate overall security score
        score = 0
        if result['ssl_valid']:
            score += 30
        score += headers_check.get('score', 0) * 10
        if not result['leaked']:
            score += 20
        if len(result['vulnerabilities']) == 0:
            score += 20
        
        result['overall_score'] = min(score, 100)
        
        # Determine status
        if result['leaked']:
            result['status'] = 'LEAKED'
        elif result['overall_score'] >= 80:
            result['status'] = 'SECURE'
        elif result['overall_score'] >= 50:
            result['status'] = 'OUTDATED'
        else:
            result['status'] = 'VULNERABLE'
        
        # Generate recommendations
        result['recommendations'] = self._generate_recommendations(result)
        
        return result
    
    async def _check_ssl_validity(self, url: str) -> Dict[str, Any]:
        """Check if SSL certificate is valid"""
        try:
            if not url.startswith('https://'):
                return {'valid': False, 'reason': 'Not HTTPS'}
            
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                await client.get(url, headers={'User-Agent': config.USER_AGENT})
                return {'valid': True, 'reason': 'Certificate valid'}
                
        except (httpx.ConnectError, httpx.TimeoutException) as e:
            return {'valid': False, 'reason': f'SSL Error: {str(e)}'}
        except Exception as e:
            return {'valid': False, 'reason': f'Error: {str(e)}'}
    
    async def _check_security_headers(self, url: str) -> Dict[str, Any]:
        """Check for security headers"""
        headers_to_check = {
            'strict-transport-security': 'HSTS not enabled',
            'x-frame-options': 'Clickjacking protection missing',
            'x-content-type-options': 'MIME sniffing protection missing',
            'content-security-policy': 'CSP not configured',
            'x-xss-protection': 'XSS protection not enabled',
            'referrer-policy': 'Referrer policy not set'
        }
        
        result = {
            'present': [],
            'missing': [],
            'score': 0
        }
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout, verify=False) as client:
                response = await client.get(
                    url,
                    headers={'User-Agent': config.USER_AGENT}
                )
                
                headers_lower = {k.lower(): v for k, v in response.headers.items()}
                
                for header, description in headers_to_check.items():
                    if header in headers_lower:
                        result['present'].append(header)
                        result['score'] += 1
                    else:
                        result['missing'].append({
                            'header': header,
                            'description': description
                        })
                        
        except Exception as e:
            logger.error(f"Error checking security headers: {e}")
        
        return result
    
    async def _check_common_vulnerabilities(self, url: str) -> list:
        """Check for common web vulnerabilities"""
        vulnerabilities = []
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout, verify=False) as client:
                # Check for directory listing
                try:
                    test_url = url.rstrip('/') + '/..'
                    response = await client.get(test_url, headers={'User-Agent': config.USER_AGENT})
                    if 'Index of' in response.text or 'Directory listing' in response.text:
                        vulnerabilities.append('Directory listing enabled')
                except Exception:
                    pass
                
                # Check for server information disclosure
                response = await client.get(url, headers={'User-Agent': config.USER_AGENT})
                if 'server' in response.headers:
                    server = response.headers['server'].lower()
                    if any(version in server for version in ['1.0', '2.0', '2.2', '2.4']):
                        vulnerabilities.append('Outdated server version detected')
                
                # Check for X-Powered-By header (information disclosure)
                if 'x-powered-by' in response.headers:
                    vulnerabilities.append('Server technology disclosed in headers')
                    
        except Exception as e:
            logger.debug(f"Error checking vulnerabilities: {e}")
        
        return vulnerabilities
    
    async def _check_breach_databases(self, hostname: str) -> Dict[str, Any]:
        """
        Check if domain appears in breach databases
        Note: This is a simplified simulation. In production, integrate with
        HaveIBeenPwned API or similar services.
        """
        result = {
            'found': False,
            'databases': [],
            'last_breach': None,
            'details': 'No breaches found'
        }
        
        # Simulated check - in production, use actual APIs
        # Example: HaveIBeenPwned, LeakCheck, etc.
        
        try:
            # This is a placeholder for actual breach database checks
            # You would integrate with services like:
            # - Have I Been Pwned API
            # - LeakCheck
            # - DeHashed
            # etc.
            
            # For demonstration, we'll check against a list of known compromised domains
            known_compromised = [
                'example-leaked.com',
                'compromised-site.com'
            ]
            
            if any(domain in hostname for domain in known_compromised):
                result['found'] = True
                result['databases'].append('Sample Database')
                result['details'] = 'Domain found in breach database'
            
        except Exception as e:
            logger.debug(f"Error checking breach databases: {e}")
        
        return result
    
    def _generate_recommendations(self, security_data: Dict[str, Any]) -> list:
        """Generate security recommendations based on findings"""
        recommendations = []
        
        if not security_data['ssl_valid']:
            recommendations.append('Install a valid SSL/TLS certificate')
        
        if security_data['security_headers'].get('score', 0) < 4:
            recommendations.append('Implement missing security headers')
        
        if security_data['vulnerabilities']:
            recommendations.append('Address identified vulnerabilities immediately')
        
        if security_data['leaked']:
            recommendations.append('Review breach details and reset credentials')
        
        if security_data['overall_score'] < 70:
            recommendations.append('Conduct a comprehensive security audit')
        
        return recommendations
