"""API availability detection module"""
from typing import Any, Dict
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class APIChecker:
    """Check if resource provides an API"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Common API documentation paths
        self.api_paths = [
            '/api',
            '/api/v1',
            '/api/v2',
            '/api/docs',
            '/api-docs',
            '/docs/api',
            '/documentation/api',
            '/developers',
            '/developer',
            '/docs',
            '/swagger',
            '/openapi.json',
            '/api.json',
            '/graphql',
            '/rest',
            '/restful',
        ]
        
        # API-related keywords to search for in page content
        self.api_keywords = [
            'api documentation',
            'api reference',
            'developer api',
            'rest api',
            'graphql',
            'api endpoint',
            'api key',
            'swagger',
            'openapi',
            'postman',
            'api access',
            'developer documentation',
            'api guide',
            'web service',
            'json api',
            'xml api',
        ]
        
        # Headers that suggest API availability
        self.api_headers = [
            'x-api-version',
            'x-ratelimit-limit',
            'x-ratelimit-remaining',
            'access-control-allow-origin',
        ]
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check if resource provides an API
        
        Returns:
            dict: {
                'has_api': bool,
                'api_type': str (REST/GraphQL/SOAP/Unknown),
                'api_docs_url': str,
                'api_endpoints': list,
                'confidence': str (high/medium/low),
                'details': list
            }
        """
        logger.info(f"Checking API for: {url}")
        
        result = {
            'has_api': False,
            'api_type': 'Unknown',
            'api_docs_url': None,
            'api_endpoints': [],
            'confidence': 'low',
            'details': [],
            'authentication': None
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
                
                # Check main page for API indicators
                main_page_result = await self._check_main_page(client, url)
                if main_page_result:
                    result.update(main_page_result)
                
                # Check common API paths
                api_path_result = await self._check_api_paths(client, url)
                if api_path_result:
                    if not result['has_api']:
                        result.update(api_path_result)
                    else:
                        # Merge results
                        result['api_endpoints'].extend(api_path_result.get('api_endpoints', []))
                        result['details'].extend(api_path_result.get('details', []))
                
                # Check for OpenAPI/Swagger spec
                spec_result = await self._check_api_specs(client, url)
                if spec_result:
                    result['has_api'] = True
                    result['confidence'] = 'high'
                    result.update(spec_result)
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking API for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    async def _check_main_page(self, client: httpx.AsyncClient, url: str) -> Dict[str, Any]:
        """Check main page for API documentation links"""
        try:
            response = await client.get(url)
            
            if response.status_code != 200:
                return None
            
            # Check headers for API indicators
            headers = response.headers
            api_headers_found = []
            for header in self.api_headers:
                if header in headers:
                    api_headers_found.append(header)
            
            # Parse HTML content
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Look for API-related links
            api_links = []
            for link in soup.find_all('a', href=True):
                href = link['href'].lower()
                text = link.get_text().lower()
                
                # Check if link or text contains API keywords
                if any(keyword in href or keyword in text for keyword in ['api', 'developer', 'docs', 'swagger', 'openapi']):
                    full_url = urljoin(url, link['href'])
                    api_links.append({
                        'text': link.get_text().strip(),
                        'url': full_url
                    })
            
            # Search page content for API keywords
            page_text = soup.get_text().lower()
            keywords_found = [kw for kw in self.api_keywords if kw in page_text]
            
            if api_headers_found or api_links or keywords_found:
                result = {
                    'has_api': True,
                    'confidence': 'medium',
                    'details': []
                }
                
                if api_headers_found:
                    result['details'].append(f"API headers found: {', '.join(api_headers_found)}")
                    result['confidence'] = 'high'
                
                if api_links:
                    result['details'].append(f"Found {len(api_links)} API-related links")
                    # Get first API documentation link
                    for link in api_links:
                        if 'doc' in link['text'].lower() or 'api' in link['text'].lower():
                            result['api_docs_url'] = link['url']
                            result['details'].append(f"API docs: {link['url']}")
                            break
                
                if keywords_found:
                    result['details'].append(f"API keywords: {', '.join(keywords_found[:3])}")
                
                # Try to determine API type from content
                if 'graphql' in page_text:
                    result['api_type'] = 'GraphQL'
                elif 'rest' in page_text or 'restful' in page_text:
                    result['api_type'] = 'REST'
                elif 'soap' in page_text:
                    result['api_type'] = 'SOAP'
                
                return result
            
        except Exception as e:
            logger.warning(f"Error checking main page: {e}")
        
        return None
    
    async def _check_api_paths(self, client: httpx.AsyncClient, base_url: str) -> Dict[str, Any]:
        """Check common API endpoint paths"""
        found_endpoints = []
        
        for path in self.api_paths:
            try:
                test_url = urljoin(base_url, path)
                response = await client.get(test_url, timeout=5)
                
                # Check if endpoint exists and returns JSON or XML
                content_type = response.headers.get('content-type', '').lower()
                
                if response.status_code in [200, 401, 403]:
                    # 401/403 means endpoint exists but requires auth
                    endpoint_info = {
                        'path': path,
                        'url': test_url,
                        'status': response.status_code
                    }
                    
                    if 'json' in content_type:
                        endpoint_info['type'] = 'JSON/REST'
                        try:
                            data = response.json()
                            if isinstance(data, dict) and any(k in data for k in ['version', 'api', 'endpoints']):
                                endpoint_info['details'] = 'API metadata found'
                        except Exception:
                            pass
                    elif 'xml' in content_type:
                        endpoint_info['type'] = 'XML/SOAP'
                    
                    found_endpoints.append(endpoint_info)
                    
            except httpx.HTTPStatusError:
                continue
            except Exception:
                continue
        
        if found_endpoints:
            return {
                'has_api': True,
                'api_endpoints': found_endpoints,
                'confidence': 'high',
                'details': [f"Found {len(found_endpoints)} API endpoint(s)"],
                'api_type': found_endpoints[0].get('type', 'REST')
            }
        
        return None
    
    async def _check_api_specs(self, client: httpx.AsyncClient, base_url: str) -> Dict[str, Any]:
        """Check for OpenAPI/Swagger specifications"""
        spec_paths = [
            '/swagger.json',
            '/openapi.json',
            '/api-docs',
            '/v1/swagger.json',
            '/v2/swagger.json',
            '/swagger/v1/swagger.json',
        ]
        
        for path in spec_paths:
            try:
                test_url = urljoin(base_url, path)
                response = await client.get(test_url, timeout=5)
                
                if response.status_code == 200:
                    content_type = response.headers.get('content-type', '').lower()
                    if 'json' in content_type:
                        try:
                            spec = response.json()
                            if 'swagger' in spec or 'openapi' in spec:
                                return {
                                    'api_type': 'REST (OpenAPI/Swagger)',
                                    'api_docs_url': test_url,
                                    'details': [f"OpenAPI spec found: {path}"],
                                    'has_api': True,
                                    'confidence': 'high'
                                }
                        except Exception:
                            pass
            except Exception:
                continue
        
        return None
