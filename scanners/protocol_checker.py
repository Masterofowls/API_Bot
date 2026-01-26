"""Protocol checker module - detects protocols, SSL/TLS info, headers"""
import socket
import ssl
from typing import Any, Dict
from urllib.parse import urlparse

import httpx
from loguru import logger

import config


class ProtocolChecker:
    """Check protocols, SSL/TLS, and HTTP headers"""
    
    def __init__(self):
        self.timeout = config.SSL_TIMEOUT
        
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check protocol information
        
        Returns:
            dict: {
                'protocol': str,  # http, https, ftp, etc.
                'ssl_enabled': bool,
                'ssl_version': str,
                'certificate': dict,
                'http_version': str,
                'headers': dict,
                'supports_http2': bool,
                'supports_http3': bool
            }
        """
        logger.info(f"Checking protocols for: {url}")
        
        # Supported protocols
        protocols = (
            'http://', 'https://',   # Web
            'ftp://', 'ftps://',     # File transfer
            'ws://', 'wss://',       # WebSocket
            'rtsp://', 'rtmp://',    # Streaming
            'ssh://', 'sftp://',     # Secure protocols
        )
        
        # Ensure URL has scheme
        if not any(url.startswith(proto) for proto in protocols):
            url = 'https://' + url
        
        parsed = urlparse(url)
        hostname = parsed.netloc or parsed.path.split('/')[0]
        
        # Determine default port based on protocol
        default_ports = {
            'http': 80,
            'https': 443,
            'ftp': 21,
            'ftps': 990,
            'ws': 80,
            'wss': 443,
            'rtsp': 554,
            'rtmp': 1935,
            'ssh': 22,
            'sftp': 22,
        }
        port = parsed.port or default_ports.get(parsed.scheme, 80)
        
        # Protocols that use SSL/TLS
        secure_protocols = ['https', 'wss', 'ftps', 'ssh', 'sftp']
        
        result = {
            'protocol': parsed.scheme,
            'protocol_type': self._classify_protocol(parsed.scheme),
            'ssl_enabled': parsed.scheme in secure_protocols,
            'ssl_version': None,
            'certificate': {},
            'http_version': None,
            'headers': {},
            'supports_http2': False,
            'supports_http3': False,
            'cipher_suite': None,
            'status': 'OK',
            'port': port,
            'hostname': hostname
        }
        
        # Check SSL/TLS if HTTPS
        if result['ssl_enabled']:
            ssl_info = await self._check_ssl(hostname, port)
            result.update(ssl_info)
        
        # Check HTTP headers and version
        try:
            async with httpx.AsyncClient(
                timeout=config.HTTP_TIMEOUT,
                verify=False,
                http2=True  # Enable HTTP/2
            ) as client:
                response = await client.get(
                    url,
                    headers={'User-Agent': config.USER_AGENT}
                )
                
                result['headers'] = dict(response.headers)
                result['http_version'] = str(response.http_version)
                
                # Check if HTTP/2 was used
                if 'HTTP/2' in str(response.http_version):
                    result['supports_http2'] = True
                
                # Check for HTTP/3 support (Alt-Svc header)
                if 'alt-svc' in response.headers:
                    alt_svc = response.headers['alt-svc'].lower()
                    if 'h3' in alt_svc or 'quic' in alt_svc:
                        result['supports_http3'] = True
                        
        except Exception as e:
            logger.error(f"Error checking HTTP info for {url}: {e}")
            result['status'] = 'ERROR'
        
        return result
    
    async def _check_ssl(self, hostname: str, port: int = 443) -> Dict[str, Any]:
        """Check SSL/TLS certificate information"""
        ssl_info = {
            'ssl_version': None,
            'certificate': {},
            'cipher_suite': None,
            'ssl_valid': False,
            'ssl_errors': []
        }
        
        try:
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            with socket.create_connection((hostname, port), timeout=self.timeout) as sock:
                with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                    ssl_info['ssl_version'] = ssock.version()
                    ssl_info['cipher_suite'] = ssock.cipher()[0] if ssock.cipher() else None
                    
                    # Get certificate
                    cert = ssock.getpeercert()
                    if cert:
                        ssl_info['certificate'] = {
                            'subject': dict(x[0] for x in cert.get('subject', [])),
                            'issuer': dict(x[0] for x in cert.get('issuer', [])),
                            'version': cert.get('version'),
                            'serial_number': cert.get('serialNumber'),
                            'not_before': cert.get('notBefore'),
                            'not_after': cert.get('notAfter'),
                            'san': cert.get('subjectAltName', [])
                        }
                        ssl_info['ssl_valid'] = True
                        
        except ssl.SSLError as e:
            ssl_info['ssl_errors'].append(f"SSL Error: {str(e)}")
            logger.warning(f"SSL error for {hostname}: {e}")
            
        except socket.timeout:
            ssl_info['ssl_errors'].append("SSL connection timeout")
            logger.warning(f"SSL timeout for {hostname}")
            
        except Exception as e:
            ssl_info['ssl_errors'].append(f"Error: {str(e)}")
            logger.error(f"Error checking SSL for {hostname}: {e}")
        
        return ssl_info
    
    def _classify_protocol(self, protocol: str) -> str:
        """Classify protocol type"""
        classifications = {
            'http': 'Web (Insecure)',
            'https': 'Web (Secure)',
            'ftp': 'File Transfer (Insecure)',
            'ftps': 'File Transfer (Secure)',
            'ws': 'WebSocket (Insecure)',
            'wss': 'WebSocket (Secure)',
            'rtsp': 'Streaming (Real-Time)',
            'rtmp': 'Streaming (Flash)',
            'ssh': 'Secure Shell',
            'sftp': 'Secure File Transfer',
        }
        return classifications.get(protocol.lower(), 'Unknown')
    
    async def check_security_headers(self, headers: Dict[str, str]) -> Dict[str, Any]:
        """Analyze security headers"""
        security_headers = {
            'strict-transport-security': False,
            'content-security-policy': False,
            'x-frame-options': False,
            'x-content-type-options': False,
            'x-xss-protection': False,
            'referrer-policy': False,
            'permissions-policy': False
        }
        
        headers_lower = {k.lower(): v for k, v in headers.items()}
        
        for header in security_headers.keys():
            security_headers[header] = header in headers_lower
        
        score = sum(1 for v in security_headers.values() if v)
        
        return {
            'headers': security_headers,
            'score': score,
            'total': len(security_headers),
            'grade': self._calculate_security_grade(score, len(security_headers))
        }
    
    def _calculate_security_grade(self, score: int, total: int) -> str:
        """Calculate security grade based on headers"""
        percentage = (score / total) * 100
        if percentage >= 90:
            return 'A'
        elif percentage >= 75:
            return 'B'
        elif percentage >= 50:
            return 'C'
        elif percentage >= 25:
            return 'D'
        else:
            return 'F'
