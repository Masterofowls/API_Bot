"""Performance checker module - measures page performance metrics"""
import time
from typing import Any, Dict

import httpx
from loguru import logger

import config


class PerformanceChecker:
    """Check page performance metrics"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check page performance
        
        Returns:
            dict: {
                'load_time': float,
                'ttfb': float (Time to First Byte),
                'response_size': int,
                'status_code': int,
                'num_redirects': int,
                'performance_score': str (excellent/good/fair/poor),
                'details': list
            }
        """
        logger.info(f"Checking performance for: {url}")
        
        result = {
            'load_time': None,
            'ttfb': None,
            'response_size': None,
            'status_code': None,
            'num_redirects': 0,
            'performance_score': 'unknown',
            'details': []
        }
        
        try:
            # Ensure URL has scheme
            if not url.startswith(('http://', 'https://')):
                url = 'https://' + url
            
            start_time = time.time()
            
            async with httpx.AsyncClient(
                timeout=self.timeout,
                follow_redirects=True,
                headers={'User-Agent': config.USER_AGENT}
            ) as client:
                # Measure TTFB and total load time
                response = await client.get(url)
                
                end_time = time.time()
                total_load_time = end_time - start_time
                
                result['load_time'] = round(total_load_time, 3)
                result['status_code'] = response.status_code
                result['response_size'] = len(response.content)
                
                # Estimate TTFB (first response time)
                if hasattr(response, 'elapsed'):
                    result['ttfb'] = round(response.elapsed.total_seconds(), 3)
                else:
                    result['ttfb'] = round(total_load_time * 0.3, 3)  # Estimate
                
                # Count redirects
                if hasattr(response, 'history'):
                    result['num_redirects'] = len(response.history)
                
                # Calculate performance score
                result['performance_score'] = self._calculate_score(result['load_time'])
                
                # Add details
                result['details'].append(f"Page size: {self._format_bytes(result['response_size'])}")
                result['details'].append(f"Load time: {result['load_time']}s")
                result['details'].append(f"Score: {result['performance_score']}")
                
                if result['num_redirects'] > 0:
                    result['details'].append(f"Redirects: {result['num_redirects']}")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
            result['performance_score'] = 'timeout'
        except Exception as e:
            logger.error(f"Error checking performance for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _calculate_score(self, load_time: float) -> str:
        """Calculate performance score based on load time"""
        if load_time is None:
            return 'unknown'
        elif load_time < 1.0:
            return 'excellent'
        elif load_time < 2.5:
            return 'good'
        elif load_time < 4.0:
            return 'fair'
        else:
            return 'poor'
    
    def _format_bytes(self, size: int) -> str:
        """Format bytes to human readable format"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
