"""
Test script for the ad creative pipeline
Run this to test the pipeline without the web interface
"""
from pipeline import AdCreativePipeline
import json

def test_pipeline():
    """Test the pipeline with a sample website"""
    print("=" * 60)
    print("Testing Ad Creative Pipeline")
    print("=" * 60)
    
    # Initialize pipeline
    pipeline = AdCreativePipeline()
    
    # Test with a sample website (replace with actual test URL)
    test_url = input("Enter a website URL to test (or press Enter for example): ").strip()
    if not test_url:
        test_url = "https://example.com"
        print(f"Using default test URL: {test_url}")
    
    try:
        # Process the brand
        result = pipeline.process_brand(test_url)
        
        # Display results
        print("\n" + "=" * 60)
        print("RESULTS")
        print("=" * 60)
        print(f"Brand Name: {result['brand_name']}")
        print(f"Category: {result['category']}")
        print(f"Products Found: {result['products_found']}")
        print(f"References Used: {result['references_used']}")
        print(f"Ad Creatives Generated: {len(result['ad_creatives'])}")
        
        print("\n" + "-" * 60)
        print("AD CREATIVES:")
        print("-" * 60)
        
        for i, creative in enumerate(result['ad_creatives'], 1):
            print(f"\nCreative #{i}:")
            print(f"  Product: {creative['product_name']}")
            print(f"  SKU: {creative['sku']}")
            print(f"  Style: {creative['reference_style']}")
            print(f"  Prompt Preview: {creative['image_prompt'][:200]}...")
        
        print("\n" + "=" * 60)
        print("Test completed successfully!")
        print("=" * 60)
        
        return result
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    test_pipeline()

