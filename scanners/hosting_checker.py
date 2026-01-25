"""Hosting provider detection module"""
import socket
from typing import Any, Dict

import httpx
from loguru import logger

import config


class HostingChecker:
    """Detect hosting provider and infrastructure details"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Known hosting provider signatures
        self.provider_signatures = {
            # Cloud Providers
            'amazonaws.com': 'Amazon Web Services (AWS)',
            'cloudfront.net': 'Amazon CloudFront',
            'ec2': 'Amazon EC2',
            's3': 'Amazon S3',
            'elasticbeanstalk': 'AWS Elastic Beanstalk',
            
            'googleusercontent.com': 'Google Cloud',
            'googleapis.com': 'Google Cloud',
            'appspot.com': 'Google App Engine',
            'cloud.google.com': 'Google Cloud Platform',
            
            'azurewebsites.net': 'Microsoft Azure',
            'azure.com': 'Microsoft Azure',
            'azureedge.net': 'Azure CDN',
            
            'digitalocean.com': 'DigitalOcean',
            'digitaloceanspaces.com': 'DigitalOcean Spaces',
            
            'heroku.com': 'Heroku',
            'herokuapp.com': 'Heroku',
            
            'netlify.app': 'Netlify',
            'netlify.com': 'Netlify',
            
            'vercel.app': 'Vercel',
            'vercel.com': 'Vercel',
            
            'cloudflare': 'Cloudflare',
            'cf-ipfs.com': 'Cloudflare IPFS',
            
            'github.io': 'GitHub Pages',
            'githubusercontent.com': 'GitHub',
            
            'gitlab.io': 'GitLab Pages',
            
            'linode.com': 'Linode',
            
            'ovh.net': 'OVH',
            'ovhcloud.com': 'OVH Cloud',
            
            'rackspace': 'Rackspace',
            
            'akamai': 'Akamai',
            'akamaitechnologies': 'Akamai',
            
            'fastly': 'Fastly CDN',
            
            'wordpress.com': 'WordPress.com',
            'wp.com': 'WordPress.com',
            
            'wix.com': 'Wix',
            'wixsite.com': 'Wix',
            
            'squarespace.com': 'Squarespace',
            
            'godaddy': 'GoDaddy',
            
            'bluehost': 'Bluehost',
            
            'hostgator': 'HostGator',
            
            'dreamhost': 'DreamHost',
            
            'namecheap': 'Namecheap',
        }
        
        # Header-based detection
        self.header_signatures = {
            'x-amz-': 'Amazon Web Services',
            'x-azure-': 'Microsoft Azure',
            'x-goog-': 'Google Cloud',
            'server': {
                'cloudflare': 'Cloudflare',
                'nginx': 'Nginx',
                'apache': 'Apache',
                'microsoft-iis': 'Microsoft IIS',
                'litespeed': 'LiteSpeed',
                'vercel': 'Vercel',
                'netlify': 'Netlify',
            }
        }
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect hosting provider
        
        Returns:
            dict: {
                'provider': str,
                'server': str,
                'cdn': str,
                'ip_address': str,
                'location_hint': str,
                'confidence': str (high/medium/low)
            }
        """
        logger.info(f"Checking hosting for: {url}")
        
        result = {
            'provider': 'Unknown',
            'server': 'Unknown',
            'cdn': None,
            'ip_address': None,
            'location_hint': None,
            'confidence': 'low',
            'details': []
        }
        
        try:
            # Ensure URL has scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            # Extract domain
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc
            
            # Get IP address
            try:
                ip_address = socket.gethostbyname(domain)
                result['ip_address'] = ip_address
            except Exception as e:
                logger.warning(f"Could not resolve IP for {domain}: {e}")
            
            # Make HTTP request to check headers
            async with httpx.AsyncClient(timeout=self.timeout, follow_redirects=True) as client:
                response = await client.get(url, headers={'User-Agent': config.USER_AGENT})
                
                # Check headers for hosting clues
                headers = response.headers
                
                # Check Server header
                if 'server' in headers:
                    server = headers['server'].lower()
                    result['server'] = headers['server']
                    
                    for sig, provider in self.header_signatures['server'].items():
                        if sig in server:
                            result['details'].append(f"Server: {headers['server']}")
                            if result['provider'] == 'Unknown':
                                result['provider'] = provider
                                result['confidence'] = 'medium'
                
                # Check for cloud provider headers
                for header_key, header_value in headers.items():
                    header_key_lower = header_key.lower()
                    
                    # Check for AWS
                    if header_key_lower.startswith('x-amz-'):
                        result['provider'] = 'Amazon Web Services (AWS)'
                        result['confidence'] = 'high'
                        result['details'].append(f"AWS Header: {header_key}")
                    
                    # Check for Azure
                    elif header_key_lower.startswith('x-azure-'):
                        result['provider'] = 'Microsoft Azure'
                        result['confidence'] = 'high'
                        result['details'].append(f"Azure Header: {header_key}")
                    
                    # Check for Google Cloud
                    elif header_key_lower.startswith('x-goog-'):
                        result['provider'] = 'Google Cloud Platform'
                        result['confidence'] = 'high'
                        result['details'].append(f"GCP Header: {header_key}")
                    
                    # Check for Cloudflare
                    elif header_key_lower.startswith('cf-'):
                        result['cdn'] = 'Cloudflare'
                        result['details'].append('CDN: Cloudflare')
                    
                    # Check for Netlify
                    elif header_key_lower == 'x-nf-request-id':
                        result['provider'] = 'Netlify'
                        result['confidence'] = 'high'
                        result['details'].append('Netlify detected')
                    
                    # Check for Vercel
                    elif header_key_lower == 'x-vercel-id':
                        result['provider'] = 'Vercel'
                        result['confidence'] = 'high'
                        result['details'].append('Vercel detected')
                
                # Check final URL for hosting patterns
                final_url = str(response.url)
                for signature, provider in self.provider_signatures.items():
                    if signature in final_url.lower():
                        if result['provider'] == 'Unknown':
                            result['provider'] = provider
                            result['confidence'] = 'high'
                        result['details'].append(f"URL contains: {signature}")
                
                # Check original domain for hosting patterns
                for signature, provider in self.provider_signatures.items():
                    if signature in domain.lower():
                        result['provider'] = provider
                        result['confidence'] = 'high'
                        result['details'].append(f"Domain indicates: {provider}")
                        break
            
            # Add IP-based location hint
            if result['ip_address']:
                result['location_hint'] = self._get_ip_location_hint(result['ip_address'])
            
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking hosting for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _get_ip_location_hint(self, ip: str) -> str:
        """Get a basic location hint from IP address range"""
        # This is a very basic implementation
        # In production, you'd use a GeoIP database
        octets = ip.split('.')
        if not octets:
            return None
        
        first_octet = int(octets[0])
        
        # Basic regional hints based on IP ranges (very simplified)
        if first_octet in range(1, 127):
            return "Public IPv4"
        elif first_octet in range(128, 192):
            return "Public IPv4"
        elif ip.startswith("10.") or ip.startswith("192.168.") or ip.startswith("172."):
            return "Private Network"
        else:
            return "Public IPv4"
