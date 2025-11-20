"""
Web Scraper using Kimi 2 API
Scrapes websites to extract product information including SKUs
"""
import requests
import json
from typing import Dict, List, Optional
from config import Config
import re

class WebScraper:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or Config.KIMI_API_KEY
        # Kimi 2 API endpoint (Moonshot AI)
        # Documentation: https://platform.moonshot.cn/docs
        self.base_url = "https://api.moonshot.cn/v1/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # If no API key, we'll use fallback scraping
        if not self.api_key:
            print("Warning: No Kimi API key found. Will use fallback scraping method.")
        else:
            # Verify API key format
            if not self.api_key.startswith('sk-'):
                print(f"Warning: API key doesn't start with 'sk-'. Format: {self.api_key[:10]}...")
            # Test API key (optional, can be disabled for performance)
            # self._verify_api_key()
    
    def _verify_api_key(self) -> bool:
        """
        Verify if the API key is valid by making a test request
        """
        try:
            test_url = "https://api.moonshot.cn/v1/models"
            response = requests.get(test_url, headers={"Authorization": f"Bearer {self.api_key}"}, timeout=5)
            if response.status_code == 200:
                print("✅ Kimi API key is valid!")
                return True
            elif response.status_code == 401:
                print("❌ Kimi API key authentication failed. Please check:")
                print("   1. API key is correct and copied completely")
                print("   2. API key is activated in Moonshot console")
                print("   3. API key has proper permissions")
                print("   Falling back to basic scraping method.")
                return False
            else:
                print(f"⚠️  Kimi API returned status {response.status_code}")
                return False
        except Exception as e:
            print(f"⚠️  Could not verify Kimi API key: {e}")
            return False
    
    def scrape_website(self, url: str) -> Dict:
        """
        Scrape a website using Kimi 2 API to extract product information
        
        Note: For sites with anti-scraping protection (like Amazon), 
        the Kimi API should handle this better. If Kimi API fails,
        fallback scraping is used but may have limited success.
        
        Args:
            url: The website URL to scrape
            
        Returns:
            Dictionary containing scraped data including SKUs
        """
        try:
            # Use Kimi API to analyze and extract information from the website
            prompt = f"""
            Please scrape and analyze the following website: {url}
            
            Extract the following information:
            1. Product names and descriptions
            2. SKU numbers (product codes, model numbers, item IDs)
            3. Product categories
            4. Brand information
            5. Product images URLs
            6. Pricing information (if available)
            
            Return the information in a structured JSON format with the following structure:
            {{
                "brand_name": "...",
                "category": "...",
                "products": [
                    {{
                        "name": "...",
                        "sku": "...",
                        "description": "...",
                        "image_url": "...",
                        "price": "..."
                    }}
                ]
            }}
            """
            
            # Try different model names that might work with Kimi/Moonshot API
            # Based on Moonshot AI documentation, try these model names:
            models_to_try = [
                "moonshot-v1-8k",      # Standard model
                "moonshot-v1-32k",     # Larger context
                "moonshot-v1-128k",    # Largest context
                "moonshot-v1-8k-2024-03-11",  # Specific version
                "gpt-3.5-turbo"        # Fallback if using OpenAI-compatible endpoint
            ]
            
            for model_name in models_to_try:
                try:
                    payload = {
                        "model": model_name,
                        "messages": [
                            {
                                "role": "user",
                                "content": prompt
                            }
                        ],
                        "temperature": 0.3
                    }
                    
                    response = requests.post(
                        self.base_url,
                        headers=self.headers,
                        json=payload,
                        timeout=30
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        content = result.get('choices', [{}])[0].get('message', {}).get('content', '')
                        
                        # Try to extract JSON from the response
                        json_data = self._extract_json(content)
                        if json_data.get('products'):  # If we got valid data
                            print(f"Successfully scraped using model: {model_name}")
                            return json_data
                    elif response.status_code == 401:
                        # Kimi API authentication issue
                        if model_name == models_to_try[0]:  # Only show message once
                            print("⚠️  Kimi API authentication failed (401).")
                            print("   This usually means the API key needs activation in Moonshot console.")
                            print("   Run 'python3 check_kimi_api.py' for diagnostic help.")
                            print("   Falling back to basic scraping method (this still works!).")
                        break
                    else:
                        # Log other errors for debugging
                        print(f"API returned status {response.status_code} for model {model_name}")
                        if response.status_code == 404:
                            print(f"Model {model_name} not found. Trying next model...")
                        continue
                except requests.exceptions.RequestException as e:
                    print(f"Network error with model {model_name}: {e}")
                    continue
                except Exception as e:
                    print(f"Error with model {model_name}: {e}")
                    continue
            
            # Fallback: Use traditional scraping if API fails
            # This is normal - fallback method works for any website
            return self._fallback_scrape(url)
                
        except Exception as e:
            print(f"Error scraping with Kimi API: {e}")
            return self._fallback_scrape(url)
    
    def _extract_json(self, text: str) -> Dict:
        """Extract JSON from API response text"""
        try:
            # Try to find JSON in the response
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        # Fallback structure
        return {
            "brand_name": "Unknown",
            "category": "General",
            "products": []
        }
    
    def _extract_sku_from_url(self, url: str) -> str:
        """
        Intelligently extract product codes/SKUs from URL patterns
        Works for any e-commerce site, not just Amazon
        """
        # Common URL patterns for product codes
        patterns = [
            r'/dp/([A-Z0-9]{10,})',           # Amazon ASIN
            r'/product/([A-Z0-9\-]+)',        # Generic product codes
            r'/p/([A-Z0-9\-]+)',              # Short product path
            r'/item/([A-Z0-9\-]+)',           # Item codes
            r'/sku/([A-Z0-9\-]+)',            # Direct SKU in URL
            r'/id/([A-Z0-9\-]+)',             # ID-based
            r'[?&]sku=([A-Z0-9\-]+)',         # Query parameter SKU
            r'[?&]product_id=([A-Z0-9\-]+)',  # Query parameter product_id
            r'[?&]id=([A-Z0-9\-]+)',          # Query parameter id
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url, re.IGNORECASE)
            if match:
                sku = match.group(1)
                # Validate: should be reasonable length (5-20 chars typically)
                if 5 <= len(sku) <= 20:
                    return sku
        return None
    
    def _extract_product_name_from_url(self, url: str) -> str:
        """
        Extract product name from URL path (common in e-commerce URLs)
        Example: /Dfacio-Crevice-Cleaning-Supplies-Bathroom/dp/B0D41JFYRR
        """
        try:
            # Extract path between domain and product code
            # Pattern: /Product-Name-Here/dp/CODE or /product-name-here/product/CODE
            path_match = re.search(r'/([^/]+?)/(?:dp|product|p|item|sku)/([A-Z0-9\-]+)', url, re.IGNORECASE)
            if path_match:
                name_part = path_match.group(1)
                # Convert hyphens to spaces and capitalize
                name = name_part.replace('-', ' ').replace('_', ' ')
                # Capitalize each word
                name = ' '.join(word.capitalize() for word in name.split())
                # Validate: should be reasonable length and not just numbers
                if 5 < len(name) < 200 and not name.replace(' ', '').isdigit():
                    return name
        except:
            pass
        return None
    
    def _extract_product_info(self, soup, url: str) -> Dict:
        """
        Generic product information extraction using common patterns
        """
        product_info = {
            "name": None,
            "sku": None,
            "description": None,
            "image_url": None,
            "price": None
        }
        
        # Try to extract product name using common selectors (more comprehensive)
        name_selectors = [
            # Amazon-specific (but generic enough)
            '#productTitle',
            'span#productTitle',
            'h1.a-size-large',
            'h1[data-automation-id="title"]',
            # Generic e-commerce patterns
            'h1[class*="product"]',
            'h1[class*="title"]',
            'h1[class*="name"]',
            '[class*="product-title"]',
            '[class*="product-name"]',
            '[class*="productTitle"]',
            '[id*="product-title"]',
            '[id*="product-name"]',
            '[id*="productTitle"]',
            'h1.product-title',
            'h1.product-name',
            '.product-title',
            '.product-name',
            # Fallback to any h1
            'h1'
        ]
        
        for selector in name_selectors:
            try:
                elem = soup.select_one(selector)
                if elem:
                    text = elem.get_text().strip()
                    # Clean up text (remove extra whitespace, newlines)
                    text = ' '.join(text.split())
                    # Validate: reasonable length and not just generic text
                    if (text and 
                        3 < len(text) < 300 and 
                        text.lower() not in ['product', 'title', 'name', 'item'] and
                        not text.startswith('http')):
                        product_info["name"] = text
                        print(f"Found product name: {text[:50]}...")
                        break
            except Exception as e:
                continue
        
        # If no name found, try extracting from title tag
        if not product_info["name"]:
            title = soup.find('title')
            if title:
                title_text = title.get_text().strip()
                # Common patterns: "Product Name | Brand" or "Product Name - Brand" or "Product Name : Brand"
                # Split on common separators
                parts = re.split(r'[|\-–—:]', title_text)
                if len(parts) > 0:
                    potential_name = parts[0].strip()
                    # Remove common brand suffixes (generic, not hardcoded)
                    potential_name = re.sub(r'\s*:\s*[^:]+$', '', potential_name)  # Remove everything after last colon
                    potential_name = re.sub(r'\s*-\s*[^-]+$', '', potential_name)  # Remove everything after last dash
                    potential_name = re.sub(r'\s*\|\s*[^|]+$', '', potential_name)  # Remove everything after last pipe
                    potential_name = potential_name.strip()
                    
                    # Validate: should be meaningful product name, not just domain/brand
                    # Check if it looks like a domain or generic text
                    is_domain = re.match(r'^[a-z0-9\-]+\.(com|net|org|io|co)', potential_name.lower())
                    is_generic = potential_name.lower() in ['product', 'title', 'name', 'item', 'home', 'page']
                    
                    if (3 < len(potential_name) < 200 and 
                        not is_domain and 
                        not is_generic and
                        len(potential_name.split()) > 1):  # Should have multiple words
                        product_info["name"] = potential_name
                        print(f"Extracted product name from title: {potential_name[:50]}...")
                    else:
                        # Try to find a better part in the title
                        for part in parts:
                            part = part.strip()
                            is_part_domain = re.match(r'^[a-z0-9\-]+\.(com|net|org|io|co)', part.lower())
                            if (10 < len(part) < 200 and 
                                not is_part_domain and
                                part.lower() not in ['product', 'title', 'name', 'item', 'home', 'page'] and
                                len(part.split()) > 1):
                                product_info["name"] = part
                                print(f"Extracted product name from title (alternative): {part[:50]}...")
                                break
        
        # Try to extract SKU from page content (but be more careful)
        text_content = soup.get_text()
        sku_patterns = [
            r'ASIN[:\s#]+([A-Z0-9]{10})',           # Amazon ASIN (most reliable)
            r'SKU[:\s#]+([A-Z0-9\-]{5,20})',
            r'Product Code[:\s#]+([A-Z0-9\-]{5,20})',
            r'Item[:\s#]+([A-Z0-9\-]{5,20})',
            r'Model[:\s#]+([A-Z0-9\-]{5,20})',
            r'UPC[:\s#]+([0-9]{8,14})',
            r'Product ID[:\s#]+([A-Z0-9\-]{5,20})',
        ]
        
        # Avoid common false positives
        false_positives = ['about', 'contact', 'help', 'support', 'home', 'page', 'menu', 'nav', 'link']
        
        for pattern in sku_patterns:
            matches = re.findall(pattern, text_content, re.IGNORECASE)
            if matches:
                # Take the first reasonable match that's not a false positive
                for match in matches:
                    match_lower = match.lower()
                    # Skip if it's a common word or too short
                    if (5 <= len(match) <= 20 and 
                        match_lower not in false_positives and
                        not match_lower.isalpha()):  # Should contain numbers or be alphanumeric
                        product_info["sku"] = match
                        break
                if product_info["sku"]:
                    break
        
        # Try to extract price (more comprehensive patterns)
        price_patterns = [
            r'\$\s*[\d,]+\.?\d*',                    # $10.99, $1,234.56
            r'[\d,]+\.?\d*\s*(USD|EUR|GBP|INR|INR)', # 10.99 USD
            r'Price[:\s#]+([\d,]+\.?\d*)',           # Price: 10.99
            r'₹\s*[\d,]+\.?\d*',                     # ₹999.99 (Indian Rupee)
            r'€\s*[\d,]+\.?\d*',                     # €10.99 (Euro)
            r'£\s*[\d,]+\.?\d*',                     # £10.99 (Pound)
            r'[\d,]+\.?\d*\s*Rs',                    # 999.99 Rs
        ]
        
        # Try to find price in common price elements first (prioritize main product price)
        price_selectors = [
            '[id*="price"]',                    # ID-based (usually main price)
            '[class*="a-price-whole"]',         # Amazon price whole part
            '[class*="a-price"]',               # Amazon price
            '[data-price]',
            '[data-cost]',
            '[class*="price"]',                  # Generic price class
            '[class*="cost"]',                   # Generic cost class
        ]
        
        # Collect all potential prices and pick the most likely one
        potential_prices = []
        
        for selector in price_selectors:
            try:
                price_elems = soup.select(selector)
                for price_elem in price_elems:
                    price_text = price_elem.get_text().strip()
                    for pattern in price_patterns:
                        match = re.search(pattern, price_text, re.IGNORECASE)
                        if match:
                            price_value = match.group(0).strip()
                            # Prioritize prices that look like actual product prices
                            # (usually larger amounts, not small fees)
                            potential_prices.append((price_value, len(price_text)))
            except:
                continue
        
        # If we found prices, pick the one from the shortest text (usually the main price)
        if potential_prices:
            # Sort by text length (shorter = more likely to be main price)
            potential_prices.sort(key=lambda x: x[1])
            product_info["price"] = potential_prices[0][0]
            print(f"Found price: {product_info['price']}")
        
        # Fallback: search in full text (but be more selective)
        if not product_info["price"]:
            # Look for price patterns near price-related keywords
            price_context_patterns = [
                r'(?:Price|Cost|₹|\$|€|£)[:\s]*([\d,]+\.?\d*)',
                r'([\d,]+\.?\d*)\s*(?:₹|\$|€|£|USD|INR|EUR|GBP)',
            ]
            for pattern in price_context_patterns:
                matches = re.findall(pattern, text_content, re.IGNORECASE)
                if matches:
                    # Take the largest price (usually the main product price)
                    prices = []
                    for match in matches:
                        if isinstance(match, tuple):
                            price_str = match[0] if match[0] else match[1] if len(match) > 1 else ''
                        else:
                            price_str = str(match)
                        # Convert to number for comparison
                        try:
                            price_num = float(price_str.replace(',', ''))
                            if 10 <= price_num <= 1000000:  # Reasonable price range
                                prices.append((price_num, price_str))
                        except:
                            pass
                    if prices:
                        # Sort by amount and take the largest (likely main price)
                        prices.sort(reverse=True)
                        # Format with currency if found
                        currency_match = re.search(r'(₹|\$|€|£)', text_content[:5000], re.IGNORECASE)
                        currency = currency_match.group(0) if currency_match else ''
                        product_info["price"] = f"{currency}{prices[0][1]}" if currency else prices[0][1]
                        print(f"Found price in text: {product_info['price']}")
                        break
        
        # Try to extract product description
        desc_selectors = [
            'meta[property="og:description"]',  # Open Graph (most reliable)
            'meta[name="description"]',
            '[id*="productDescription"]',       # Amazon product description
            '[class*="product-description"]',
            '[id*="product-description"]',
            '[class*="description"]',
            '[id*="description"]',
            '[class*="product-details"]',
            '[id*="product-details"]',
            '[data-description]',
        ]
        
        for selector in desc_selectors:
            try:
                desc_elem = soup.select_one(selector)
                if desc_elem:
                    if desc_elem.name == 'meta':
                        desc_text = desc_elem.get('content', '')
                    else:
                        desc_text = desc_elem.get_text().strip()
                    
                    # Clean up description
                    desc_text = ' '.join(desc_text.split())
                    # Filter out very short or very long descriptions
                    if 20 < len(desc_text) < 2000:  # Reasonable description length
                        # Skip if it's just navigation text
                        if desc_text.lower() not in ['home', 'about', 'contact', 'help', 'support']:
                            product_info["description"] = desc_text
                            print(f"Found description: {desc_text[:50]}...")
                            break
            except:
                continue
        
        # Fallback: Try to extract from bullet points or feature lists
        if not product_info["description"]:
            try:
                # Look for common description containers
                desc_containers = soup.select('[class*="feature"], [class*="bullet"], [class*="detail"], [id*="feature"]')
                desc_parts = []
                for container in desc_containers[:5]:  # Limit to first 5
                    text = container.get_text().strip()
                    if 10 < len(text) < 200:
                        desc_parts.append(text)
                if desc_parts:
                    product_info["description"] = '. '.join(desc_parts[:3])  # Join first 3
                    print(f"Found description from features: {product_info['description'][:50]}...")
            except:
                pass
        
        # Try to extract from JSON-LD structured data (common in e-commerce)
        if not product_info["description"] or not product_info["price"] or not product_info["image_url"]:
            try:
                json_ld_scripts = soup.find_all('script', type='application/ld+json')
                for script in json_ld_scripts:
                    try:
                        data = json.loads(script.string)
                        # Handle both single objects and arrays
                        if isinstance(data, list):
                            data = data[0] if data else {}
                        
                        # Extract description
                        if not product_info["description"]:
                            desc = data.get('description') or data.get('about')
                            if desc and 20 < len(desc) < 1000:
                                product_info["description"] = desc
                                print(f"Found description from JSON-LD: {desc[:50]}...")
                        
                        # Extract price
                        if not product_info["price"]:
                            offers = data.get('offers', {})
                            if isinstance(offers, list):
                                offers = offers[0] if offers else {}
                            price = offers.get('price') or data.get('price')
                            if price:
                                currency = offers.get('priceCurrency', '') or data.get('priceCurrency', '')
                                if currency:
                                    product_info["price"] = f"{currency} {price}"
                                else:
                                    product_info["price"] = str(price)
                                print(f"Found price from JSON-LD: {product_info['price']}")
                        
                        # Extract image
                        if not product_info["image_url"]:
                            image = data.get('image')
                            if isinstance(image, list):
                                image = image[0] if image else None
                            if image:
                                if isinstance(image, dict):
                                    image = image.get('url') or image.get('@id')
                                if image and (image.startswith('http') or image.startswith('//')):
                                    if image.startswith('//'):
                                        image = 'https:' + image
                                    product_info["image_url"] = image
                                    print(f"Found image from JSON-LD: {image[:50]}...")
                    except:
                        continue
            except:
                pass
        
        # Try to extract product image URL (prioritize main product images)
        image_selectors = [
            'meta[property="og:image"]',      # Open Graph (most reliable)
            'meta[name="twitter:image"]',     # Twitter card
            'img[id*="landingImage"]',        # Amazon main image
            'img[id*="main-image"]',          # Main product image
            'img[data-main-image]',
            '[id*="main-image"] img',
            '[id*="product-image"] img',
            '[class*="main-image"] img',
            'img[class*="product"][class*="main"]',
            'img[class*="product"]',
            'img[id*="product"]',
        ]
        
        # Filter words that indicate it's NOT a product image
        skip_words = ['logo', 'icon', 'avatar', 'placeholder', 'spinner', 'banner', 'ad', 'advertisement', 'nav', 'menu', 'button']
        
        for selector in image_selectors:
            try:
                img_elem = soup.select_one(selector)
                if img_elem:
                    if img_elem.name == 'meta':
                        img_url = img_elem.get('content', '')
                    else:
                        # Try multiple attributes for lazy-loaded images
                        img_url = (img_elem.get('src', '') or 
                                  img_elem.get('data-src', '') or 
                                  img_elem.get('data-lazy-src', '') or 
                                  img_elem.get('data-old-src', '') or
                                  img_elem.get('data-a-dynamic-image', ''))
                        # Handle Amazon's dynamic image attribute (JSON string)
                        if not img_url and img_elem.get('data-a-dynamic-image'):
                            try:
                                dynamic_data = json.loads(img_elem.get('data-a-dynamic-image', '{}'))
                                if dynamic_data:
                                    # Get the first image URL from the dict
                                    img_url = list(dynamic_data.keys())[0] if dynamic_data else ''
                            except:
                                pass
                    
                    # Validate image URL
                    if img_url and (img_url.startswith('http') or img_url.startswith('//')):
                        if img_url.startswith('//'):
                            img_url = 'https:' + img_url
                        # Filter out small icons/logos and validate it's a real product image
                        img_url_lower = img_url.lower()
                        # More lenient check - just avoid obvious non-product images
                        if not any(skip in img_url_lower for skip in skip_words):
                            product_info["image_url"] = img_url
                            print(f"Found image URL: {img_url[:80]}...")
                            break
            except Exception as e:
                continue
        
        # If still no image, try to find any large image that might be the product
        if not product_info["image_url"]:
            try:
                all_imgs = soup.find_all('img')
                for img in all_imgs:
                    img_url = img.get('src', '') or img.get('data-src', '')
                    if img_url and (img_url.startswith('http') or img_url.startswith('//')):
                        if img_url.startswith('//'):
                            img_url = 'https:' + img_url
                        img_url_lower = img_url.lower()
                        # Look for product-related keywords or long URLs (likely product images)
                        if (not any(skip in img_url_lower for skip in skip_words) and
                            (any(kw in img_url_lower for kw in ['product', 'image', 'photo', 'picture', 'media', 'amazon']) or
                             len(img_url) > 80)):  # Long URLs are usually product images
                            product_info["image_url"] = img_url
                            print(f"Found image URL (fallback): {img_url[:80]}...")
                            break
            except:
                pass
        
        return product_info
    
    def _extract_brand_name(self, soup, url: str) -> str:
        """
        Intelligently extract brand name from page
        """
        # Try title tag first
        title = soup.find('title')
        if title:
            title_text = title.text.strip()
            # Common patterns: "Product Name | Brand" or "Product Name - Brand"
            parts = re.split(r'[|\-–—]', title_text)
            if len(parts) > 1:
                # Usually brand is at the end
                brand = parts[-1].strip()
                if len(brand) < 50:  # Reasonable brand name length
                    return brand
        
        # Try meta tags
        og_site = soup.find('meta', property='og:site_name')
        if og_site and og_site.get('content'):
            return og_site.get('content').strip()
        
        # Try to extract from domain
        domain_match = re.search(r'https?://(?:www\.)?([^/]+)', url)
        if domain_match:
            domain = domain_match.group(1)
            # Remove TLD
            brand = domain.split('.')[0]
            return brand.capitalize()
        
        return "Unknown Brand"
    
    def _fallback_scrape(self, url: str) -> Dict:
        """
        Generic fallback scraping method using intelligent pattern matching
        Works for any website, not hardcoded for specific sites
        """
        try:
            from bs4 import BeautifulSoup
            import requests as req
            
            # Validate URL first
            if '...' in url or not url.startswith(('http://', 'https://')):
                print(f"Warning: Invalid URL format: {url}")
                # Try to extract SKU from URL anyway
                url_sku = self._extract_sku_from_url(url)
                return {
                    "brand_name": "Unknown",
                    "category": "General",
                    "products": [{"name": "Sample Product", "sku": url_sku or "SKU-001", "description": "", "image_url": "", "price": ""}]
                }
            
            # First, try to extract SKU from URL (works for any site)
            url_sku = self._extract_sku_from_url(url)
            if url_sku:
                print(f"Found product code in URL: {url_sku}")
            
            try:
                # Use more realistic browser headers to avoid blocking
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.9',
                    'Accept-Encoding': 'gzip, deflate, br',
                    'Connection': 'keep-alive',
                    'Upgrade-Insecure-Requests': '1',
                    'Sec-Fetch-Dest': 'document',
                    'Sec-Fetch-Mode': 'navigate',
                    'Sec-Fetch-Site': 'none',
                }
                response = req.get(url, timeout=15, headers=headers, allow_redirects=True)
                response.raise_for_status()  # Raise exception for bad status codes
                
                # Check if we got blocked (common indicators)
                if 'captcha' in response.text.lower() or 'robot' in response.text.lower() or len(response.text) < 5000:
                    print("Warning: Page might be blocked or content not fully loaded")
            except req.exceptions.RequestException as e:
                print(f"Error fetching URL: {e}")
                # Return with URL SKU if available
                return {
                    "brand_name": "Unknown",
                    "category": "General",
                    "products": [{"name": "Sample Product", "sku": url_sku or "SKU-001", "description": "", "image_url": "", "price": ""}]
                }
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Debug: Check if we got meaningful content
            page_text = soup.get_text()[:500]
            if len(page_text) < 100:
                print("Warning: Page content seems very short, might be blocked")
            
            # Extract brand name intelligently
            brand_name = self._extract_brand_name(soup, url)
            
            # Extract product information
            product_info = self._extract_product_info(soup, url)
            
            # Try to extract product name from URL if not found in page
            if not product_info["name"]:
                url_name = self._extract_product_name_from_url(url)
                if url_name:
                    product_info["name"] = url_name
                    print(f"Extracted product name from URL: {url_name[:50]}...")
            
            # ALWAYS prioritize URL SKU over page content (URL is more reliable)
            if url_sku:
                product_info["sku"] = url_sku
                print(f"Using product code from URL as SKU: {url_sku}")
            elif not product_info["sku"]:
                # Only use page content SKU if URL SKU not available
                pass
            
            # Build products list
            products = []
            if product_info["sku"]:
                products.append({
                    "name": product_info["name"] or f"Product {product_info['sku']}",
                    "sku": product_info["sku"],
                    "description": product_info["description"] or "",
                    "image_url": product_info["image_url"] or "",
                    "price": product_info["price"] or ""
                })
            else:
                # If no SKU found, try to find multiple products or use fallback
                text_content = soup.get_text()
                all_skus = []
                
                # Search for all potential SKUs
                sku_patterns = [
                    r'SKU[:\s#]+([A-Z0-9\-]{5,20})',
                    r'Product Code[:\s#]+([A-Z0-9\-]{5,20})',
                    r'Item[:\s#]+([A-Z0-9\-]{5,20})',
                ]
                
                for pattern in sku_patterns:
                    matches = re.findall(pattern, text_content, re.IGNORECASE)
                    for match in matches:
                        if 5 <= len(match) <= 20 and match not in all_skus:
                            all_skus.append(match)
                
                if all_skus:
                    for sku in all_skus[:5]:  # Limit to 5
                        products.append({
                            "name": product_info["name"] or f"Product {sku}",
                            "sku": sku,
                            "description": "",
                            "image_url": "",
                            "price": ""
                        })
                else:
                    # Last resort: use URL SKU or generate fallback
                    fallback_sku = url_sku or "SKU-001"
                    products.append({
                        "name": product_info["name"] or "Sample Product",
                        "sku": fallback_sku,
                        "description": "",
                        "image_url": "",
                        "price": ""
                    })
            
            return {
                "brand_name": brand_name,
                "category": "General",
                "products": products
            }
        except Exception as e:
            print(f"Fallback scraping error: {e}")
            # Even if scraping fails, try to extract from URL
            url_sku = self._extract_sku_from_url(url)
            
            return {
                "brand_name": "Unknown",
                "category": "General",
                "products": [{"name": "Sample Product", "sku": url_sku or "SKU-001", "description": "", "image_url": "", "price": ""}]
            }
    
    def get_skus(self, url: str) -> List[str]:
        """
        Extract just the SKUs from a website
        
        Args:
            url: The website URL
            
        Returns:
            List of SKU strings
        """
        data = self.scrape_website(url)
        skus = [product.get('sku', '') for product in data.get('products', [])]
        return [sku for sku in skus if sku]

