"""Technology stack detection module - Enhanced with deep scanning"""
from typing import Any, Dict, List
import re
import httpx
from bs4 import BeautifulSoup
from loguru import logger

import config


class TechStackChecker:
    """Detect technology stack used by web resources with advanced detection"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Enhanced technology signatures
        self.technologies = {
            # CMS
            'WordPress': ['wp-content', 'wp-includes', '/wp-json/', 'wp-admin', 'wp-login.php'],
            'Drupal': ['/sites/default/', 'Drupal.settings', '/misc/drupal.js', '/core/misc/drupal'],
            'Joomla': ['/components/com_', '/modules/mod_', 'Joomla!', '/media/jui/'],
            'Magento': ['/skin/frontend/', 'Mage.Cookies', '/magento_version', 'Magento/'],
            'Shopify': ['cdn.shopify.com', 'shopify-analytics', 'myshopify.com'],
            'Wix': ['wix.com', 'wixstatic.com', 'wix-code-public'],
            'Squarespace': ['squarespace.com', 'squarespace-cdn', 'squarespace-config'],
            'Webflow': ['webflow.io', 'webflow.com', 'webflow-style'],
            'Ghost': ['ghost.io', 'ghost-url', '/ghost/api/'],
            'Contentful': ['contentful.com', 'ctfassets.net'],
            
            # Frameworks (Frontend)
            'React': ['react', '_jsx', '__react', 'react-dom', 'ReactDOM'],
            'Vue.js': ['vue.js', '__vue__', 'vue-router', 'vuex'],
            'Angular': ['ng-version', 'angular', '@angular', 'ng-app'],
            'Next.js': ['__NEXT_DATA__', '_next/static', 'next.js'],
            'Nuxt.js': ['__NUXT__', '_nuxt/', 'nuxt.js'],
            'Gatsby': ['gatsby', '___gatsby', 'gatsby-plugin'],
            'Svelte': ['svelte', 'svelte-'],
            'Ember.js': ['ember', 'ember-application'],
            'Backbone.js': ['backbone', 'Backbone'],
            'Alpine.js': ['alpine', 'x-data'],
            'Solid.js': ['solid-js', 'solidjs'],
            'Preact': ['preact', 'preact/'],
            
            # Backend Frameworks
            'Laravel': ['laravel', 'XSRF-TOKEN', '/vendor/laravel'],
            'Django': ['csrfmiddlewaretoken', 'django', '__admin__'],
            'Flask': ['flask', 'werkzeug'],
            'Express.js': ['express', 'x-powered-by: Express'],
            'Ruby on Rails': ['rails', 'csrf-param', 'csrf-token'],
            'ASP.NET': ['aspnet', '__VIEWSTATE', '__EVENTVALIDATION'],
            'Spring': ['spring', 'jsessionid', 'spring-framework'],
            'FastAPI': ['fastapi', 'starlette'],
            
            # JavaScript Libraries
            'jQuery': ['jquery', 'jQuery', 'jquery.min.js'],
            'Bootstrap': ['bootstrap', 'Bootstrap', 'bootstrap.min.css'],
            'Tailwind CSS': ['tailwindcss', 'tailwind', 'tw-'],
            'Material-UI': ['material-ui', 'mui', '@mui'],
            'Ant Design': ['antd', 'ant-design'],
            'Chakra UI': ['chakra-ui', '@chakra-ui'],
            'Bulma': ['bulma', 'bulma.min.css'],
            'Foundation': ['foundation', 'zurb'],
            'Semantic UI': ['semantic-ui', 'semantic.min'],
            
            # Analytics & Tracking
            'Google Analytics': ['google-analytics.com/analytics.js', 'GoogleAnalyticsObject', 'gtag', 'ga.js'],
            'Google Tag Manager': ['googletagmanager.com/gtm.js', 'GTM-', 'dataLayer'],
            'Facebook Pixel': ['facebook.net/en_US/fbevents.js', 'fbq(', 'connect.facebook.net'],
            'Hotjar': ['hotjar.com', 'hjid', 'hj('],
            'Mixpanel': ['mixpanel.com', 'mixpanel.init'],
            'Segment': ['segment.com', 'analytics.js', 'segment.io'],
            'Amplitude': ['amplitude.com', 'amplitude.init'],
            'Matomo': ['matomo', 'piwik'],
            
            # E-commerce
            'WooCommerce': ['woocommerce', 'wc-', 'wc_add_to_cart'],
            'PrestaShop': ['prestashop', '/modules/', 'PrestaShop'],
            'OpenCart': ['opencart', 'route='],
            'BigCommerce': ['bigcommerce.com', 'bc-sf-filter'],
            
            # CDN & Hosting
            'Cloudflare': ['cloudflare', 'cf-ray', '__cfduid'],
            'Akamai': ['akamai', 'akamaihd.net'],
            'Fastly': ['fastly', 'fastly.net'],
            'Amazon CloudFront': ['cloudfront.net', 'x-amz-'],
            'Netlify': ['netlify', 'netlify.app'],
            'Vercel': ['vercel', 'vercel.app', '_vercel'],
            'GitHub Pages': ['github.io'],
            
            # Server Software
            'Nginx': [],
            'Apache': [],
            'Microsoft-IIS': [],
            'LiteSpeed': [],
            'Caddy': [],
            
            # Build Tools (detectable in source)
            'Webpack': ['webpack', 'webpackJsonp'],
            'Vite': ['vite', '/@vite/'],
            'Parcel': ['parcel-bundler'],
            'Rollup': ['rollup'],
            
            # Payment Processors
            'Stripe': ['stripe.com', 'stripe.js', 'Stripe('],
            'PayPal': ['paypal.com', 'paypal-buttons'],
            'Square': ['squareup.com', 'square.com/v2/'],
            
            # Chat/Support
            'Intercom': ['intercom.io', 'intercomSettings'],
            'Drift': ['drift.com', 'drift.load'],
            'Zendesk': ['zendesk.com', 'zdassets.com'],
            'Tawk.to': ['tawk.to', 'Tawk_API'],
            'LiveChat': ['livechatinc.com', 'LC_API'],
        }
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect technology stack with advanced deep scanning
        
        Returns:
            dict: {
                'technologies': list,
                'cms': str,
                'framework': str,
                'server': str,
                'analytics': list,
                'details': list,
                'hidden_tech': dict,  # NEW: Hidden technologies detected
                'javascript_frameworks': list,  # NEW: JS frameworks found
                'css_frameworks': list,  # NEW: CSS frameworks found
                'build_tools': list,  # NEW: Build tools detected
                'cdn_providers': list,  # NEW: CDN services
                'versions': dict  # NEW: Version information
            }
        """
        logger.info(f"Checking tech stack for: {url}")
        
        result = {
            'technologies': [],
            'detected': [],  # For backwards compatibility with aggregator
            'cms': None,
            'framework': None,
            'frameworks': [],  # For backwards compatibility with aggregator
            'server': None,
            'analytics': [],
            'details': [],
            'hidden_tech': {},
            'javascript_frameworks': [],
            'css_frameworks': [],
            'build_tools': [],
            'cdn_providers': [],
            'versions': {}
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
                
                if response.status_code != 200:
                    result['error'] = f"HTTP {response.status_code}"
                    return result
                
                # Check all headers (enhanced)
                result['hidden_tech']['headers'] = self._analyze_headers(response.headers)
                
                # Check server from headers
                server_header = response.headers.get('server', '').lower()
                if server_header:
                    for tech in ['nginx', 'apache', 'microsoft-iis', 'litespeed', 'caddy']:
                        if tech in server_header:
                            result['server'] = tech.title()
                            result['technologies'].append(result['server'])
                            break
                
                # Check X-Powered-By header
                powered_by = response.headers.get('x-powered-by', '')
                if powered_by:
                    result['details'].append(f"Powered by: {powered_by}")
                    result['technologies'].append(powered_by)
                
                # Parse HTML
                soup = BeautifulSoup(response.text, 'html.parser')
                html_content = response.text
                html_lower = html_content.lower()
                
                # ADVANCED: Deep JavaScript analysis
                js_analysis = self._analyze_javascript(soup, html_content)
                result['javascript_frameworks'] = js_analysis['frameworks']
                result['build_tools'] = js_analysis['build_tools']
                result['versions'].update(js_analysis['versions'])
                result['technologies'].extend(js_analysis['frameworks'])
                result['technologies'].extend(js_analysis['build_tools'])
                
                # ADVANCED: CSS framework detection
                css_analysis = self._analyze_css(soup, html_content)
                result['css_frameworks'] = css_analysis['frameworks']
                result['technologies'].extend(css_analysis['frameworks'])
                
                # ADVANCED: CDN detection
                cdn_analysis = self._detect_cdn(soup, html_content)
                result['cdn_providers'] = cdn_analysis
                result['technologies'].extend(cdn_analysis)
                
                # ADVANCED: Meta tag analysis
                meta_info = self._analyze_meta_tags(soup)
                result['hidden_tech']['meta'] = meta_info
                if meta_info.get('generator'):
                    result['technologies'].append(meta_info['generator'])
                
                # Standard detection
                detected = self._detect_technologies(soup, html_lower)
                result['technologies'].extend(detected)
                result['technologies'] = list(set(result['technologies']))  # Remove duplicates
                
                # Copy to 'detected' for backwards compatibility
                result['detected'] = result['technologies'].copy()
                
                # Categorize
                cms_list = ['WordPress', 'Drupal', 'Joomla', 'Magento', 'Shopify', 'Wix', 'Squarespace', 'Webflow', 'Ghost']
                framework_list = ['React', 'Vue.js', 'Angular', 'Next.js', 'Nuxt.js', 'Gatsby', 'Svelte', 'Ember.js', 'Solid.js']
                analytics_list = ['Google Analytics', 'Google Tag Manager', 'Facebook Pixel', 'Hotjar', 'Mixpanel', 'Segment']
                
                for tech in result['technologies']:
                    if tech in cms_list and not result['cms']:
                        result['cms'] = tech
                    if tech in framework_list:
                        if not result['framework']:
                            result['framework'] = tech
                        result['frameworks'].append(tech)  # Add to list for aggregator
                    if tech in analytics_list:
                        result['analytics'].append(tech)
                
                # Add comprehensive details
                if result['cms']:
                    result['details'].append(f"CMS: {result['cms']}")
                if result['framework']:
                    result['details'].append(f"Framework: {result['framework']}")
                if result['server']:
                    result['details'].append(f"Server: {result['server']}")
                if result['analytics']:
                    result['details'].append(f"Analytics: {', '.join(result['analytics'][:2])}")
                if result['build_tools']:
                    result['details'].append(f"Build: {', '.join(result['build_tools'][:2])}")
                if result['cdn_providers']:
                    result['details'].append(f"CDN: {', '.join(result['cdn_providers'][:2])}")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking tech stack for {url}: {e}")
            result['error'] = str(e)
        
        return result
    
    def _detect_technologies(self, soup: BeautifulSoup, html: str) -> List[str]:
        """Detect technologies from HTML content"""
        detected = []
        
        for tech, signatures in self.technologies.items():
            for signature in signatures:
                if signature.lower() in html:
                    detected.append(tech)
                    break
        
        return detected
    
    def _analyze_javascript(self, soup: BeautifulSoup, html: str) -> dict:
        """ADVANCED: Deep JavaScript analysis to detect hidden frameworks"""
        result = {
            'frameworks': [],
            'build_tools': [],
            'versions': {}
        }
        
        # Extract all script tags
        scripts = soup.find_all('script')
        script_content = ' '.join([s.get_text() for s in scripts if s.get_text()])
        
        # Check script sources
        script_srcs = [s.get('src', '') for s in scripts if s.get('src')]
        all_script_text = script_content + ' ' + ' '.join(script_srcs)
        
        # Framework detection patterns
        framework_patterns = {
            'React': [r'react[.-]?(?:dom)?', r'_reactRootContainer', r'__react'],
            'Vue.js': [r'vue[.-]?(?:js)?', r'__vue__', r'createApp'],
            'Angular': [r'angular[.-]?(?:js)?', r'ng-version', r'@angular'],
            'Next.js': [r'next[.-]?(?:js)?', r'__NEXT_DATA__', r'_next/static'],
            'Svelte': [r'svelte', r'svelte-'],
            'Solid.js': [r'solid-js', r'createSignal'],
            'Alpine.js': [r'alpine', r'x-data'],
            'Stimulus': [r'stimulus', r'data-controller'],
            'Lit': [r'lit-element', r'lit-html']
        }
        
        for framework, patterns in framework_patterns.items():
            for pattern in patterns:
                if re.search(pattern, all_script_text, re.IGNORECASE):
                    result['frameworks'].append(framework)
                    # Try to extract version
                    version_match = re.search(rf'{pattern}[@/]?([\d.]+)', all_script_text, re.IGNORECASE)
                    if version_match:
                        result['versions'][framework] = version_match.group(1)
                    break
        
        # Build tool detection
        build_patterns = {
            'Webpack': [r'webpack', r'webpackJsonp', r'__webpack_require__'],
            'Vite': [r'vite', r'/@vite/', r'import\.meta'],
            'Rollup': [r'rollup'],
            'Parcel': [r'parcel'],
            'esbuild': [r'esbuild']
        }
        
        for tool, patterns in build_patterns.items():
            for pattern in patterns:
                if re.search(pattern, all_script_text, re.IGNORECASE):
                    result['build_tools'].append(tool)
                    break
        
        # Detect inline framework indicators
        if '__NEXT_DATA__' in html:
            if 'Next.js' not in result['frameworks']:
                result['frameworks'].append('Next.js')
        if '__NUXT__' in html:
            if 'Nuxt.js' not in result['frameworks']:
                result['frameworks'].append('Nuxt.js')
        if '___gatsby' in html:
            if 'Gatsby' not in result['frameworks']:
                result['frameworks'].append('Gatsby')
        
        return result
    
    def _analyze_css(self, soup: BeautifulSoup, html: str) -> dict:
        """ADVANCED: Detect CSS frameworks from stylesheets and classes"""
        result = {
            'frameworks': []
        }
        
        # Extract all link tags for stylesheets
        links = soup.find_all('link', rel='stylesheet')
        link_hrefs = [l.get('href', '') for l in links]
        
        # Extract class names from HTML
        all_classes = []
        for tag in soup.find_all(class_=True):
            classes = tag.get('class', [])
            all_classes.extend(classes if isinstance(classes, list) else [classes])
        
        class_text = ' '.join(all_classes).lower()
        link_text = ' '.join(link_hrefs).lower()
        combined = class_text + ' ' + link_text
        
        # CSS Framework signatures
        css_frameworks = {
            'Bootstrap': ['bootstrap', 'btn-', 'col-', 'row', 'container'],
            'Tailwind CSS': ['tailwind', 'tw-', 'prose', 'flex', 'grid'],
            'Material-UI': ['mui-', 'makeStyles', '@mui'],
            'Bulma': ['bulma', 'column', 'button is-'],
            'Foundation': ['foundation', 'grid-x'],
            'Semantic UI': ['semantic', 'ui button'],
            'Ant Design': ['antd', 'ant-'],
            'Chakra UI': ['chakra-ui', 'css-'],
            'Materialize': ['materialize']
        }
        
        for framework, signatures in css_frameworks.items():
            for sig in signatures:
                if sig in combined:
                    result['frameworks'].append(framework)
                    break
        
        return result
    
    def _detect_cdn(self, soup: BeautifulSoup, html: str) -> list:
        """ADVANCED: Detect CDN providers from resource URLs"""
        cdn_providers = []
        
        # Extract all external resources
        resources = []
        for tag in soup.find_all(['script', 'link', 'img']):
            src = tag.get('src') or tag.get('href')
            if src:
                resources.append(src.lower())
        
        resource_text = ' '.join(resources)
        
        # CDN signatures
        cdn_patterns = {
            'Cloudflare': ['cloudflare', 'cdnjs.cloudflare.com'],
            'Amazon CloudFront': ['cloudfront.net'],
            'Fastly': ['fastly.net'],
            'Akamai': ['akamai', 'akamaihd.net'],
            'Netlify': ['netlify.app', 'netlify.com'],
            'Vercel': ['vercel.app', 'vercel.com'],
            'jsDelivr': ['jsdelivr.net'],
            'unpkg': ['unpkg.com'],
            'Google CDN': ['googleapis.com', 'gstatic.com']
        }
        
        for cdn, patterns in cdn_patterns.items():
            for pattern in patterns:
                if pattern in resource_text:
                    cdn_providers.append(cdn)
                    break
        
        return list(set(cdn_providers))
    
    def _analyze_headers(self, headers: dict) -> dict:
        """ADVANCED: Extract technology info from HTTP headers"""
        header_info = {}
        
        # Security headers (indicate modern stack)
        security_headers = [
            'strict-transport-security',
            'content-security-policy',
            'x-content-type-options',
            'x-frame-options',
            'x-xss-protection'
        ]
        
        header_info['security_headers'] = [h for h in security_headers if h in [k.lower() for k in headers.keys()]]
        
        # Technology-revealing headers
        tech_headers = {
            'x-powered-by': headers.get('x-powered-by'),
            'x-aspnet-version': headers.get('x-aspnet-version'),
            'x-drupal-cache': headers.get('x-drupal-cache'),
            'x-generator': headers.get('x-generator'),
            'x-runtime': headers.get('x-runtime')
        }
        
        header_info['tech_headers'] = {k: v for k, v in tech_headers.items() if v}
        
        return header_info
    
    def _analyze_meta_tags(self, soup: BeautifulSoup) -> dict:
        """ADVANCED: Extract technology info from meta tags"""
        meta_info = {}
        
        # Generator meta tag
        generator = soup.find('meta', attrs={'name': 'generator'})
        if generator:
            meta_info['generator'] = generator.get('content', '')
        
        # Framework-specific meta tags
        og_tags = soup.find_all('meta', property=re.compile(r'^og:'))
        if og_tags:
            meta_info['has_og_tags'] = True
        
        twitter_tags = soup.find_all('meta', attrs={'name': re.compile(r'^twitter:')})
        if twitter_tags:
            meta_info['has_twitter_cards'] = True
        
        return meta_info
