# Quick Setup Guide

## Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 2: Get API Keys

### Kimi 2 API Key
1. Visit [Moonshot AI Platform](https://platform.moonshot.cn/)
2. Sign up or log in
3. Navigate to API Keys section
4. Create a new API key
5. Copy the key

**Note**: If Kimi 2 API uses a different provider or endpoint, you may need to:
- Check the official Kimi 2 API documentation
- Update the `base_url` in `web_scraper.py` if needed
- Update the model name in `web_scraper.py` if needed

### Gemini API Key
1. Visit [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy the key

## Step 3: Create .env File

Create a file named `.env` in the project root:

```bash
# On Mac/Linux
touch .env

# On Windows
type nul > .env
```

Add your API keys:

```
KIMI_API_KEY=sk-your-kimi-api-key-here
GEMINI_API_KEY=your-gemini-api-key-here
DEBUG=True
PORT=5000
```

## Step 4: Test the Pipeline

### Option 1: Test via Command Line
```bash
python test_pipeline.py
```

### Option 2: Run Web Interface
```bash
python app.py
```

Then open your browser to: `http://localhost:5000`

## Troubleshooting

### "No module named 'flask'"
Run: `pip install -r requirements.txt`

### "Invalid API key" errors
- Double-check your `.env` file has the correct keys
- Make sure there are no extra spaces or quotes around the keys
- Verify the API keys are active in their respective platforms

### Kimi API endpoint issues
If you get connection errors with Kimi API:
1. Check the Kimi 2 API documentation for the correct endpoint
2. Update `self.base_url` in `web_scraper.py`
3. Update the model name if needed

### Port already in use
Change the PORT in `.env` or run:
```bash
# Find and kill process on port 5000
lsof -ti:5000 | xargs kill -9
```

## Next Steps

Once everything is set up:
1. Test with a simple website first
2. Check the `output/` directory for generated results
3. Review the generated ad creative prompts
4. Integrate with actual image generation APIs if needed

