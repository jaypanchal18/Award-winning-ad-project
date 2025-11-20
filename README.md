# Ad Creative Generator - Award-Winning Ads Pipeline

A Python full-stack application that transforms brand websites into award-winning advertising creatives using AI-powered web scraping, reference image finding, and image generation.

## Features

1. **Web Scraping with Kimi 2 API**: Scrapes any website to extract product information including SKUs
2. **Award-Winning Reference Finder**: Finds high-quality reference images based on brand category
3. **Gemini-Powered Image Generation**: Creates similar award-winning ad creatives using Google Gemini API
4. **Full-Stack Web Interface**: Beautiful, modern web UI for easy interaction

## Project Structure

```
.
├── app.py                      # Flask web application
├── pipeline.py                 # Main orchestration pipeline
├── web_scraper.py              # Website scraping with Kimi 2 API
├── reference_finder.py         # Award-winning reference image finder
├── gemini_image_generator.py   # Gemini API integration
├── config.py                   # Configuration management
├── requirements.txt            # Python dependencies
├── templates/                  # HTML templates
│   └── index.html
├── static/                     # Static files
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
└── output/                     # Generated results (created automatically)
```

## Setup Instructions

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Keys

Create a `.env` file in the root directory:

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

```
KIMI_API_KEY=your_kimi_api_key_here
GEMINI_API_KEY=your_gemini_api_key_here
DEBUG=True
PORT=5000
```

### 3. Get API Keys

- **Kimi 2 API**: Sign up at [Moonshot AI](https://platform.moonshot.cn/) to get your API key
- **Gemini API**: Get your API key from [Google AI Studio](https://makersuite.google.com/app/apikey)

### 4. Run the Application

```bash
python app.py
```

The application will start on `http://localhost:5000`

## Usage

1. Open your browser and navigate to `http://localhost:5000`
2. Enter a brand website URL (e.g., `https://example.com`)
3. Click "Generate Ad Creatives"
4. Wait for the pipeline to complete:
   - Step 1: Website scraping
   - Step 2: Finding award-winning references
   - Step 3: Generating ad creatives with Gemini
5. View the generated ad creative prompts with integrated SKUs

## How It Works

### Step 1: Web Scraping
The application uses Kimi 2 API to intelligently scrape websites and extract:
- Product names and descriptions
- SKU numbers
- Brand information
- Product categories
- Product images

### Step 2: Reference Image Finding
Based on the brand's category, the system finds award-winning reference images from sources like:
- Cannes Lions
- AdForum
- D&AD Awards
- Clio Awards

### Step 3: Image Generation
Using Google Gemini API, the system:
- Analyzes reference images
- Generates detailed prompts for award-winning ad creatives
- Integrates the scraped SKU into the creative design
- Creates professional, brand-appropriate advertising concepts

## API Endpoints

### POST `/api/process`
Process a brand website and generate ad creatives.

**Request:**
```json
{
  "website_url": "https://example.com"
}
```

**Response:**
```json
{
  "success": true,
  "data": {
    "brand_name": "Example Brand",
    "category": "fashion",
    "products_found": 5,
    "ad_creatives": [...]
  }
}
```

### GET `/api/results/<brand_name>`
Retrieve saved results for a brand.

### GET `/health`
Health check endpoint with API key status.

## Output

Results are saved in the `output/` directory as JSON files:
- `{brand_name}_results.json` - Contains all scraped data and generated ad creatives

## Notes

- The Kimi 2 API endpoint may need adjustment based on the actual API documentation
- Image generation prompts are created, but actual image generation may require additional setup with image generation APIs (DALL-E, Midjourney, Stable Diffusion, etc.)
- The reference finder uses curated descriptions; in production, you may want to integrate with actual award database APIs

## Troubleshooting

1. **API Key Errors**: Make sure your `.env` file has valid API keys
2. **Import Errors**: Ensure all dependencies are installed: `pip install -r requirements.txt`
3. **Port Already in Use**: Change the PORT in `.env` or kill the process using port 5000

## Future Enhancements

- Direct image generation integration (DALL-E, Midjourney, etc.)
- Real-time award database API integration
- Image editing and SKU overlay functionality
- Batch processing for multiple brands
- Export functionality (PDF, images, etc.)
