"""
Main Pipeline
Orchestrates the entire process: scraping -> reference finding -> image generation
"""
from web_scraper import WebScraper
from reference_finder import ReferenceImageFinder
from gemini_image_generator import GeminiImageGenerator
from typing import Dict, List
import json
from config import Config

class AdCreativePipeline:
    def __init__(self):
        self.scraper = WebScraper()
        self.reference_finder = ReferenceImageFinder()
        self.image_generator = GeminiImageGenerator()
    
    def process_brand(self, website_url: str) -> Dict:
        """
        Main pipeline function that processes a brand website and generates ad creatives
        
        Args:
            website_url: URL of the brand's website
            
        Returns:
            Dictionary containing all results including SKUs, references, and image prompts
        """
        print(f"Step 1: Scraping website: {website_url}")
        # Step 1: Scrape website
        scraped_data = self.scraper.scrape_website(website_url)
        
        brand_name = scraped_data.get('brand_name', 'Unknown Brand')
        category = scraped_data.get('category', 'general')
        products = scraped_data.get('products', [])
        
        print(f"Found brand: {brand_name}, Category: {category}")
        print(f"Found {len(products)} products")
        
        # Step 2: Find award-winning reference images
        print(f"Step 2: Finding award-winning reference images for category: {category}")
        # Pass product name to help find more relevant references
        product_name_for_ref = products[0].get('name', '') if products else ''
        references = self.reference_finder.find_reference_images(category, brand_name, product_name_for_ref)
        
        print(f"Found {len(references)} reference styles")
        
        # Step 3: Generate image prompts for each product
        print("Step 3: Generating ad creative prompts with Gemini")
        ad_creatives = []
        
        for product in products:
            sku = product.get('sku', 'N/A')
            if not sku or sku == 'N/A':
                continue
            
            # Use the best reference for this product
            reference = references[0] if references else {}
            
            # Download product image if available
            product_image = None
            product_image_url = product.get('image_url')
            if product_image_url:
                try:
                    import requests
                    from PIL import Image
                    from io import BytesIO
                    print(f"Downloading product image from: {product_image_url}")
                    img_response = requests.get(product_image_url, timeout=10)
                    if img_response.status_code == 200:
                        product_image = Image.open(BytesIO(img_response.content))
                        print("✅ Product image downloaded successfully")
                except Exception as e:
                    print(f"⚠️  Could not download product image: {e}")
            
            # Generate image description using Gemini (pass product info, product image, and reference image)
            image_description = self.image_generator.generate_image_description(
                reference, 
                scraped_data, 
                sku,
                product,  # Pass the actual product information
                product_image  # Pass the actual product image
            )
            
            # Create final prompt
            final_prompt = self.image_generator.create_final_prompt(image_description, sku, product)
            
            # Get reference image (PIL object) to pass directly to image generation
            reference_image = reference.get('image_pil') if reference else None
            
            # Generate actual image (pass both product image and reference image directly)
            print(f"Generating actual image for SKU: {sku}")
            image_path = self.image_generator.generate_actual_image(
                final_prompt, 
                sku, 
                product_image=product_image,
                reference_image=reference_image
            )
            
            ad_creatives.append({
                "product_name": product.get('name', 'Unknown Product'),
                "sku": sku,
                "reference_style": reference.get('style', 'Professional'),
                "image_prompt": final_prompt,
                "gemini_description": image_description,
                "generated_image_path": image_path,  # Path to the generated image
                "reference_image_url": reference.get('image_url'),  # Reference image URL used
                "product_image_url": product.get('image_url')  # Product image URL from website
            })
        
        result = {
            "brand_name": brand_name,
            "category": category,
            "website_url": website_url,
            "products_found": len(products),
            "references_used": len(references),
            "ad_creatives": ad_creatives,
            "scraped_data": scraped_data
        }
        
        # Save results
        self._save_results(result)
        
        return result
    
    def _save_results(self, result: Dict):
        """Save results to a JSON file"""
        import os
        output_file = os.path.join(Config.OUTPUT_DIR, f"{result['brand_name'].replace(' ', '_')}_results.json")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        
        print(f"Results saved to: {output_file}")

