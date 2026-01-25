"""Availability checker module - tests if resource is accessible"""
from typing import Any, Dict

import httpx
from loguru import logger

import config


class AvailabilityChecker:
    """Check resource availability and response times"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        self.max_retries = config.MAX_RETRIES
        
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check if resource is available
        
        Returns:
            dict: {
                'status': str,
                'status_code': int,
                'response_time': float,
                'accessible': bool,
                'message': str,
                'redirects': int,
                'final_url': str
            }
        """
        logger.info(f"Checking availability for: {url}")
        
        result = {
            'status': 'UNKNOWN',
            'status_code': None,
            'response_time': None,
            'accessible': False,
            'message': '',
            'redirects': 0,
            'final_url': url
        }
        
        try:
            # Ensure URL has scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            async with httpx.AsyncClient(
                follow_redirects=True,
                timeout=self.timeout,
                verify=False  # For testing purposes
            ) as client:
                # Try HEAD request first (faster)
                try:
                    response = await client.head(
                        url,
                        headers={'User-Agent': config.USER_AGENT}
                    )
                except (httpx.HTTPError, Exception):
                    # Fallback to GET if HEAD fails
                    response = await client.get(
                        url,
                        headers={'User-Agent': config.USER_AGENT}
                    )
                
                result['status_code'] = response.status_code
                result['response_time'] = response.elapsed.total_seconds()
                result['redirects'] = len(response.history)
                result['final_url'] = str(response.url)
                
                # Determine status
                if response.status_code == 200:
                    result['status'] = 'AVAILABLE'
                    result['accessible'] = True
                    result['message'] = 'Resource is accessible'
                    
                elif response.status_code == 401:
                    result['status'] = 'AUTH_REQUIRED'
                    result['message'] = 'Authentication required'
                    
                elif response.status_code == 403:
                    result['status'] = 'IP_BLOCKED'
                    result['message'] = 'Access forbidden - possibly IP blocked'
                    
                elif response.status_code == 451:
                    result['status'] = 'REGION_BLOCKED'
                    result['message'] = 'Region blocked or unavailable for legal reasons'
                    
                elif 500 <= response.status_code < 600:
                    result['status'] = 'UNAVAILABLE'
                    result['message'] = f'Server error ({response.status_code})'
                    
                else:
                    result['status'] = 'UNAVAILABLE'
                    result['message'] = f'HTTP {response.status_code}'
                
        except httpx.TimeoutException:
            result['status'] = 'TIMEOUT'
            result['message'] = 'Request timed out'
            logger.warning(f"Timeout checking {url}")
            
        except httpx.ConnectError:
            result['status'] = 'UNAVAILABLE'
            result['message'] = 'Connection failed - resource might be offline'
            logger.warning(f"Connection error for {url}")
            
        except httpx.HTTPError as e:
            result['status'] = 'ERROR'
            result['message'] = f'HTTP error: {str(e)}'
            logger.error(f"HTTP error checking {url}: {e}")
            
        except Exception as e:
            result['status'] = 'ERROR'
            result['message'] = f'Unexpected error: {str(e)}'
            logger.error(f"Unexpected error checking {url}: {e}")
        
        return result
    
    async def check_multiple_methods(self, url: str) -> Dict[str, Any]:
        """Try multiple HTTP methods to determine accessibility"""
        methods_results = {}
        
        async with httpx.AsyncClient(timeout=self.timeout, verify=False) as client:
            for method in ['HEAD', 'GET', 'OPTIONS']:
                try:
                    response = await client.request(
                        method,
                        url,
                        headers={'User-Agent': config.USER_AGENT}
                    )
                    methods_results[method] = {
                        'status_code': response.status_code,
                        'success': 200 <= response.status_code < 400
                    }
                except Exception as e:
                    methods_results[method] = {
                        'status_code': None,
                        'success': False,
                        'error': str(e)
                    }
        
        return methods_results
