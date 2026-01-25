"""MCP (Model Context Protocol) detection module"""
from typing import Any, Dict, List

import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class MCPChecker:
    """Check if resource provides MCP (Model Context Protocol) support"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Common MCP endpoint paths
        self.mcp_paths = [
            '/.well-known/mcp',
            '/.well-known/ai-plugin.json',
            '/mcp',
            '/mcp/v1',
            '/mcp.json',
            '/.mcp',
            '/api/mcp',
            '/.well-known/model-context-protocol',
        ]
        
        # MCP-related keywords
        self.mcp_keywords = [
            'model context protocol',
            'mcp server',
            'mcp endpoint',
            'mcp://=',
            'anthropic mcp',
            'claude mcp',
            'mcp tools',
            'mcp resources',
            'mcp prompts',
        ]
        
        # Related AI/LLM protocol indicators
        self.ai_protocol_keywords = [
            'openai plugin',
            'chatgpt plugin',
            'ai plugin',
            'llm plugin',
            'function calling',
            'tool use',
        ]
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Check if resource provides MCP support
        
        Returns:
            dict: {
                'has_mcp': bool,
                'mcp_version': str,
                'mcp_endpoint': str,
                'capabilities': list (tools/resources/prompts),
                'transport': str (stdio/http/sse),
                'confidence': str,
                'details': list
            }
        """
        logger.info(f"Checking MCP for: {url}")
        
        result = {
            'has_mcp': False,
            'mcp_version': None,
            'mcp_endpoint': None,
            'capabilities': [],
            'transport': None,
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
                
                # Check 1: Test common MCP endpoints
                mcp_endpoint_result = await self._check_mcp_endpoints(client, url)
                if mcp_endpoint_result:
                    result.update(mcp_endpoint_result)
                    result['has_mcp'] = True
                    result['confidence'] = 'high'
                    return result
                
                # Check 2: Scan main page for MCP references
                try:
                    response = await client.get(url)
                    
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.text, 'html.parser')
                        
                        # Check for MCP keywords
                        page_text = response.text.lower()
                        mcp_keywords_found = [kw for kw in self.mcp_keywords if kw in page_text]
                        
                        if mcp_keywords_found:
                            result['has_mcp'] = True
                            result['confidence'] = 'medium'
                            result['details'].append(f"MCP keywords found: {', '.join(mcp_keywords_found[:3])}")
                        
                        # Check for MCP-related links
                        mcp_links = self._find_mcp_links(soup)
                        if mcp_links:
                            result['has_mcp'] = True
                            result['details'].append(f"MCP links found: {len(mcp_links)}")
                            if mcp_links[0]:
                                result['mcp_endpoint'] = mcp_links[0]
                        
                        # Check for AI plugin indicators
                        ai_plugin_result = await self._check_ai_plugin(client, url)
                        if ai_plugin_result:
                            result['details'].append('AI plugin manifest detected')
                            if not result['has_mcp']:
                                result['confidence'] = 'low'
                                result['details'].append('May support AI protocols (not MCP)')
                        
                        # Check meta tags
                        meta_result = self._check_meta_tags(soup)
                        if meta_result:
                            result['details'].extend(meta_result)
                
                except Exception as e:
                    logger.warning(f"Error checking main page: {e}")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking MCP for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    async def _check_mcp_endpoints(self, client: httpx.AsyncClient, base_url: str) -> Dict[str, Any]:
        """Check common MCP endpoint paths"""
        from urllib.parse import urljoin
        
        for path in self.mcp_paths:
            try:
                test_url = urljoin(base_url, path)
                response = await client.get(test_url, timeout=5)
                
                if response.status_code == 200:
                    content_type = response.headers.get('content-type', '').lower()
                    
                    # Check if it's JSON
                    if 'json' in content_type:
                        try:
                            data = response.json()
                            
                            # Check for MCP-specific fields
                            if self._is_mcp_manifest(data):
                                return {
                                    'has_mcp': True,
                                    'mcp_endpoint': test_url,
                                    'mcp_version': data.get('version', 'unknown'),
                                    'capabilities': self._extract_capabilities(data),
                                    'transport': data.get('transport', 'http'),
                                    'confidence': 'high',
                                    'details': [f"MCP manifest found at: {path}"]
                                }
                        except Exception:
                            pass
            except Exception:
                continue
        
        return None
    
    def _is_mcp_manifest(self, data: dict) -> bool:
        """Check if JSON data is an MCP manifest"""
        # MCP manifest typically has these fields
        mcp_fields = [
            'name',
            'version',
            'capabilities',
            'tools',
            'resources',
            'prompts',
        ]
        
        # Check if it has MCP-related fields
        if isinstance(data, dict):
            # Check for explicit MCP indicators
            if 'protocol' in data and 'mcp' in str(data.get('protocol', '')).lower():
                return True
            
            # Check for MCP capability structure
            if 'capabilities' in data:
                caps = data['capabilities']
                if isinstance(caps, dict) and any(k in caps for k in ['tools', 'resources', 'prompts']):
                    return True
            
            # Check if multiple MCP fields present
            matching_fields = sum(1 for field in mcp_fields if field in data)
            if matching_fields >= 2:
                return True
        
        return False
    
    def _extract_capabilities(self, data: dict) -> List[str]:
        """Extract MCP capabilities from manifest"""
        capabilities = []
        
        if 'capabilities' in data:
            caps = data['capabilities']
            if isinstance(caps, dict):
                if caps.get('tools'):
                    capabilities.append('tools')
                if caps.get('resources'):
                    capabilities.append('resources')
                if caps.get('prompts'):
                    capabilities.append('prompts')
        
        # Also check top-level
        if 'tools' in data:
            capabilities.append('tools')
        if 'resources' in data:
            capabilities.append('resources')
        if 'prompts' in data:
            capabilities.append('prompts')
        
        return list(set(capabilities))
    
    def _find_mcp_links(self, soup: BeautifulSoup) -> List[str]:
        """Find MCP-related links in page"""
        mcp_links = []
        
        for link in soup.find_all('a', href=True):
            href = link['href'].lower()
            text = link.get_text().lower()
            
            if any(keyword in href or keyword in text for keyword in ['mcp', 'model-context', 'model context']):
                mcp_links.append(link['href'])
        
        return mcp_links
    
    async def _check_ai_plugin(self, client: httpx.AsyncClient, base_url: str) -> bool:
        """Check for AI plugin manifest (OpenAI/ChatGPT style)"""
        from urllib.parse import urljoin
        
        plugin_paths = [
            '/.well-known/ai-plugin.json',
            '/ai-plugin.json',
            '/.well-known/openai-plugin.json',
        ]
        
        for path in plugin_paths:
            try:
                test_url = urljoin(base_url, path)
                response = await client.get(test_url, timeout=5)
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if 'schema_version' in data or 'api' in data:
                            return True
                    except Exception:
                        pass
            except Exception:
                continue
        
        return False
    
    def _check_meta_tags(self, soup: BeautifulSoup) -> List[str]:
        """Check meta tags for MCP indicators"""
        details = []
        
        for meta in soup.find_all('meta'):
            name = meta.get('name', '').lower()
            content = meta.get('content', '').lower()
            
            if 'mcp' in name or 'mcp' in content:
                details.append(f"Meta tag: {name}")
            elif 'model-context' in name or 'model-context' in content:
                details.append(f"Meta tag: {name}")
        
        return details
