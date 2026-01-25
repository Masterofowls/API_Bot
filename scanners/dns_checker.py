"""DNS checker module - resolves DNS records and gathers DNS information"""
from typing import Any, Dict

import dns.resolver
from loguru import logger

import config


class DNSChecker:
    """Check DNS records and information"""
    
    def __init__(self):
        self.resolver = dns.resolver.Resolver()
        self.resolver.nameservers = config.DNS_SERVERS
        self.resolver.timeout = config.DNS_TIMEOUT
        self.resolver.lifetime = config.DNS_TIMEOUT
        
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check DNS records for the domain
        
        Returns:
            dict: {
                'hostname': str,
                'ipv4': list,
                'ipv6': list,
                'nameservers': list,
                'mx_records': list,
                'txt_records': list,
                'cname': str,
                'resolution_time': float,
                'status': str
            }
        """
        logger.info(f"Checking DNS for: {url}")
        
        # Extract hostname from URL
        from urllib.parse import urlparse
        parsed = urlparse(url if url.startswith('http') else f'https://{url}')
        hostname = parsed.netloc or parsed.path.split('/')[0]
        
        result = {
            'hostname': hostname,
            'ipv4': [],
            'ipv6': [],
            'nameservers': [],
            'mx_records': [],
            'txt_records': [],
            'cname': None,
            'resolution_time': None,
            'status': 'RESOLVED',
            'error': None
        }
        
        if not hostname:
            result['status'] = 'ERROR'
            result['error'] = 'Invalid hostname'
            return result
        
        try:
            import time
            start_time = time.time()
            
            # IPv4 (A records)
            try:
                answers = self.resolver.resolve(hostname, 'A')
                result['ipv4'] = [str(rdata) for rdata in answers]
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
                pass
            except Exception as e:
                logger.debug(f"IPv4 resolution error: {e}")
            
            # IPv6 (AAAA records)
            try:
                answers = self.resolver.resolve(hostname, 'AAAA')
                result['ipv6'] = [str(rdata) for rdata in answers]
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
                pass
            except Exception as e:
                logger.debug(f"IPv6 resolution error: {e}")
            
            # CNAME
            try:
                answers = self.resolver.resolve(hostname, 'CNAME')
                result['cname'] = str(answers[0].target) if answers else None
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
                pass
            except Exception as e:
                logger.debug(f"CNAME resolution error: {e}")
            
            # Nameservers (NS records)
            try:
                answers = self.resolver.resolve(hostname, 'NS')
                result['nameservers'] = [str(rdata) for rdata in answers]
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
                pass
            except Exception as e:
                logger.debug(f"NS resolution error: {e}")
            
            # MX Records
            try:
                answers = self.resolver.resolve(hostname, 'MX')
                result['mx_records'] = [
                    f"{rdata.preference} {rdata.exchange}" 
                    for rdata in answers
                ]
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
                pass
            except Exception as e:
                logger.debug(f"MX resolution error: {e}")
            
            # TXT Records
            try:
                answers = self.resolver.resolve(hostname, 'TXT')
                result['txt_records'] = [
                    str(rdata).strip('"') 
                    for rdata in answers
                ]
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN, dns.exception.Timeout):
                pass
            except Exception as e:
                logger.debug(f"TXT resolution error: {e}")
            
            result['resolution_time'] = time.time() - start_time
            
            # Check if we got any results
            if not result['ipv4'] and not result['ipv6']:
                result['status'] = 'NO_RECORDS'
                result['error'] = 'No A or AAAA records found'
                
        except dns.resolver.NXDOMAIN:
            result['status'] = 'NXDOMAIN'
            result['error'] = 'Domain does not exist'
            logger.warning(f"Domain does not exist: {hostname}")
            
        except dns.exception.Timeout:
            result['status'] = 'TIMEOUT'
            result['error'] = 'DNS query timed out'
            logger.warning(f"DNS timeout for: {hostname}")
            
        except Exception as e:
            result['status'] = 'ERROR'
            result['error'] = str(e)
            logger.error(f"DNS resolution error for {hostname}: {e}")
        
        return result
    
    async def reverse_dns_lookup(self, ip: str) -> str:
        """Perform reverse DNS lookup"""
        try:
            import socket
            hostname = socket.gethostbyaddr(ip)[0]
            return hostname
        except Exception as e:
            logger.debug(f"Reverse DNS lookup failed for {ip}: {e}")
            return None
    
    async def check_dnssec(self, hostname: str) -> Dict[str, Any]:
        """Check if DNSSEC is enabled"""
        try:
            answers = self.resolver.resolve(hostname, 'DNSKEY')
            return {
                'enabled': True,
                'keys_found': len(answers)
            }
        except Exception:
            return {
                'enabled': False,
                'keys_found': 0
            }
