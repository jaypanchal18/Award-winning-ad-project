"""
Reference Image Finder
Finds award-winning reference images based on brand category
Generic implementation that works for any product/website
"""
import requests
from typing import List, Dict, Optional
import json
from io import BytesIO
from PIL import Image
from config import Config
import urllib.parse
import re
try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None

class ReferenceImageFinder:
    def __init__(self):
        # Track quota status to prevent unnecessary API calls
        self._quota_exceeded = False
        # Award-winning ad databases and image sources
        self.sources = {
            'fashion': [
                'https://www.canneslions.com',
                'https://www.adforum.com',
                'https://www.dandad.org'
            ],
            'technology': [
                'https://www.canneslions.com',
                'https://www.clioawards.com'
            ],
            'food': [
                'https://www.canneslions.com',
                'https://www.adforum.com'
            ],
            'automotive': [
                'https://www.canneslions.com',
                'https://www.clioawards.com'
            ],
            'general': [
                'https://www.canneslions.com',
                'https://www.adforum.com'
            ]
        }
        
        # NO FALLBACK STOCK PHOTOS - Only use actual award-winning ad images
        # We will ONLY use images from prestigious award databases
        # If no award-winning ads are found, we return empty (no stock photos)
        self.reference_image_urls = {
            # Removed all Unsplash/Pexels/Pixabay fallbacks
            # Only award-winning ad databases will be used
        }
        
        # Prestigious ad award databases (from https://adsofbrands.net/en/news/the-most-prestigious-ad-awards/7068)
        self.award_databases = {
            'cannes_lions': {
                'name': 'Cannes Lions Awards',
                'site': 'canneslions.com',
                'description': 'The most prestigious international advertising festival'
            },
            'clio': {
                'name': 'Clio Awards',
                'site': 'clioawards.com',
                'description': 'High standards for advertising excellence, includes "Ads of the World" catalogue'
            },
            'dandad': {
                'name': 'D&AD Awards',
                'site': 'dandad.org',
                'description': 'Excellence in design and advertising'
            },
            'cresta': {
                'name': 'Cresta International Advertising Awards',
                'site': 'crestaawards.com',
                'description': 'Celebrates various forms of advertising'
            },
            'one_show': {
                'name': 'The One Show',
                'site': 'oneclub.org',
                'description': 'Creative award show for creatives'
            },
            'effie': {
                'name': 'Effie Awards',
                'site': 'effie.org',
                'description': 'Marketing effectiveness awards'
            },
            'shorty': {
                'name': 'Shorty Awards',
                'site': 'shortyawards.com',
                'description': 'Social media and digital advertising awards'
            },
            'adsofbrands': {
                'name': 'Ads of Brands',
                'site': 'adsofbrands.net',
                'description': 'Catalogue of award-winning ads'
            }
        }
        
        # Award-winning search terms - generic, works for any product
        self.award_keywords = [
            'award winning',
            'Cannes Lions',
            'D&AD',
            'Clio Awards',
            'advertising campaign',
            'creative ad'
        ]
    
    def find_reference_images(self, category: str, brand_name: str = "", product_name: str = "") -> List[Dict]:
        """
        Find award-winning reference images for a given category
        Generic implementation - works for any product/website
        
        Args:
            category: Brand category (e.g., 'fashion', 'technology', 'food', 'general')
            brand_name: Optional brand name for more specific search
            product_name: Optional product name to better match category
            
        Returns:
            List of reference image dictionaries with URLs, image data, and descriptions
        """
        category = category.lower()
        
        # Get curated reference descriptions based on category
        references = self._get_category_references(category)
        
        # Try to find actual award-winning ad images using image search
        print(f"🔍 Searching for award-winning ad images for category: {category}")
        award_image_urls, detected_product_type = self._search_award_winning_images(category, product_name)
        
        # Store detected_product_type for later validation
        self._last_detected_product_type = detected_product_type
        
        # ONLY use award-winning ad images from prestigious databases
        # NO fallback to stock photos (Unsplash, Pexels, etc.)
        if award_image_urls:
            print(f"✅ Found {len(award_image_urls)} award-winning ad images from prestigious award databases")
            # Validate that all URLs are from award databases (not stock photo sites)
            validated_urls = []
            award_domain_keywords = ['cannes', 'clio', 'dandad', 'cresta', 'oneclub', 'effie', 'shortyawards', 'adsofbrands', 'adforum', 'adweek', 'adage']
            for url in award_image_urls:
                url_lower = url.lower()
                # Reject stock photo sites
                if any(stock_site in url_lower for stock_site in ['unsplash', 'pexels', 'pixabay', 'shutterstock', 'getty', 'istock']):
                    print(f"   ⏭️  Rejecting stock photo: {url[:80]}...")
                    continue
                # Only accept award database sites
                if any(award_keyword in url_lower for award_keyword in award_domain_keywords):
                    validated_urls.append(url)
                    print(f"   ✅ Validated award database image: {url[:80]}...")
                else:
                    print(f"   ⏭️  Rejecting non-award-database image: {url[:80]}...")
            
            if validated_urls:
                image_urls = validated_urls
            else:
                print("⚠️  No valid award-winning images found (all were filtered out)")
                image_urls = []
        else:
            print("⚠️  No award-winning images found from award databases")
            print("   Will NOT use stock photos - only award-winning ad databases are acceptable")
            image_urls = []
        
        # Download and attach image data to references
        # Only use images from award-winning ad databases
        # Keep searching until we find a valid reference image
        valid_references = []
        max_attempts = 20  # Try up to 20 images before giving up
        attempts = 0
        all_tried_urls = set()  # Track URLs we've already tried
        
        # Keep looping until we find a valid image or exhaust attempts
        while len(valid_references) == 0 and attempts < max_attempts:
            # If we've exhausted current image_urls, search for more
            if attempts >= len(image_urls):
                print(f"   🔄 Exhausted current images ({len(image_urls)}), searching for more award-winning ads...")
                more_urls, _ = self._search_award_winning_images(category, product_name)
                if more_urls:
                    # Add new URLs that we haven't tried yet
                    for new_url in more_urls:
                        if new_url not in all_tried_urls and new_url not in image_urls:
                            image_urls.append(new_url)
                            print(f"   ➕ Added more award database image: {new_url[:60]}...")
                else:
                    print(f"   ⚠️  No more award-winning images found")
                    break
            
            # Try next image
            if attempts < len(image_urls):
                image_url = image_urls[attempts]
                attempts += 1
                all_tried_urls.add(image_url)
                
                # Use first reference from category references
                reference = references[0] if references else {
                    "description": "Award-winning advertisement",
                    "style": "Professional, compelling",
                    "elements": ["Professional quality", "Engaging composition"]
                }
                # Final validation - ensure it's from an award database
                award_domain_keywords = ['cannes', 'clio', 'dandad', 'cresta', 'oneclub', 'effie', 'shortyawards', 'adsofbrands', 'adforum', 'adweek', 'adage']
                url_lower = image_url.lower()
                
                # Reject stock photo sites
                if any(stock_site in url_lower for stock_site in ['unsplash', 'pexels', 'pixabay', 'shutterstock', 'getty', 'istock']):
                    print(f"   ❌ Rejecting stock photo site: {image_url[:80]}...")
                    continue
                
                # Only accept award database sites
                if any(award_keyword in url_lower for award_keyword in award_domain_keywords):
                    try:
                        # Download image with proper headers for CDN sites
                        headers = {
                            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
                            'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                            'Accept-Language': 'en-US,en;q=0.9',
                            'Referer': 'https://www.adforum.com/' if 'adforum' in url_lower else 'https://www.dandad.org/'
                        }
                        
                        response = requests.get(image_url, timeout=15, headers=headers, allow_redirects=True)
                        
                        if response.status_code == 200:
                            # Verify it's actually an image
                            content_type = response.headers.get('Content-Type', '').lower()
                            if 'image' in content_type or len(response.content) > 1000:  # Assume it's an image if > 1KB
                                try:
                                    downloaded_image = Image.open(BytesIO(response.content))
                                    
                                    # CRITICAL: Validate image content matches product category using Gemini Vision
                                    # Use detected_product_type from search results
                                    detected_type = getattr(self, '_last_detected_product_type', None)
                                    if detected_type:
                                        is_valid = self._validate_image_content(downloaded_image, detected_type, product_name)
                                        if not is_valid:
                                            print(f"   ❌ Image content doesn't match product category ({detected_type}). Trying next image...")
                                            continue  # Continue to next image in while loop
                                    
                                    # If we get here, image is valid!
                                    reference['image_url'] = image_url
                                    reference['image_data'] = response.content
                                    reference['image_pil'] = downloaded_image
                                    print(f"✅ Downloaded and validated award-winning reference image: {image_url[:80]}...")
                                    valid_references.append(reference)
                                    break  # Found valid image, exit while loop
                                except Exception as img_error:
                                    print(f"⚠️  Could not process image: {img_error}")
                            else:
                                print(f"⚠️  Response is not an image (Content-Type: {content_type}): {image_url[:80]}...")
                        elif response.status_code == 400 or response.status_code == 403:
                            # AdForum CDN might require different access method or be protected
                            # Try multiple fallback strategies
                            if 'adforum-media' in url_lower or 'maydream.com' in url_lower:
                                print(f"   ⚠️  AdForum CDN image blocked (status {response.status_code})")
                                print(f"   🔄 Trying alternative access methods...")
                                
                                # Strategy 1: Try accessing through AdForum page
                                # Extract ad ID from URL (e.g., 34725821 from ad_34725821_...)
                                import re
                                ad_id_match = re.search(r'ad_(\d+)_', url_lower)
                                if ad_id_match:
                                    ad_id = ad_id_match.group(1)
                                    # Try AdForum page URL to get the image
                                    adforum_page_url = f"https://www.adforum.com/creative-work/ad/{ad_id}"
                                    try:
                                        # Try to get image from the page
                                        page_response = requests.get(adforum_page_url, timeout=15, headers=headers, allow_redirects=True)
                                        if page_response.status_code == 200 and BeautifulSoup:
                                            # Look for image URLs in the page
                                            soup = BeautifulSoup(page_response.content, 'html.parser')
                                            # Try to find image in various ways
                                            img_tags = soup.find_all('img')
                                            for img in img_tags:
                                                img_src = img.get('src', '') or img.get('data-src', '')
                                                if ad_id in img_src and ('jpg' in img_src or 'png' in img_src or 'webp' in img_src):
                                                    if img_src.startswith('http'):
                                                        img_response = requests.get(img_src, timeout=15, headers=headers, allow_redirects=True)
                                                        if img_response.status_code == 200:
                                                            reference['image_url'] = img_src
                                                            reference['image_data'] = img_response.content
                                                            reference['image_pil'] = Image.open(BytesIO(img_response.content))
                                                            print(f"✅ Downloaded award-winning reference image (from AdForum page): {img_src[:80]}...")
                                                            valid_references.append(reference)
                                                            break
                                    except Exception as page_error:
                                        print(f"⚠️  Could not access AdForum page: {page_error}")
                                
                                # Also try alternative CDN URL formats
                                alt_urls = [
                                    image_url.replace('cdn.maydream.com', 'www.adforum.com'),
                                    image_url.replace('_tn.', '.').replace('_tn', ''),
                                    image_url.replace('.jpg', '_large.jpg'),
                                    image_url.replace('.jpg', '_full.jpg')
                                ]
                                
                                for alt_url in alt_urls:
                                    if alt_url != image_url:
                                        try:
                                            alt_response = requests.get(alt_url, timeout=15, headers=headers, allow_redirects=True)
                                            if alt_response.status_code == 200:
                                                content_type = alt_response.headers.get('Content-Type', '').lower()
                                                if 'image' in content_type or len(alt_response.content) > 1000:
                                                    reference['image_url'] = alt_url
                                                    reference['image_data'] = alt_response.content
                                                    reference['image_pil'] = Image.open(BytesIO(alt_response.content))
                                                    print(f"✅ Downloaded award-winning reference image (alternative URL): {alt_url[:80]}...")
                                                    valid_references.append(reference)
                                                    break
                                        except:
                                            continue
                                
                                if not any(ref.get('image_url') == image_url or ref.get('image_url') in [alt for alt in alt_urls] for ref in valid_references):
                                    print(f"   ⚠️  AdForum CDN image not accessible (tried all alternatives)")
                                    print(f"   💡 Note: AdForum CDN may require authentication. Skipping this image.")
                                    # Don't add to valid_references - continue to next image
                                    continue
                            else:
                                print(f"⚠️  Could not download image (status {response.status_code}): {image_url[:80]}...")
                                # For non-AdForum images, also skip if 400/403
                                if response.status_code in [400, 403]:
                                    print(f"   💡 Image may be protected. Skipping...")
                                    continue
                        else:
                            print(f"⚠️  Could not download image (status {response.status_code}): {image_url[:80]}...")
                    except Exception as e:
                        print(f"⚠️  Could not download reference image {image_url[:80]}...: {e}")
                else:
                    print(f"   ❌ Rejecting non-award-database URL: {image_url[:80]}...")
            else:
                # No image URL available
                if valid_references:
                    # Only add reference if we have at least one valid image
                    pass
                else:
                    reference['image_url'] = None
                    reference['image_data'] = None
        
        if valid_references:
            return valid_references
        else:
            print("⚠️  No valid award-winning reference images found")
            print("   Returning empty references - will not use stock photos")
            return []
    
    def _search_award_winning_images(self, category: str, product_name: str = "") -> tuple[List[str], Optional[str]]:
        """
        Search for actual award-winning ad images from prestigious award databases
        Based on: https://adsofbrands.net/en/news/the-most-prestigious-ad-awards/7068
        
        Searches these prestigious award databases:
        - Cannes Lions Awards (canneslions.com)
        - Clio Awards (clioawards.com) - includes "Ads of the World" catalogue
        - D&AD Awards (dandad.org)
        - Cresta International Advertising Awards (crestaawards.com)
        - The One Show (oneclub.org)
        
        Returns:
            Tuple of (image_urls list, detected_product_type)
        """
        # Check if quota was exceeded in previous call (class-level flag)
        if hasattr(self, '_quota_exceeded') and self._quota_exceeded:
            print(f"   ⚠️  Google Custom Search API quota exceeded. Skipping search.")
            return [], None
        - Effie Awards (effie.org)
        - Shorty Awards (shortyawards.com)
        - Ads of Brands (adsofbrands.net)
        
        Generic implementation - works for any product category
        
        Args:
            category: Product category
            product_name: Product name (optional, for more specific search)
            
        Returns:
            List of image URLs from award-winning ads
        """
        if not Config.GOOGLE_CUSTOM_SEARCH_API_KEY or not Config.GOOGLE_CUSTOM_SEARCH_ENGINE_ID:
            print("⚠️  Google Custom Search API not configured. Add GOOGLE_CUSTOM_SEARCH_API_KEY and GOOGLE_CUSTOM_SEARCH_ENGINE_ID to .env")
            return []
        
        try:
            # Build generic search query - works for any product
            search_terms = []
            
            # Add category-specific terms
            if category and category != 'general':
                search_terms.append(category)
            
            # Add product-specific terms if available
            if product_name:
                # Extract key product words (first 2-3 words)
                product_words = product_name.split()[:3]
                search_terms.extend(product_words)
            
            # Add award-winning keywords
            search_terms.extend(['award', 'winning', 'advertisement'])
            
            # Build query - focus on award-winning product advertisements
            # Generic approach: works for any product category
            query_parts = []
            
            # Add category-specific terms for better matching with award databases
            category_keywords = {
                'fashion': ['fashion', 'apparel', 'clothing', 'style', 'fashion brand'],
                'technology': ['technology', 'tech', 'electronics', 'gadget', 'tech product'],
                'food': ['food', 'culinary', 'restaurant', 'dining', 'food brand'],
                'automotive': ['automotive', 'car', 'vehicle', 'automobile', 'motorcycle', 'motorbike', 'bike', 'motorcycle brand'],
                'general': ['product', 'household', 'consumer', 'cleaning', 'home']
            }
            
            # Detect product type from product name for more specific matching
            # Order matters - more specific matches first to avoid false positives
            # Use word boundaries to avoid substring matches (e.g., "ev" in "Crevice")
            product_type_keywords = {
                'cleaning': ['cleaning', 'brush', 'cleaner', 'supplies', 'scrub', 'sponge', 'wipe'],
                'motorcycle': ['motorcycle', 'motorbike', 'bike', 'scooter'],
                'car': ['car', 'sedan', 'suv', 'hatchback', 'automobile'],
                'ev': ['electric vehicle', 'tesla', 'electric car', 'ev charging'],  # Removed standalone 'ev' to avoid false matches
                'fashion': ['shirt', 'dress', 'shoes', 'apparel', 'clothing', 'garment']
            }
            
            # Add category-specific keywords if available (helps match relevant award-winning ads)
            if category and category in category_keywords:
                query_parts.extend(category_keywords[category][:2])
            
            # Initialize exclude_terms BEFORE product type detection
            # Exclude irrelevant content - generic exclusions that work for any product
            exclude_terms = ['sculpture', 'carving', 'figure', 'art', 'statue', 'wooden', 'ceramic', 'antique', 'painting', 'drawing', 'illustration', 'wedding', 'theknot']
            
            # Detect specific product type from product name for better matching
            # Use word boundary matching to avoid false positives (e.g., "ev" in "Crevice")
            detected_product_type = None
            if product_name:
                import re
                product_lower = product_name.lower()
                # Split into words for more accurate matching
                product_words = set(re.findall(r'\b\w+\b', product_lower))
                
                # Check each product type in priority order (most specific first)
                for ptype, keywords in product_type_keywords.items():
                    # Check for whole word matches or multi-word phrases
                    matched = False
                    for kw in keywords:
                        kw_lower = kw.lower()
                        # For multi-word keywords, check if all words are present
                        if ' ' in kw_lower:
                            kw_words = set(kw_lower.split())
                            if kw_words.issubset(product_words):
                                matched = True
                                break
                        # For single words, check if it's a whole word (not substring)
                        elif kw_lower in product_words:
                            matched = True
                            break
                    
                    if matched:
                        detected_product_type = ptype
                        print(f"   🔍 Detected product type: {ptype} (matched keywords in product name)")
                        break
            
            # Add product-specific terms if available (helps find similar product ads)
            if product_name:
                # Extract key product words (first 2-3 words)
                product_words = product_name.split()[:3]
                # Filter out generic words
                filtered_words = [w for w in product_words if w.lower() not in ['the', 'a', 'an', 'for', 'with', 'set', 'kit', 'booking', 'ex-showroom', 'dp']]
                # Prioritize product type keywords
                if detected_product_type and detected_product_type in product_type_keywords:
                    # Add product type keywords to query
                    type_keywords = product_type_keywords[detected_product_type][:2]
                    query_parts.extend(type_keywords)
                query_parts.extend(filtered_words[:2])
            
            # Exclude irrelevant product types if we detected a specific type
            # Generic logic-based exclusions - works for any product
            if detected_product_type == 'motorcycle':
                # For motorcycles, exclude unrelated vehicle types
                exclude_terms.extend(['electric vehicle', 'ev charging', 'charging station', 'electric car', 'car ad'])
            elif detected_product_type == 'ev':
                # For EVs, exclude other vehicle types
                exclude_terms.extend(['motorcycle', 'motorbike', 'bike', 'scooter'])
            elif detected_product_type == 'cleaning':
                # For cleaning products, exclude vehicle/automotive content
                exclude_terms.extend(['motorcycle', 'car', 'vehicle', 'automotive', 'electric vehicle'])
            elif detected_product_type == 'car':
                # For cars, exclude motorcycles and EVs
                exclude_terms.extend(['motorcycle', 'motorbike', 'bike', 'ev charging'])
            
            # Add award-winning advertisement keywords
            query_parts.extend(['award', 'winning', 'advertisement'])
            
            # Build final query - target actual award-winning ad databases
            query = ' '.join(query_parts)
            
            # Target award-winning ad sources specifically
            award_sources = [
                'site:canneslions.com',
                'site:adforum.com', 
                'site:dandad.org',
                'site:clioawards.com',
                'site:adweek.com',
                'site:adage.com'
            ]
            
            # Try searching within award databases first
            query_with_sources = f"{query} ({' OR '.join(award_sources[:3])})"
            query = f"{query} (advertising campaign OR product photography OR commercial photography)"
            
            # Add exclusions (exclude_terms was initialized earlier and may have been extended based on product type)
            query = f"{query} {' '.join(['-' + term for term in exclude_terms])}"
            
            # If category is general and we have product name, try a simpler search
            if category == 'general' and product_name:
                # Try a simpler query focused on product category
                simple_query = f"{category} product advertisement award winning"
                print(f"   Also trying simpler query: {simple_query}")
            
            print(f"   Searching: {query}")
            
            # Google Custom Search API
            search_url = "https://www.googleapis.com/customsearch/v1"
            
            # Try multiple search strategies to find award-winning ads
            # Strategy 1: Search each award database individually with simpler queries
            # Prioritize award databases that are more accessible (CDN issues with AdForum)
            award_sites = [
                ('canneslions.com', 'Cannes Lions'),  # High priority - usually accessible
                ('clioawards.com', 'Clio Awards'),     # High priority - usually accessible
                ('dandad.org', 'D&AD'),               # High priority - usually accessible
                ('adweek.com', 'AdWeek'),             # Medium priority
                ('adage.com', 'AdAge'),               # Medium priority
                ('crestaawards.com', 'Cresta'),       # Medium priority
                ('oneclub.org', 'One Show'),          # Medium priority
                ('adsofbrands.net', 'Ads of Brands'), # Medium priority
                ('adforum.com', 'AdForum')             # Lower priority - CDN access issues
            ]
            
            # Build simpler queries for award database search
            # Use product type keywords instead of full product name
            # IMPORTANT: Must be category-relevant, not generic
            simple_award_queries = []
            
            # Query 1: Product type + award winning (MOST SPECIFIC - prioritize this)
            if detected_product_type:
                type_keywords = product_type_keywords.get(detected_product_type, [])
                if type_keywords:
                    # Use multiple keywords for better matching
                    for kw in type_keywords[:2]:
                        simple_award_queries.append(f"{kw} award winning advertisement")
                        simple_award_queries.append(f"{kw} advertising campaign award")
            
            # Query 2: Category + award winning (if category is specific)
            if category and category != 'general':
                # Map category to search terms
                category_search_terms = {
                    'automotive': ['automotive', 'car', 'vehicle', 'motorcycle', 'automobile'],
                    'fashion': ['fashion', 'apparel', 'clothing'],
                    'food': ['food', 'culinary', 'restaurant'],
                    'technology': ['technology', 'tech', 'electronics']
                }
                if category in category_search_terms:
                    for term in category_search_terms[category][:2]:
                        simple_award_queries.append(f"{term} award winning advertisement")
            
            # Query 3: Generic award winning ad (ONLY if no specific type/category found)
            # This should be last priority to avoid irrelevant results
            if not detected_product_type and category == 'general':
                simple_award_queries.append("award winning advertisement")
            
            # Try searching each award database individually
            award_image_urls_found = []
            print(f"   🏆 Searching prestigious award databases individually...")
            
            # Limit queries to reduce API calls - only try top 2 queries per site
            limited_queries = simple_award_queries[:2] if len(simple_award_queries) > 2 else simple_award_queries
            # Limit sites to top 4 to reduce API calls
            limited_sites = award_sites[:4]
            
            for site_domain, site_name in limited_sites:  # Try top 4 award databases only
                # Check quota before each site
                if hasattr(self, '_quota_exceeded') and self._quota_exceeded:
                    print(f"   ❌ Quota exceeded, stopping search")
                    break
                
                for simple_query in limited_queries:  # Try only top 2 query variations
                    award_query = f"{simple_query} site:{site_domain}"
                    try:
                        params_award = {
                            'key': Config.GOOGLE_CUSTOM_SEARCH_API_KEY,
                            'cx': Config.GOOGLE_CUSTOM_SEARCH_ENGINE_ID,
                            'q': award_query,
                            'searchType': 'image',
                            'num': 10,  # Get more results to have better chances
                            'safe': 'active',
                            'imgSize': 'large',
                            'imgType': 'photo'
                        }
                        response_award = requests.get(search_url, params=params_award, timeout=10)
                        if response_award.status_code == 200:
                            data_award = response_award.json()
                            # Check for API errors in response
                            if 'error' in data_award:
                                error_info = data_award['error']
                                error_msg = error_info.get('message', 'Unknown error')
                                print(f"      ⚠️  Google API error for {site_name}: {error_msg}")
                                # If it's a quota error, stop ALL searches immediately
                                if 'quota' in error_msg.lower() or 'quota exceeded' in error_msg.lower():
                                    print(f"      ❌ QUOTA EXCEEDED - Stopping all searches immediately")
                                    self._quota_exceeded = True  # Set flag to prevent future searches
                                    return [], detected_product_type  # Return immediately
                                # If it's a rate limit error, skip remaining queries for this site
                                if 'rate' in error_msg.lower() or 'limit' in error_msg.lower():
                                    print(f"      ⚠️  Rate limit issue, skipping {site_name}")
                                    break  # Break out of site loop
                                continue
                        elif response_award.status_code == 429:
                            print(f"      ⚠️  Rate limit exceeded for {site_name}, skipping...")
                            # Check if it's actually a quota error in the response body
                            try:
                                error_data = response_award.json()
                                if 'error' in error_data:
                                    error_msg = error_data['error'].get('message', '')
                                    if 'quota' in error_msg.lower():
                                        print(f"      ❌ QUOTA EXCEEDED - Stopping all searches immediately")
                                        self._quota_exceeded = True
                                        return [], detected_product_type
                            except:
                                pass
                            continue
                        elif response_award.status_code == 403:
                            # 403 might also be quota exceeded
                            try:
                                error_data = response_award.json()
                                if 'error' in error_data:
                                    error_msg = error_data['error'].get('message', '')
                                    if 'quota' in error_msg.lower():
                                        print(f"      ❌ QUOTA EXCEEDED - Stopping all searches immediately")
                                        self._quota_exceeded = True
                                        return [], detected_product_type
                            except:
                                pass
                            print(f"      ⚠️  Access denied (403) for {site_name}, skipping...")
                            continue
                        else:
                            # Log non-200 status codes
                            try:
                                error_data = response_award.json()
                                error_msg = error_data.get('error', {}).get('message', f'HTTP {response_award.status_code}')
                                print(f"      ⚠️  Search failed for {site_name}: {error_msg}")
                            except:
                                print(f"      ⚠️  Search failed for {site_name} with status {response_award.status_code}")
                            continue
                            if 'items' in data_award and len(data_award['items']) > 0:
                                for item in data_award['items']:
                                    # Try multiple image URL sources from the search result
                                    img_url = item.get('link', '') or item.get('image', {}).get('contextLink', '')
                                    # Also try the image object URL if available
                                    if not img_url and 'image' in item:
                                        img_url = item['image'].get('src', '') or item['image'].get('thumbnailLink', '')
                                    
                                    title = item.get('title', '').lower()
                                    snippet = item.get('snippet', '').lower()
                                    
                                    if img_url and img_url not in award_image_urls_found:
                                        # Validate it's from the award database domain
                                        url_lower = img_url.lower()
                                        domain_name = site_domain.split('.')[0]
                                        
                                        if domain_name in url_lower:
                                            # Double-check it's not a stock photo site
                                            if any(stock in url_lower for stock in ['unsplash', 'pexels', 'pixabay', 'shutterstock', 'getty', 'istock']):
                                                continue
                                            
                                            # CRITICAL: Validate category relevance
                                            # Ensure the award-winning ad is relevant to the product category
                                            is_relevant = False
                                            
                                            if detected_product_type == 'motorcycle':
                                                # Reject irrelevant categories
                                                irrelevant_keywords = ['food', 'flavour', 'taste', 'beverage', 'drink', 'culinary', 'restaurant', 'fashion', 'apparel', 'clothing', 'allup']
                                                if any(irr_kw in title or irr_kw in snippet for irr_kw in irrelevant_keywords):
                                                    print(f"      ⏭️  Skipping irrelevant category (food/beverage): {title[:50]}...")
                                                    continue
                                                # Must have motorcycle/automotive keywords
                                                relevant_keywords = ['motorcycle', 'motorbike', 'bike', 'automotive', 'vehicle', 'car', 'scooter']
                                                if any(rel_kw in title or rel_kw in snippet for rel_kw in relevant_keywords):
                                                    is_relevant = True
                                                else:
                                                    print(f"      ⏭️  No motorcycle keywords found: {title[:50]}...")
                                                    continue
                                            elif detected_product_type == 'cleaning':
                                                # For cleaning products, reject vehicle/food/fashion
                                                irrelevant_keywords = ['motorcycle', 'car', 'vehicle', 'food', 'fashion', 'apparel']
                                                if any(irr_kw in title or irr_kw in snippet for irr_kw in irrelevant_keywords):
                                                    print(f"      ⏭️  Skipping irrelevant category: {title[:50]}...")
                                                    continue
                                                relevant_keywords = ['cleaning', 'clean', 'brush', 'supplies', 'household']
                                                if any(rel_kw in title or rel_kw in snippet for rel_kw in relevant_keywords):
                                                    is_relevant = True
                                            elif detected_product_type == 'car':
                                                # For cars, reject motorcycles/food/fashion
                                                irrelevant_keywords = ['motorcycle', 'motorbike', 'bike', 'food', 'fashion']
                                                if any(irr_kw in title or irr_kw in snippet for irr_kw in irrelevant_keywords):
                                                    print(f"      ⏭️  Skipping irrelevant category: {title[:50]}...")
                                                    continue
                                                relevant_keywords = ['car', 'automotive', 'vehicle', 'automobile']
                                                if any(rel_kw in title or rel_kw in snippet for rel_kw in relevant_keywords):
                                                    is_relevant = True
                                            elif detected_product_type == 'food':
                                                # For food, reject vehicles/fashion
                                                irrelevant_keywords = ['motorcycle', 'car', 'vehicle', 'fashion']
                                                if any(irr_kw in title or irr_kw in snippet for irr_kw in irrelevant_keywords):
                                                    print(f"      ⏭️  Skipping irrelevant category: {title[:50]}...")
                                                    continue
                                                relevant_keywords = ['food', 'culinary', 'restaurant', 'taste', 'flavour']
                                                if any(rel_kw in title or rel_kw in snippet for rel_kw in relevant_keywords):
                                                    is_relevant = True
                                            else:
                                                # For unknown types, be more lenient but still check
                                                is_relevant = True
                                            
                                            if is_relevant:
                                                # For AdForum CDN, try to get full-size image instead of thumbnail
                                                if 'adforum-media' in url_lower and '_tn' in url_lower:
                                                    # Try to get full-size by removing thumbnail markers
                                                    full_size_url = img_url.replace('_tn.', '.').replace('_tn', '')
                                                    # Keep original as fallback
                                                    award_image_urls_found.append(full_size_url)
                                                    print(f"      ✅ Found relevant ad from {site_name}: {title[:50]}...")
                                                    print(f"         Using full-size URL instead of thumbnail")
                                                else:
                                                    award_image_urls_found.append(img_url)
                                                    print(f"      ✅ Found relevant ad from {site_name}: {title[:50]}...")
                                                if len(award_image_urls_found) >= 3:
                                                    break
                        if len(award_image_urls_found) >= 3:
                            break
                    except Exception as e:
                        # Log the error but continue trying other queries
                        if "rateLimitExceeded" in str(e) or "429" in str(e):
                            print(f"      ⚠️  Rate limit exceeded for {site_name}, skipping...")
                        elif "quotaExceeded" in str(e) or "403" in str(e):
                            print(f"      ⚠️  Quota exceeded for {site_name}, skipping...")
                        # Don't print every exception to avoid spam, but log important ones
                        continue
                if len(award_image_urls_found) >= 3:
                    break
            
            # If we found award database images, use them
            if award_image_urls_found:
                print(f"   ✅ Found {len(award_image_urls_found)} images from award databases")
                # Remove duplicates while preserving order
                seen = set()
                unique_urls = []
                for url in award_image_urls_found:
                    if url not in seen:
                        seen.add(url)
                        unique_urls.append(url)
                # Return early with award database images and detected product type
                return unique_urls[:3], detected_product_type
            
            # Strategy 2: Try combined search with all award sites
            print(f"   🔄 Trying combined award database search...")
            all_award_sites = ' OR '.join([f'site:{site}' for site, _ in award_sites[:6]])
            award_query = f"award winning advertisement ({all_award_sites})"
            params_award = {
                'key': Config.GOOGLE_CUSTOM_SEARCH_API_KEY,
                'cx': Config.GOOGLE_CUSTOM_SEARCH_ENGINE_ID,
                'q': award_query,
                'searchType': 'image',
                'num': 5,
                'safe': 'active',
                'imgSize': 'large',
                'imgType': 'photo'
            }
            response_award = requests.get(search_url, params=params_award, timeout=10)
            
            # Process combined award database search results
            data = None
            response = None
            
            if response_award.status_code == 200:
                data_award = response_award.json()
                if 'items' in data_award and len(data_award['items']) > 0:
                    print(f"   ✅ Found {len(data_award['items'])} results from combined award database search")
                    response = response_award
                    data = data_award
                else:
                    print(f"   ⚠️  No results from award databases")
                    print(f"   ⚠️  Will NOT search general web - only award databases are acceptable")
                    return [], detected_product_type  # Return empty - no fallback to general search
            else:
                # Log the actual error
                try:
                    error_data = response_award.json() if hasattr(response_award, 'json') else {}
                    error_msg = error_data.get('error', {}).get('message', f'HTTP {response_award.status_code}')
                    print(f"   ⚠️  Award database search failed: {error_msg}")
                except:
                    print(f"   ⚠️  Award database search failed with status {response_award.status_code}")
                print(f"   ⚠️  Will NOT search general web - only award databases are acceptable")
                return [], detected_product_type  # Return empty - no fallback to general search
            
            if response and response.status_code == 200 and data:
                image_urls = []
                
                # Debug: Check what we got
                if 'items' not in data:
                    print(f"   ⚠️  No 'items' in API response. Response keys: {list(data.keys())}")
                    if 'error' in data:
                        print(f"   API Error: {data['error']}")
                    return [], detected_product_type
                
                print(f"   📊 Found {len(data['items'])} search results, filtering...")
                
                # Generic keywords to filter out irrelevant images - works for any product
                exclude_keywords = [
                    'sculpture', 'carving', 'figure', 'art', 'statue', 'wooden', 'ceramic', 
                    'antique', 'kwakiutl', 'hamatsa', 'dancer', 'painting', 'drawing', 
                    'illustration', 'museum', 'gallery', 'artwork', 'handmade', 'craft'
                ]
                
                # Add product-type-specific exclusions (generic, logic-based)
                if detected_product_type == 'motorcycle':
                    exclude_keywords.extend(['electric vehicle', 'ev charging', 'charging station', 'electric car'])
                elif detected_product_type == 'ev':
                    exclude_keywords.extend(['motorcycle', 'motorbike', 'bike', 'scooter'])
                elif detected_product_type == 'cleaning':
                    exclude_keywords.extend(['motorcycle', 'car', 'vehicle', 'automotive', 'electric vehicle'])
                elif detected_product_type == 'car':
                    exclude_keywords.extend(['motorcycle', 'motorbike', 'bike', 'ev charging'])
                
                # Keywords that indicate award-winning ads (positive signals)
                award_keywords = [
                    'advertisement', 'ad campaign', 'commercial', 'product photography',
                    'advertising', 'marketing', 'brand', 'campaign', 'award', 'winning',
                    'cannes', 'clio', 'dandad', 'adforum', 'lions', 'creative', 'award-winning'
                ]
                
                # Prestigious award-winning ad database domains (highest priority)
                # Based on: https://adsofbrands.net/en/news/the-most-prestigious-ad-awards/7068
                award_domains = [
                    'canneslions.com',      # Cannes Lions Awards
                    'clioawards.com',      # Clio Awards (includes "Ads of the World")
                    'dandad.org',          # D&AD Awards
                    'crestaawards.com',    # Cresta International Advertising Awards
                    'oneclub.org',         # The One Show
                    'effie.org',           # Effie Awards
                    'shortyawards.com',    # Shorty Awards
                    'adsofbrands.net',     # Ads of Brands
                    'adforum.com',         # AdForum (backup)
                    'adweek.com',          # AdWeek (backup)
                    'adage.com'           # AdAge (backup)
                ]
                
                for item in data['items']:
                    image_url = item.get('link', '')
                    title = item.get('title', '').lower()
                    snippet = item.get('snippet', '').lower()
                    display_link = item.get('displayLink', '').lower()
                    
                    print(f"   🔍 Checking: {title[:60]}...")
                    
                    # Filter out irrelevant results
                    if any(keyword in title or keyword in snippet for keyword in exclude_keywords):
                        print(f"   ⏭️  Skipping irrelevant result: {title[:50]}...")
                        continue
                    
                    # Check if from award-winning ad domain (highest priority)
                    is_from_award_domain = any(domain in display_link or domain in image_url.lower() for domain in award_domains)
                    
                    # Prefer results that mention award-winning or advertising terms
                    has_award_keyword = any(keyword in title or keyword in snippet for keyword in award_keywords)
                    
                    # Filter out non-advertising content (wedding sites, etc.)
                    exclude_domains = ['theknot.com', 'wedding', 'pinterest', 'etsy', 'amazon.com']
                    is_excluded_domain = any(exclude in display_link or exclude in image_url.lower() for exclude in exclude_domains)
                    
                    if is_excluded_domain:
                        print(f"   ⏭️  Skipping non-advertising domain: {display_link[:50]}...")
                        continue
                    
                    # Additional filtering based on detected product type (generic logic)
                    if detected_product_type == 'motorcycle':
                        # For motorcycles, skip unrelated vehicle types
                        if any(kw in title or kw in snippet or kw in image_url.lower() for kw in ['ev charging', 'electric vehicle', 'charging station', 'electric car']):
                            print(f"   ⏭️  Skipping irrelevant vehicle content for motorcycle: {title[:50]}...")
                            continue
                    elif detected_product_type == 'ev':
                        # For EVs, skip other vehicle types
                        if any(kw in title or kw in snippet for kw in ['motorcycle', 'motorbike', 'bike', 'scooter']):
                            print(f"   ⏭️  Skipping irrelevant vehicle content for EV: {title[:50]}...")
                            continue
                    elif detected_product_type == 'cleaning':
                        # For cleaning products, skip vehicle/automotive content
                        if any(kw in title or kw in snippet for kw in ['motorcycle', 'car', 'vehicle', 'automotive', 'electric vehicle']):
                            print(f"   ⏭️  Skipping irrelevant vehicle content for cleaning product: {title[:50]}...")
                            continue
                    elif detected_product_type == 'car':
                        # For cars, skip other vehicle types
                        if any(kw in title or kw in snippet for kw in ['motorcycle', 'motorbike', 'bike', 'ev charging']):
                            print(f"   ⏭️  Skipping irrelevant vehicle content for car: {title[:50]}...")
                            continue
                    
                    # Prioritize award database results
                    if is_from_award_domain:
                        print(f"   🏆 Found award database reference: {title[:50]}...")
                    elif has_award_keyword:
                        print(f"   ✅ Found award-winning ad reference: {title[:50]}...")
                    
                    if image_url and image_url.startswith(('http://', 'https://')):
                        # Validate it's an image (check URL pattern, not just extension)
                        # Many image URLs don't have extensions but are still valid
                        is_valid_image = (
                            any(image_url.lower().endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.webp', '.gif']) or
                            'image' in image_url.lower() or
                            # ONLY accept images from award-winning ad databases
                            # NO stock photo sites (Unsplash, Pexels, Pixabay)
                            any(domain in image_url.lower() for domain in [
                                'adforum', 'cannes', 'dandad', 'clio', 'adweek', 'adage', 
                                'campaign', 'creative', 'advertising', 'cresta', 'oneclub', 
                                'effie', 'shortyawards', 'adsofbrands'
                            ])
                        )
                        
                        if is_valid_image:
                            # Prioritize award database results
                            if is_from_award_domain:
                                image_urls.insert(0, image_url)  # Add to front
                                print(f"   🏆 Found award database image: {image_url[:80]}...")
                            else:
                                image_urls.append(image_url)
                                print(f"   ✅ Found award-winning ad image: {image_url[:80]}...")
                            if len(image_urls) >= 3:
                                break  # Stop after finding 3 good results
                
                if not image_urls:
                    print(f"   ⚠️  All {len(data['items'])} results were filtered out as irrelevant")
                    # Try a simpler fallback search
                    if category == 'general':
                        print(f"   🔄 Trying fallback search with simpler query...")
                        fallback_query = "household product advertisement award winning professional photography"
                        params['q'] = fallback_query
                        fallback_response = requests.get(search_url, params=params, timeout=10)
                        if fallback_response.status_code == 200:
                            fallback_data = fallback_response.json()
                            if 'items' in fallback_data:
                                for item in fallback_data['items'][:2]:  # Just get 2 from fallback
                                    image_url = item.get('link', '')
                                    title = item.get('title', '').lower()
                                    # Less strict filtering for fallback
                                    if not any(kw in title for kw in ['sculpture', 'carving', 'kwakiutl', 'hamatsa']):
                                        if image_url and image_url.startswith(('http://', 'https://')):
                                            image_urls.append(image_url)
                                            print(f"   ✅ Found fallback image: {image_url[:80]}...")
                                            if len(image_urls) >= 2:
                                                break
                
                return image_urls[:3], detected_product_type  # Return top 3
            else:
                error_text = response.text[:200] if hasattr(response, 'text') else 'No error details'
                print(f"   ⚠️  Image search API returned {response.status_code}: {error_text}")
                return [], detected_product_type
                
        except Exception as e:
            print(f"   ⚠️  Error searching for award-winning images: {e}")
            return [], None
    
    def _get_search_terms(self, category: str, brand_name: str) -> List[str]:
        """Generate search terms based on category"""
        base_terms = {
            'fashion': ['award winning fashion ad', 'luxury fashion campaign', 'fashion photography award'],
            'technology': ['tech ad award', 'innovative tech campaign', 'technology advertising'],
            'food': ['food photography award', 'culinary ad campaign', 'restaurant advertising'],
            'automotive': ['car ad award', 'automotive campaign', 'luxury car advertising'],
            'general': ['award winning advertisement', 'creative ad campaign', 'best advertising']
        }
        
        terms = base_terms.get(category, base_terms['general'])
        if brand_name:
            terms.append(f"{brand_name} advertising")
        
        return terms
    
    def _get_category_references(self, category: str) -> List[Dict]:
        """
        Return curated reference image descriptions
        In production, this would fetch actual images from award databases
        """
        references = {
            'fashion': [
                {
                    "description": "Luxury fashion campaign with minimalist aesthetic, high-end product photography, elegant typography",
                    "style": "Minimalist, elegant, high-end",
                    "elements": ["Clean backgrounds", "Professional lighting", "Sophisticated color palette"]
                },
                {
                    "description": "Award-winning fashion ad featuring dynamic composition, bold colors, creative styling",
                    "style": "Bold, creative, dynamic",
                    "elements": ["Vibrant colors", "Unique angles", "Artistic composition"]
                }
            ],
            'technology': [
                {
                    "description": "Innovative tech ad with futuristic design, sleek product showcase, modern aesthetics",
                    "style": "Futuristic, sleek, modern",
                    "elements": ["Clean lines", "Tech-forward design", "Professional product shots"]
                },
                {
                    "description": "Award-winning technology campaign with creative visuals, innovative presentation",
                    "style": "Creative, innovative, cutting-edge",
                    "elements": ["Unique concepts", "Modern design", "Tech aesthetics"]
                }
            ],
            'food': [
                {
                    "description": "Award-winning food photography with appetizing presentation, professional lighting, mouth-watering visuals",
                    "style": "Appetizing, professional, inviting",
                    "elements": ["Professional food styling", "Natural lighting", "Appetizing colors"]
                },
                {
                    "description": "Creative food ad campaign with artistic presentation, unique angles, vibrant colors",
                    "style": "Artistic, vibrant, creative",
                    "elements": ["Creative composition", "Vibrant colors", "Unique perspectives"]
                }
            ],
            'automotive': [
                {
                    "description": "Luxury car ad with premium aesthetics, dramatic lighting, sophisticated presentation",
                    "style": "Premium, dramatic, sophisticated",
                    "elements": ["Dramatic lighting", "Luxury aesthetics", "Professional photography"]
                },
                {
                    "description": "Award-winning automotive campaign with dynamic shots, creative angles, powerful imagery",
                    "style": "Dynamic, powerful, creative",
                    "elements": ["Action shots", "Creative angles", "Powerful imagery"]
                }
            ],
            'general': [
                {
                    "description": "Award-winning advertisement with creative concept, professional photography, compelling composition",
                    "style": "Creative, professional, compelling",
                    "elements": ["Strong concept", "Professional quality", "Engaging composition"]
                }
            ]
        }
        
        return references.get(category, references['general'])
    
    def _validate_image_content(self, image_pil: Image.Image, product_type: str, product_name: str = "") -> bool:
        """
        Use Gemini Vision to validate that the reference image actually shows the product category
        Prevents using irrelevant images (e.g., person portrait when searching for motorcycle ads)
        
        Args:
            image_pil: PIL Image to validate
            product_type: Detected product type (e.g., 'motorcycle', 'cleaning', 'car')
            product_name: Product name for context
            
        Returns:
            True if image is relevant, False otherwise
        """
        try:
            import google.generativeai as genai
            genai.configure(api_key=Config.GEMINI_API_KEY)
            
            # Get Gemini model
            try:
                model = genai.GenerativeModel('gemini-2.5-flash')
            except:
                try:
                    model = genai.GenerativeModel('gemini-1.5-pro')
                except:
                    # If Gemini not available, skip validation (better than blocking)
                    print(f"   ⚠️  Gemini not available for image validation, accepting image")
                    return True
            
            # Build validation prompt based on product type
            validation_prompts = {
                'motorcycle': "Does this image show a motorcycle, motorbike, or bike? Answer YES only if a motorcycle/bike is clearly visible in the image. If it's just a person, clothing, or unrelated product, answer NO.",
                'cleaning': "Does this image show cleaning products, brushes, or household cleaning items? Answer YES only if cleaning products are clearly visible. Answer NO if it shows vehicles, food, or unrelated items.",
                'car': "Does this image show a car, automobile, or vehicle? Answer YES only if a car/vehicle is clearly visible. Answer NO if it shows motorcycles, food, or unrelated items.",
                'food': "Does this image show food, culinary items, or restaurant products? Answer YES only if food/culinary items are clearly visible. Answer NO if it shows vehicles or unrelated items."
            }
            
            prompt = validation_prompts.get(product_type, "Is this image relevant to the product category? Answer YES or NO.")
            
            # Analyze image with Gemini
            response = model.generate_content([image_pil, prompt])
            
            # Extract response
            if hasattr(response, 'text'):
                answer = response.text.strip().upper()
            elif hasattr(response, 'candidates') and response.candidates:
                answer = response.candidates[0].content.parts[0].text.strip().upper()
            else:
                answer = str(response).upper()
            
            # Check if answer indicates relevance
            is_relevant = 'YES' in answer and 'NO' not in answer[:10]  # Check first 10 chars to avoid false positives
            
            if is_relevant:
                print(f"   ✅ Gemini Vision validated: Image shows {product_type}")
            else:
                print(f"   ❌ Gemini Vision rejected: Image does not show {product_type}")
                print(f"      Response: {answer[:100]}")
            
            return is_relevant
            
        except Exception as e:
            print(f"   ⚠️  Image validation error: {e}")
            # If validation fails, accept the image (better than blocking everything)
            return True

