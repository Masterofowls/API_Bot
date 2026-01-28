"""Geolocation & Network Detection - IP, Location, ASN, MAC info"""
import httpx
from loguru import logger
import socket
import re


class GeolocationChecker:
    """Advanced geolocation and network detection"""
    
    async def check(self, url: str) -> dict:
        """Check geolocation and network info"""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            hostname = parsed.netloc or parsed.path
            
            # Remove port if present
            hostname = hostname.split(':')[0]
            
            # Get IP addresses
            ip_info = await self._get_ip_addresses(hostname)
            
            # Get geolocation for each IP
            geolocations = []
            ipv4_list = ip_info.get('ipv4', [])
            for ip in ipv4_list[:2]:  # Limit to 2 IPs
                if ip:  # Only process valid IPs
                    geo = await self._get_geolocation(ip)
                    if geo:
                        geolocations.append(geo)
            
            # Get ASN info (safe access to first IP)
            first_ip = ipv4_list[0] if ipv4_list else None
            asn_info = await self._get_asn_info(first_ip) if first_ip else {}
            
            # Safe access to geolocation data
            hosting_country = 'Unknown'
            if geolocations and len(geolocations) > 0:
                hosting_country = geolocations[0].get('country', 'Unknown')
            
            return {
                'ip_addresses': ip_info,
                'geolocation': geolocations,
                'asn': asn_info,
                'hostname': hostname,
                'reverse_dns': ip_info.get('reverse_dns'),
                'network_type': self._detect_network_type(ip_info, asn_info),
                'hosting_country': hosting_country,
                'is_cdn': self._is_cdn(hostname, asn_info),
                'is_cloud': self._is_cloud(asn_info)
            }
            
        except Exception as e:
            logger.error(f"Geolocation checker error: {e}")
            return {'error': str(e)}
    
    async def _get_ip_addresses(self, hostname: str) -> dict:
        """Get IP addresses for hostname"""
        try:
            # IPv4
            ipv4_addresses = []
            try:
                ipv4_list = socket.getaddrinfo(hostname, None, socket.AF_INET)
                ipv4_addresses = list(set([addr[4][0] for addr in ipv4_list]))
            except:
                pass
            
            # IPv6
            ipv6_addresses = []
            try:
                ipv6_list = socket.getaddrinfo(hostname, None, socket.AF_INET6)
                ipv6_addresses = list(set([addr[4][0] for addr in ipv6_list]))
            except:
                pass
            
            # Reverse DNS
            reverse_dns = None
            if ipv4_addresses:
                try:
                    reverse_dns = socket.gethostbyaddr(ipv4_addresses[0])[0]
                except:
                    pass
            
            return {
                'ipv4': ipv4_addresses,
                'ipv6': ipv6_addresses,
                'reverse_dns': reverse_dns
            }
            
        except Exception as e:
            logger.error(f"Error getting IP addresses: {e}")
            return {'ipv4': [], 'ipv6': []}
    
    async def _get_geolocation(self, ip: str) -> dict:
        """Get geolocation for IP using free API"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Using ip-api.com (free, no key required)
                response = await client.get(f'http://ip-api.com/json/{ip}')
                
                if response.status_code == 200:
                    data = response.json()
                    
                    if data.get('status') == 'success':
                        return {
                            'ip': ip,
                            'country': data.get('country'),
                            'country_code': data.get('countryCode'),
                            'region': data.get('regionName'),
                            'city': data.get('city'),
                            'zip': data.get('zip'),
                            'lat': data.get('lat'),
                            'lon': data.get('lon'),
                            'timezone': data.get('timezone'),
                            'isp': data.get('isp'),
                            'org': data.get('org'),
                            'as': data.get('as')
                        }
            
            return None
            
        except Exception as e:
            logger.warning(f"Geolocation lookup failed for {ip}: {e}")
            return None
    
    async def _get_asn_info(self, ip: str) -> dict:
        """Get ASN information"""
        if not ip:
            return {}
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Using ip-api.com for ASN info
                response = await client.get(f'http://ip-api.com/json/{ip}?fields=as,asname,isp,org')
                
                if response.status_code == 200:
                    data = response.json()
                    
                    asn_match = re.match(r'AS(\d+)', data.get('as', ''))
                    asn_number = asn_match.group(1) if asn_match else None
                    
                    return {
                        'asn': asn_number,
                        'asn_name': data.get('asname'),
                        'isp': data.get('isp'),
                        'organization': data.get('org')
                    }
            
            return {}
            
        except Exception as e:
            logger.warning(f"ASN lookup failed: {e}")
            return {}
    
    def _detect_network_type(self, ip_info: dict, asn_info: dict) -> str:
        """Detect network type"""
        org = (asn_info.get('organization', '') or '').lower()
        isp = (asn_info.get('isp', '') or '').lower()
        
        cloud_keywords = ['amazon', 'aws', 'google', 'microsoft', 'azure', 'digitalocean', 
                         'cloudflare', 'linode', 'vultr', 'ovh']
        
        for keyword in cloud_keywords:
            if keyword in org or keyword in isp:
                return 'cloud'
        
        cdn_keywords = ['cloudflare', 'akamai', 'fastly', 'cloudfront', 'cdn']
        for keyword in cdn_keywords:
            if keyword in org or keyword in isp:
                return 'cdn'
        
        if 'hosting' in org or 'hosting' in isp:
            return 'hosting'
        
        return 'standard'
    
    def _is_cdn(self, hostname: str, asn_info: dict) -> bool:
        """Check if using CDN"""
        cdn_indicators = ['cloudflare', 'akamai', 'fastly', 'cloudfront', 'cdn']
        
        hostname_lower = hostname.lower()
        org = (asn_info.get('organization', '') or '').lower()
        
        for indicator in cdn_indicators:
            if indicator in hostname_lower or indicator in org:
                return True
        
        return False
    
    def _is_cloud(self, asn_info: dict) -> bool:
        """Check if using cloud provider"""
        cloud_providers = ['amazon', 'google', 'microsoft', 'azure', 'digitalocean', 'linode']
        
        org = (asn_info.get('organization', '') or '').lower()
        
        for provider in cloud_providers:
            if provider in org:
                return True
        
        return False
