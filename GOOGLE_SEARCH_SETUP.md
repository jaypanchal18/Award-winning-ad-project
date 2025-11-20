# How to Create New Google Custom Search API Key and Engine ID

## Step 1: Create Google Cloud Project (if you don't have one)

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Click on the project dropdown at the top
3. Click "New Project"
4. Enter a project name (e.g., "Ad Creative Search")
5. Click "Create"

## Step 2: Enable Custom Search API

1. In Google Cloud Console, go to "APIs & Services" > "Library"
2. Search for "Custom Search API"
3. Click on "Custom Search API"
4. Click "Enable"

## Step 3: Create API Key

1. Go to "APIs & Services" > "Credentials"
2. Click "Create Credentials" > "API Key"
3. Copy the API key (you'll need this)
4. (Optional) Click "Restrict Key" to limit usage:
   - Under "API restrictions", select "Restrict key"
   - Choose "Custom Search API"
   - Click "Save"

## Step 4: Create Custom Search Engine (CSE)

1. Go to [Google Custom Search](https://programmablesearchengine.google.com/)
2. Click "Add" to create a new search engine
3. **Sites to search**: Enter these award database sites (one per line):
   ```
   canneslions.com
   clioawards.com
   dandad.org
   adweek.com
   adage.com
   crestaawards.com
   oneclub.org
   adsofbrands.net
   adforum.com
   ```
4. **Name**: Enter a name (e.g., "Award Winning Ads Search")
5. Click "Create"
6. Click "Control Panel" for your new search engine
7. Under "Basics", find your **Search engine ID** (looks like: `012345678901234567890:abcdefghijk`)
8. Copy this Search engine ID (you'll need this)

## Step 5: Configure Search Settings

1. In the Control Panel, click "Setup" > "Basics"
2. Under "Search the entire web", select **"Search the entire web"**
   - This is important! It allows searching specific sites even if they're not in your list
3. Click "Save"

## Step 6: Update Your .env File

1. Create or edit `.env` file in your project root
2. Add these lines:
   ```
   GOOGLE_CUSTOM_SEARCH_API_KEY=your_api_key_here
   GOOGLE_CUSTOM_SEARCH_ENGINE_ID=your_engine_id_here
   ```
3. Replace:
   - `your_api_key_here` with the API key from Step 3
   - `your_engine_id_here` with the Search engine ID from Step 4

## Step 7: Restart Your Flask App

1. Stop your Flask app (Ctrl+C)
2. Start it again: `python3 app.py` or `flask run`

## Important Notes:

- **Free Tier**: Google Custom Search API provides 100 free queries per day
- **Quota Reset**: Quota resets daily at midnight Pacific Time
- **Multiple Projects**: You can create multiple Google Cloud projects if you need more quota
- **Billing**: Free tier doesn't require billing, but you can enable billing for higher quotas

## Troubleshooting:

- **"Quota exceeded"**: Wait until tomorrow or create a new project
- **"Invalid API key"**: Make sure you copied the key correctly
- **"Invalid engine ID"**: Make sure you copied the Search engine ID (not the API key)
- **No results**: Make sure "Search the entire web" is enabled in CSE settings

