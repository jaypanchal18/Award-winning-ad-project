"""
Flask Web Application
Full-stack interface for the ad creative pipeline
"""
from flask import Flask, render_template, request, jsonify, send_file
from pipeline import AdCreativePipeline
from config import Config
import os
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

pipeline = AdCreativePipeline()

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/api/process', methods=['POST'])
def process_brand():
    """
    API endpoint to process a brand website
    Expects JSON: {"website_url": "https://example.com"}
    """
    try:
        data = request.get_json()
        website_url = data.get('website_url', '').strip()
        
        if not website_url:
            return jsonify({
                'success': False,
                'error': 'Website URL is required'
            }), 400
        
        # Validate URL format
        if not website_url.startswith(('http://', 'https://')):
            website_url = 'https://' + website_url
        
        # Process the brand
        result = pipeline.process_brand(website_url)
        
        return jsonify({
            'success': True,
            'data': result
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/results/<brand_name>')
def get_results(brand_name):
    """Get saved results for a brand"""
    try:
        brand_file = brand_name.replace(' ', '_') + '_results.json'
        file_path = os.path.join(Config.OUTPUT_DIR, brand_file)
        
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return jsonify({
                'success': True,
                'data': data
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Results not found'
            }), 404
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/images/<filename>')
def serve_image(filename):
    """Serve generated images"""
    try:
        image_path = os.path.join(Config.GENERATED_IMAGES_DIR, filename)
        if os.path.exists(image_path):
            return send_file(image_path, mimetype='image/png')
        else:
            return jsonify({'error': 'Image not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'api_keys_configured': {
            'kimi': bool(Config.KIMI_API_KEY),
            'gemini': bool(Config.GEMINI_API_KEY)
        }
    })

if __name__ == '__main__':
    app.run(debug=Config.DEBUG, host='0.0.0.0', port=Config.PORT)

