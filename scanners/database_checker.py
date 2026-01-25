"""Database detection module"""
from typing import Any, Dict

import httpx
from loguru import logger

import config


class DatabaseChecker:
    """Detect database technology indicators"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Database signatures (from errors, headers, etc.)
        self.database_signatures = {
            'MySQL': ['mysql', 'mysqli', 'mariadb'],
            'PostgreSQL': ['postgresql', 'postgres', 'psql'],
            'MongoDB': ['mongodb', 'mongo'],
            'Redis': ['redis'],
            'SQLite': ['sqlite'],
            'Microsoft SQL Server': ['mssql', 'sql server'],
            'Oracle': ['oracle', 'oci8'],
            'Cassandra': ['cassandra'],
            'Elasticsearch': ['elasticsearch', 'elastic'],
        }
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect database indicators
        
        Returns:
            dict: {
                'database_detected': bool,
                'databases': list,
                'confidence': str,
                'details': list
            }
        """
        logger.info(f"Checking database for: {url}")
        
        result = {
            'database_detected': False,
            'databases': [],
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
                
                # Check headers
                for header_name, header_value in response.headers.items():
                    header_lower = f"{header_name} {header_value}".lower()
                    for db, signatures in self.database_signatures.items():
                        if any(sig in header_lower for sig in signatures):
                            if db not in result['databases']:
                                result['databases'].append(db)
                                result['database_detected'] = True
                                result['confidence'] = 'medium'
                
                # Check HTML content (be careful - usually not exposed)
                html_lower = response.text.lower()
                
                # Look for database references (usually in errors or debug info)
                for db, signatures in self.database_signatures.items():
                    for signature in signatures:
                        if signature in html_lower:
                            # Check if it's in an error context (more reliable)
                            if any(err in html_lower for err in ['error', 'exception', 'warning', 'debug']):
                                if db not in result['databases']:
                                    result['databases'].append(db)
                                    result['database_detected'] = True
                                    result['confidence'] = 'high'
                                    result['details'].append(f"{db} detected in error output")
                
                # Note: Most sites won't expose database info
                if not result['database_detected']:
                    result['details'].append("No database information exposed (good security practice)")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking database for {url}: {e}")
            result['error'] = str(e)
        
        return result
