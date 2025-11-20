"""
Gemini API Integration for Image Generation
Creates similar images based on reference images and brand information
"""
import google.generativeai as genai
from typing import List, Dict, Optional
from config import Config
import os
from PIL import Image
import requests
from io import BytesIO
import openai
import base64

class GeminiImageGenerator:
    def __init__(self, api_key: Optional[str] = None, openai_api_key: Optional[str] = None):
        self.api_key = api_key or Config.GEMINI_API_KEY
        # Try to get OpenAI API key from multiple sources
        self.openai_api_key = openai_api_key or Config.OPENAI_API_KEY or os.getenv('OPENAI_API_KEY', '')
        genai.configure(api_key=self.api_key)
        
        # Initialize OpenAI client if API key is available
        if self.openai_api_key:
            try:
                # Check OpenAI library version and initialize accordingly
                import openai as openai_module
                openai_version = getattr(openai_module, '__version__', 'unknown')
                
                # For newer versions (1.0+), use OpenAI() constructor
                # For older versions, might need different approach
                try:
                    # Try standard initialization first
                    self.openai_client = openai.OpenAI(api_key=self.openai_api_key)
                    print("✅ OpenAI client initialized for image generation")
                except TypeError as type_error:
                    # If TypeError (like 'proxies' argument issue), try without any optional args
                    if 'proxies' in str(type_error) or 'unexpected keyword' in str(type_error):
                        # Try with just api_key, no other parameters
                        import inspect
                        sig = inspect.signature(openai.OpenAI.__init__)
                        # Check if we can call with just api_key
                        try:
                            self.openai_client = openai.OpenAI(api_key=self.openai_api_key)
                            print("✅ OpenAI client initialized for image generation")
                        except:
                            # Last resort: set the API key directly
                            openai.api_key = self.openai_api_key
                            self.openai_client = openai  # Use module-level client
                            print("✅ OpenAI client initialized (using module-level API)")
                    else:
                        raise type_error
            except Exception as e:
                print(f"⚠️  Failed to initialize OpenAI client: {e}")
                print(f"   Error type: {type(e).__name__}")
                print(f"   OpenAI version: {openai_version if 'openai_version' in locals() else 'unknown'}")
                # Try setting API key at module level as fallback
                try:
                    openai.api_key = self.openai_api_key
                    self.openai_client = openai
                    print("✅ Using module-level OpenAI API (fallback)")
                except:
                    self.openai_client = None
        else:
            self.openai_client = None
            print("⚠️  OpenAI API key not found. Image generation will be limited.")
            print("   To enable image generation, add OPENAI_API_KEY to your .env file")
        
        # Initialize Gemini model
        # Note: Gemini may not support direct image generation in all versions
        # We'll use it for creating prompts and potentially image-to-image if available
        # Try different model names in order of preference
        self.model = None
        self.model_name = None
        
        # Try to list available models first, then use them
        try:
            available_models = [m.name for m in genai.list_models() 
                              if 'generateContent' in m.supported_generation_methods]
            print(f"Available Gemini models: {available_models}")
            
            # Preferred model names in order (matching what's actually available)
            # Use the full model path format like "models/gemini-2.5-flash"
            preferred_models = [
                'gemini-2.5-flash',
                'gemini-2.0-flash', 
                'gemini-2.5-pro',
                'gemini-2.0-flash-exp',
                'gemini-flash-latest',
                'gemini-pro-latest',
                'gemini-1.5-pro',
                'gemini-1.5-flash',
                'gemini-pro'
            ]
            
            # Find the first available preferred model
            for preferred in preferred_models:
                # Check if model name matches (could be full path like models/gemini-2.5-flash)
                for available in available_models:
                    # Extract model name from full path (e.g., "models/gemini-2.5-flash" -> "gemini-2.5-flash")
                    available_name = available.replace('models/', '')
                    if preferred == available_name or preferred in available.lower():
                        try:
                            # Use the full model path from available_models
                            self.model = genai.GenerativeModel(available)
                            self.model_name = available_name  # Store short name for reference
                            print(f"Successfully initialized Gemini model: {available} (using as {available_name})")
                            break
                        except Exception as e:
                            print(f"Failed to initialize {available}: {e}")
                            continue
                if self.model:
                    break
        except Exception as e:
            print(f"Could not list models: {e}. Trying direct initialization...")
            # Fallback: try direct initialization with full model paths
            model_names = [
                'models/gemini-2.5-flash',
                'models/gemini-2.0-flash',
                'models/gemini-2.5-pro',
                'models/gemini-flash-latest',
                'models/gemini-pro-latest',
                'models/gemini-1.5-pro',
                'models/gemini-1.5-flash'
            ]
            for model_name in model_names:
                try:
                    self.model = genai.GenerativeModel(model_name)
                    self.model_name = model_name.replace('models/', '')
                    print(f"Successfully initialized Gemini model: {model_name}")
                    break
                except Exception as e:
                    print(f"Failed to initialize {model_name}: {e}")
                    continue
        
        if not self.model:
            print("Warning: Could not initialize any Gemini model. Will use template-based prompts.")
    
    def generate_image_prompt(self, reference: Dict, brand_info: Dict, sku: str) -> str:
        """
        Generate a detailed prompt for image creation based on reference and brand info
        
        Args:
            reference: Reference image description dictionary
            brand_info: Brand information from scraping
            sku: Product SKU to include in the ad
            
        Returns:
            Detailed prompt string for image generation
        """
        brand_name = brand_info.get('brand_name', 'the brand')
        category = brand_info.get('category', 'products')
        
        prompt = f"""
        Create an award-winning advertising creative for {brand_name} featuring product SKU: {sku}
        
        Style Reference:
        - Style: {reference.get('style', 'Professional and creative')}
        - Description: {reference.get('description', 'High-quality advertising creative')}
        - Key Elements: {', '.join(reference.get('elements', []))}
        
        Requirements:
        1. The ad must prominently feature the SKU: {sku}
        2. Maintain the aesthetic quality of award-winning advertisements
        3. Use professional photography/composition techniques
        4. Create a visually compelling and brand-appropriate design
        5. Ensure the product SKU is clearly visible and integrated naturally
        
        Category: {category}
        Brand: {brand_name}
        
        Create a detailed visual description of this award-winning ad creative that can be used to generate the final image.
        """
        
        return prompt
    
    def generate_image_description(self, reference: Dict, brand_info: Dict, sku: str, product: Dict = None, product_image = None) -> str:
        """
        Use Gemini to generate a detailed image description/prompt
        Now accepts reference images and product images and analyzes them with Gemini vision
        
        Args:
            reference: Reference image information (may include 'image_pil' for actual image)
            brand_info: Brand information
            sku: Product SKU
            product: Product information dictionary (name, description, etc.)
            product_image: PIL Image of the actual product from the website
            
        Returns:
            Detailed image description
        """
        if not self.model:
            # Fallback to template-based prompt
            return self.generate_image_prompt(reference, brand_info, sku)
        
        # Extract product information
        product_name = product.get('name', '') if product else ''
        product_description = product.get('description', '') if product else ''
        
        # Check if we have images to analyze
        reference_image = reference.get('image_pil')
        has_reference_image = reference_image is not None
        has_product_image = product_image is not None
        
        try:
            # Build the prompt
            text_prompt = f"""
            You are creating an award-winning advertisement. You will be shown:
            1. The ACTUAL PRODUCT IMAGE - This shows the exact product that must appear in the final ad
            2. A REFERENCE IMAGE - This is an award-winning ad example showing the style and quality to match
            
            CRITICAL REQUIREMENTS:
            - The final ad MUST show the EXACT PRODUCT from the product image
            - The final ad MUST match the style, composition, and quality of the reference image
            - The product SKU "{sku}" must be prominently displayed
            
            Product Details:
            - Product Name: {product_name}
            - Product Description: {product_description}
            - Brand: {brand_info.get('brand_name')}
            - Category: {brand_info.get('category')}
            - SKU: {sku}
            
            Reference Style:
            - Style: {reference.get('style')}
            - Description: {reference.get('description')}
            - Elements: {', '.join(reference.get('elements', []))}
            
            Create a detailed, specific prompt for generating an award-winning advertisement that:
            1. Shows the EXACT PRODUCT from the product image (not a different product, not a generic version)
            2. Matches the visual style, lighting, composition, and aesthetic quality of the reference image
            3. Features the SKU "{sku}" prominently and naturally integrated
            4. Is professional, compelling, and award-winning quality
            5. Accurately represents what the product actually is: {product_name}
            
            IMPORTANT: Study the product image carefully. The ad must show THIS SPECIFIC PRODUCT, not a similar one or a generic version.
            """
            
            text_prompt += "\n\nReturn only the detailed image generation prompt, nothing else. Be very specific about showing the exact product from the product image."
            
            # Prepare images for Gemini
            images_to_analyze = []
            image_descriptions = []
            
            if has_product_image:
                images_to_analyze.append(("product", product_image))
                image_descriptions.append("product image")
                print("✅ Will analyze product image with Gemini vision")
            
            if has_reference_image:
                images_to_analyze.append(("reference", reference_image))
                image_descriptions.append("reference image")
                print("✅ Will analyze reference image with Gemini vision")
            
            # Try generate_content with images if available
            try:
                if len(images_to_analyze) > 0:
                    # Combine all images and text prompt
                    content_parts = []
                    for img_type, img in images_to_analyze:
                        content_parts.append(img)
                    content_parts.append(text_prompt)
                    
                    response = self.model.generate_content(content_parts)
                    print(f"✅ Analyzed {', '.join(image_descriptions)} with Gemini vision")
                else:
                    response = self.model.generate_content(text_prompt)
                
                # Handle different response formats
                if hasattr(response, 'text'):
                    return response.text.strip()
                elif hasattr(response, 'candidates') and response.candidates:
                    return response.candidates[0].content.parts[0].text.strip()
                else:
                    return str(response)
            except Exception as gen_error:
                # If generate_content fails, try with explicit model name
                if self.model_name:
                    try:
                        # Reinitialize with explicit API version
                        temp_model = genai.GenerativeModel(self.model_name)
                        if len(images_to_analyze) > 0:
                            content_parts = []
                            for img_type, img in images_to_analyze:
                                content_parts.append(img)
                            content_parts.append(text_prompt)
                            response = temp_model.generate_content(content_parts)
                        else:
                            response = temp_model.generate_content(text_prompt)
                        if hasattr(response, 'text'):
                            return response.text.strip()
                        return str(response)
                    except:
                        raise gen_error
                else:
                    raise gen_error
        except Exception as e:
            print(f"Error generating prompt with Gemini SDK: {e}")
            # Try REST API as fallback
            try:
                return self._generate_via_rest_api(text_prompt)
            except Exception as rest_error:
                print(f"REST API also failed: {rest_error}")
                print("Falling back to template-based prompt generation...")
                # Include product info in fallback too
                if product:
                    product_name = product.get('name', '')
                    product_description = product.get('description', '')
                    return f"{self.generate_image_prompt(reference, brand_info, sku)}\n\nProduct: {product_name}\nDescription: {product_description}"
                return self.generate_image_prompt(reference, brand_info, sku)
    
    def _generate_via_rest_api(self, prompt: str) -> str:
        """Fallback: Use REST API directly if SDK fails"""
        import requests
        
        # Try different API endpoints with available models
        # Use the model name we found, or try common available models
        model_to_try = self.model_name or 'gemini-2.5-flash'
        
        api_urls = [
            f"https://generativelanguage.googleapis.com/v1beta/models/{model_to_try}:generateContent?key={self.api_key}",
            f"https://generativelanguage.googleapis.com/v1/models/{model_to_try}:generateContent?key={self.api_key}",
            # Fallback to known working models
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={self.api_key}",
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={self.api_key}",
        ]
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": prompt
                }]
            }]
        }
        
        for api_url in api_urls:
            try:
                response = requests.post(api_url, json=payload, timeout=30)
                if response.status_code == 200:
                    result = response.json()
                    if 'candidates' in result and result['candidates']:
                        text = result['candidates'][0]['content']['parts'][0]['text']
                        return text.strip()
                else:
                    print(f"REST API returned {response.status_code}: {response.text[:200]}")
            except Exception as e:
                print(f"REST API error with {api_url}: {e}")
                continue
        
        raise Exception("All REST API attempts failed")
    
    def create_final_prompt(self, gemini_description: str, sku: str, product: Dict = None) -> str:
        """
        Create the final prompt for image generation that includes the SKU and product details
        
        Args:
            gemini_description: Description from Gemini
            sku: Product SKU
            product: Product information dictionary
            
        Returns:
            Final formatted prompt
        """
        product_name = product.get('name', '') if product else ''
        
        # Put SKU requirement FIRST and make it extremely explicit
        # DALL-E 3 needs very clear, repeated instructions for text rendering
        final_prompt = f"""
        CRITICAL: The product SKU code "{sku}" MUST be clearly visible, readable, and prominently displayed in this advertisement image. Display the SKU "{sku}" as visible text, numbers, and letters that can be read clearly. Place it on a product label, tag, or integrated into the design where it is easily readable. The SKU "{sku}" should appear as actual text in the image, not just suggested.
        
        {gemini_description}
        
        ADDITIONAL CRITICAL REQUIREMENTS:
        1. The product SKU "{sku}" must be displayed as readable text/numbers in the image - make it large enough to read clearly.
        2. Display the SKU "{sku}" on a visible label, tag, product packaging, or integrated into the scene design.
        3. The SKU text "{sku}" should be clearly visible and not obscured or too small to read.
        4. The ad MUST show the EXACT PRODUCT: {product_name}
        5. Do NOT show a different product or a generic version - show THIS SPECIFIC PRODUCT.
        
        REMINDER: The SKU "{sku}" must appear as actual readable text in the final image.
        """
        
        return final_prompt
    
    def generate_actual_image(self, prompt: str, sku: str, product_image = None, reference_image = None, output_dir: str = None) -> Optional[str]:
        """
        Generate an actual image using Gemini Vision + DALL-E API
        Uses Gemini to analyze both product and reference images directly, then generates image
        
        Args:
            prompt: Image generation prompt (should include product details)
            sku: Product SKU (for filename)
            product_image: PIL Image of the product (for reference in prompt)
            reference_image: PIL Image of the award-winning reference ad
            output_dir: Directory to save the image
            
        Returns:
            Path to the generated image file, or None if generation failed
        """
        # First, use Gemini Vision to analyze both images and create an enhanced prompt
        if self.model and (product_image or reference_image):
            print("🎨 Using Gemini Vision to analyze product and reference images...")
            try:
                enhanced_prompt = self._create_image_based_prompt_with_gemini(
                    prompt, sku, product_image, reference_image
                )
                if enhanced_prompt:
                    prompt = enhanced_prompt
                    print("✅ Gemini Vision enhanced the prompt based on both images")
            except Exception as e:
                print(f"⚠️  Gemini Vision analysis failed, using original prompt: {e}")
        
        if not self.openai_client:
            print("⚠️  OpenAI API key not available. Cannot generate actual images.")
            print("   To enable image generation, add OPENAI_API_KEY to your .env file")
            return None
        
        output_dir = output_dir or Config.GENERATED_IMAGES_DIR
        os.makedirs(output_dir, exist_ok=True)
        
        try:
            print(f"🎨 Generating image with DALL-E for SKU: {sku}")
            
            # Enhance prompt with product image context if available
            enhanced_prompt = prompt
            if product_image:
                # Add explicit instruction about the product image
                enhanced_prompt = f"""
                IMPORTANT: You have been given a detailed description based on analyzing the actual product image.
                The final generated image MUST show the EXACT PRODUCT from that product image, not a different or generic product.
                
                {prompt}
                """
            
            # Add SKU reminder at the end (before truncation) to ensure it's not cut off
            sku_reminder = f"\n\nFINAL REMINDER: The SKU code \"{sku}\" must be displayed as clearly readable text in this image. Make it visible and prominent."
            enhanced_prompt = enhanced_prompt + sku_reminder
            
            # Truncate to DALL-E 3's 4000 character limit (but try to keep SKU requirement)
            if len(enhanced_prompt) > 4000:
                # Keep first part (with SKU requirement) and last part (with SKU reminder)
                # Remove middle if needed
                first_part = enhanced_prompt[:1500]  # Keep SKU requirement at start
                last_part = enhanced_prompt[-500:]  # Keep SKU reminder at end
                enhanced_prompt = first_part + "\n\n[Detailed product description and scene setup...]\n\n" + last_part
                if len(enhanced_prompt) > 4000:
                    enhanced_prompt = enhanced_prompt[:4000]
            
            # Generate image using DALL-E 3
            # Use REST API directly to avoid client initialization issues
            api_url = "https://api.openai.com/v1/images/generations"
            headers = {
                "Authorization": f"Bearer {self.openai_api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": "dall-e-3",
                "prompt": enhanced_prompt,
                "size": "1024x1024",
                "quality": "standard",
                "n": 1
            }
            
            print(f"   Calling DALL-E 3 API directly...")
            api_response = requests.post(api_url, json=payload, headers=headers, timeout=60)
            
            if api_response.status_code != 200:
                error_msg = api_response.text
                print(f"   API Error {api_response.status_code}: {error_msg[:200]}")
                raise Exception(f"DALL-E API error: {api_response.status_code} - {error_msg[:200]}")
            
            response_data = api_response.json()
            
            # Get the image URL from response
            if 'data' in response_data and len(response_data['data']) > 0:
                image_url = response_data['data'][0].get('url')
                if not image_url:
                    raise Exception("No image URL in API response")
            else:
                raise Exception("Invalid API response format")
            
            # Download the image
            img_response = requests.get(image_url, timeout=30)
            if img_response.status_code == 200:
                # Save the image
                filename = f"{sku}_ad_creative.png"
                filepath = os.path.join(output_dir, filename)
                
                # Save original image
                with open(filepath, 'wb') as f:
                    f.write(img_response.content)
                
                # Add SKU overlay since DALL-E 3 can't reliably render text
                print(f"   Adding SKU overlay to image...")
                try:
                    from PIL import Image, ImageDraw, ImageFont
                    
                    # Open the image
                    img = Image.open(filepath)
                    draw = ImageDraw.Draw(img)
                    
                    # Get image dimensions
                    width, height = img.size
                    
                    # Create a semi-transparent background for SKU text
                    # Position in lower right corner
                    text = f"SKU: {sku}"
                    font_size = max(24, int(width / 30))  # Responsive font size
                    
                    try:
                        # Try to use a nice font, fallback to default
                        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", font_size)
                    except:
                        try:
                            font = ImageFont.truetype("/System/Library/Fonts/Arial.ttf", font_size)
                        except:
                            font = ImageFont.load_default()
                    
                    # Get text dimensions
                    bbox = draw.textbbox((0, 0), text, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                    
                    # Position: lower right with padding
                    padding = 20
                    x = width - text_width - padding
                    y = height - text_height - padding
                    
                    # Draw semi-transparent background rectangle
                    bg_padding = 10
                    draw.rectangle(
                        [x - bg_padding, y - bg_padding, x + text_width + bg_padding, y + text_height + bg_padding],
                        fill=(0, 0, 0, 200),  # Black with transparency
                        outline=(255, 255, 255, 255)  # White border
                    )
                    
                    # Draw SKU text in white
                    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)
                    
                    # Save the image with SKU overlay
                    img.save(filepath, 'PNG')
                    print(f"✅ Image saved with SKU overlay to: {filepath}")
                except Exception as overlay_error:
                    print(f"⚠️  Could not add SKU overlay: {overlay_error}")
                    print(f"   Image saved without overlay: {filepath}")
                
                return filepath
            else:
                print(f"❌ Failed to download generated image: {img_response.status_code}")
                return None
                
        except Exception as e:
            print(f"❌ Error generating image with DALL-E: {e}")
            return None
    
    def _create_image_based_prompt_with_gemini(self, base_prompt: str, sku: str, product_image = None, reference_image = None) -> Optional[str]:
        """
        Use Gemini Vision to analyze both product and reference images directly
        Creates a prompt that directly references visual elements from both images
        
        Args:
            base_prompt: Base text prompt
            sku: Product SKU
            product_image: PIL Image of the actual product
            reference_image: PIL Image of the award-winning reference ad
            
        Returns:
            Enhanced prompt that directly references both images, or None if analysis fails
        """
        if not self.model:
            return None
        
        try:
            # Build instruction for Gemini to analyze both images
            analysis_prompt = f"""
            You are analyzing two images to create a detailed image generation prompt:
            
            1. PRODUCT IMAGE: This shows the exact product that must appear in the final ad
            2. REFERENCE IMAGE: This is an award-winning advertisement showing the style to match
            
            CRITICAL INSTRUCTIONS:
            - Study the PRODUCT IMAGE carefully. Note every detail: colors, shapes, materials, textures, size, arrangement
            - Study the REFERENCE IMAGE carefully. Note: lighting style, composition, background, mood, color palette, camera angle, professional quality
            - Create a prompt that will generate an ad showing the EXACT PRODUCT from the product image
            - Match the visual style, quality, and composition of the reference image
            - The SKU "{sku}" must be prominently displayed
            
            Base prompt context:
            {base_prompt[:500]}...
            
            Now create a highly detailed, specific image generation prompt that:
            1. Describes the EXACT PRODUCT from the product image (be very specific about what you see)
            2. Matches the visual style, lighting, composition, and quality of the reference image (describe what you see in the reference)
            3. Integrates the SKU "{sku}" naturally and prominently
            4. Is professional, award-winning quality
            
            Return ONLY the detailed image generation prompt, nothing else. Be extremely specific about visual elements from both images.
            """
            
            # Prepare images for Gemini Vision
            content_parts = []
            
            if product_image:
                content_parts.append(product_image)
                print("   📸 Analyzing product image with Gemini Vision...")
            
            if reference_image:
                content_parts.append(reference_image)
                print("   🏆 Analyzing reference image with Gemini Vision...")
            
            content_parts.append(analysis_prompt)
            
            # Call Gemini Vision
            response = self.model.generate_content(content_parts)
            
            # Extract response text
            if hasattr(response, 'text'):
                enhanced_prompt = response.text.strip()
            elif hasattr(response, 'candidates') and response.candidates:
                enhanced_prompt = response.candidates[0].content.parts[0].text.strip()
            else:
                enhanced_prompt = str(response)
            
            # Add SKU requirement at the beginning and end
            final_prompt = f"""
            CRITICAL: The product SKU "{sku}" MUST be clearly visible and prominently displayed as readable text in this image.
            
            {enhanced_prompt}
            
            FINAL REMINDER: The SKU "{sku}" must appear as clearly readable text in the final image.
            """
            
            return final_prompt
            
        except Exception as e:
            print(f"   ⚠️  Gemini Vision analysis error: {e}")
            return None

