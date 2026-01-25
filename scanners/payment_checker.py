"""Payment provider detection module"""
from typing import Any, Dict

import httpx
from loguru import logger

import config


class PaymentChecker:
    """Detect payment providers and e-commerce indicators"""
    
    def __init__(self):
        self.timeout = config.HTTP_TIMEOUT
        
        # Payment provider signatures
        self.payment_providers = {
            'Stripe': ['stripe.com', 'stripe.js', 'data-stripe'],
            'PayPal': ['paypal.com', 'paypal', 'pp-'],
            'Square': ['squareup.com', 'square', 'sq-'],
            'Braintree': ['braintree', 'braintreegateway'],
            'Shopify Payments': ['shopify', 'shop-pay'],
            'Apple Pay': ['apple-pay', 'applepay'],
            'Google Pay': ['google-pay', 'googlepay', 'gpay'],
            'Amazon Pay': ['amazon-pay', 'amazonpay'],
            'Klarna': ['klarna'],
            'Afterpay': ['afterpay'],
            'Razorpay': ['razorpay'],
            'Paddle': ['paddle.com', 'paddle.js'],
            'Mollie': ['mollie.com'],
            'Adyen': ['adyen.com'],
        }
    
    async def check(self, url: str) -> Dict[str, Any]:
        """
        Detect payment providers
        
        Returns:
            dict: {
                'has_payment': bool,
                'payment_providers': list,
                'has_cart': bool,
                'has_checkout': bool,
                'payment_methods': list,
                'details': list
            }
        """
        logger.info(f"Checking payment providers for: {url}")
        
        result = {
            'has_payment': False,
            'payment_providers': [],
            'has_cart': False,
            'has_checkout': False,
            'payment_methods': [],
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
                
                if response.status_code != 200:
                    result['error'] = f"HTTP {response.status_code}"
                    return result
                
                html_lower = response.text.lower()
                
                # Detect payment providers
                for provider, signatures in self.payment_providers.items():
                    for signature in signatures:
                        if signature.lower() in html_lower:
                            result['payment_providers'].append(provider)
                            result['has_payment'] = True
                            break
                
                # Remove duplicates
                result['payment_providers'] = list(set(result['payment_providers']))
                
                # Check for shopping cart
                cart_keywords = ['shopping cart', 'cart', 'shopping-cart', 'add to cart', 'basket']
                if any(kw in html_lower for kw in cart_keywords):
                    result['has_cart'] = True
                    result['details'].append("Shopping cart detected")
                
                # Check for checkout
                checkout_keywords = ['checkout', 'check-out', '/checkout', 'proceed to checkout']
                if any(kw in html_lower for kw in checkout_keywords):
                    result['has_checkout'] = True
                    result['details'].append("Checkout process detected")
                
                # Detect payment method icons/mentions
                payment_methods = []
                method_keywords = {
                    'Visa': ['visa'],
                    'Mastercard': ['mastercard', 'master card'],
                    'American Express': ['american express', 'amex'],
                    'Discover': ['discover'],
                    'PayPal': ['paypal'],
                    'Bitcoin': ['bitcoin', 'btc'],
                    'Cryptocurrency': ['crypto', 'cryptocurrency'],
                }
                
                for method, keywords in method_keywords.items():
                    if any(kw in html_lower for kw in keywords):
                        payment_methods.append(method)
                
                result['payment_methods'] = payment_methods
                
                # Add details
                if result['payment_providers']:
                    providers = ', '.join(result['payment_providers'][:3])
                    result['details'].append(f"Providers: {providers}")
                if result['payment_methods']:
                    methods = ', '.join(result['payment_methods'][:3])
                    result['details'].append(f"Methods: {methods}")
        
        except httpx.TimeoutException:
            result['error'] = 'Request timeout'
        except Exception as e:
            logger.error(f"Error checking payment for {url}: {e}")
            result['error'] = str(e)
        
        return result
