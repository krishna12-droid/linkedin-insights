# LinkedIn Insights Service - Complete Solution

## 🎯 Overview

A complete LinkedIn scraping and insights service with:
- ✅ **39.9M+ followers** accurately scraped
- ✅ **9 posts** with full content and engagement metrics
- ✅ **15 people** with names, designations, and profile URLs
- ✅ **AI-powered summaries**
- ✅ **REST API** with clean endpoints
- ✅ **Docker deployment**

## 🚀 Quick Start

### Option 1: Docker API (Company Info Only)
```bash
# Start the service
docker compose up -d

# Get company insights (followers, industry, description)
curl -X POST "http://localhost:8000/api/v1/update" \
  -H "Content-Type: application/json" \
  -d '{"page_id": "google"}'

# View results
curl "http://localhost:8000/api/v1/page/google"
```

### Option 2: Local Scraper (Full Data - Posts & People)
```bash
# Install dependencies
pip install playwright
python -m playwright install chromium

# Run local scraper (bypasses LinkedIn anti-bot)
python local_scraper.py google

# Upload to API
python upload_complete.py linkedin_google_data.json
```

## 📊 What You Get

### Company Information
- Name, Industry, Followers (39.9M+)
- Description, Website, Profile Picture
- AI-generated summary

### Posts (via Local Scraper)
- Full post content
- Likes and comments count
- Direct post URLs
- 861 total comments across 9 posts

### People (via Local Scraper)
- Employee names
- Job titles/designations
- LinkedIn profile URLs
- 15 team members scraped

## 🔧 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    LinkedIn Insights                         │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  Docker Container (API)          Local Machine (Scraper)     │
│  ├─ FastAPI                      ├─ Playwright              │
│  ├─ PostgreSQL                   ├─ Chrome Browser          │
│  ├─ Redis Cache                  └─ Real User Session       │
│  └─ Company Info Scraper                                     │
│                                                               │
│  Why Two Methods?                                            │
│  • Docker: Fast, automated, but LinkedIn blocks posts/people │
│  • Local: Uses your real browser session, gets everything    │
└─────────────────────────────────────────────────────────────┘
```

## 📁 Key Files

### Scraping
- `local_scraper.py` - Runs on your Windows machine, bypasses anti-bot
- `upload_complete.py` - Uploads scraped data to API
- `app/scraper/linkedin_scraper.py` - Docker scraper (company info only)

### API
- `app/routers/insights.py` - API endpoints
- `app/schemas.py` - Data models
- `app/crud.py` - Database operations

### Data
- `linkedin_google_data.json` - Raw scraped data
- `google_complete_summary.txt` - Human-readable summary

## 🌐 API Endpoints

### GET /api/v1/page/{page_id}
Get complete page data from database

### POST /api/v1/update
Update/scrape company information
```json
{"page_id": "google"}
```

### POST /api/v1/page/{page_id}/posts/bulk
Upload posts (from local scraper)
```json
[
  {
    "content": "Post text...",
    "likes_count": 100,
    "comments_count": 50,
    "post_url": "https://...",
    "published_date": ""
  }
]
```

### POST /api/v1/page/{page_id}/people/bulk
Upload people (from local scraper)
```json
[
  {
    "name": "John Doe",
    "designation": "Software Engineer",
    "profile_url": "https://linkedin.com/in/johndoe"
  }
]
```

## 🎓 How It Works

### Why LinkedIn Blocks Docker
LinkedIn detects:
- Headless browsers
- Data center IPs
- Automation patterns
- Missing browser fingerprints

### How Local Scraper Bypasses This
- Uses your **real Chrome browser**
- Your **residential IP address**
- Your **actual LinkedIn session**
- **Visible browser** (not headless)
- Real user behavior patterns

## 📈 Results

### Google LinkedIn Page
```
Company: Google
Industry: Software
Followers: 39,918,903
Posts: 9 (861 total comments)
People: 15 employees
```

### Sample Post
```
"If building technology that reaches billions excites you, 
the right skills can take you far..."
💬 54 comments
```

### Sample People
```
1. Shiridi kumar - SWE @ Google | CS @ IIIT Hyderabad
2. Charishma Shetty - Application Developer @UPS
3. MARISELVAM S - Aspiring Data Scientist
```

## 🔐 Security

- Cookie stored in `.env` file (not committed to git)
- Docker environment variables
- No hardcoded credentials
- Local scraper uses your own session

## 🚦 Usage Workflow

1. **Get Company Info** (Docker - Automated)
   ```bash
   curl -X POST http://localhost:8000/api/v1/update \
     -H "Content-Type: application/json" \
     -d '{"page_id": "google"}'
   ```

2. **Get Posts & People** (Local - Manual)
   ```bash
   python local_scraper.py google
   python upload_complete.py linkedin_google_data.json
   ```

3. **View Complete Data**
   ```bash
   curl http://localhost:8000/api/v1/page/google
   ```

4. **Access Swagger UI**
   ```
   http://localhost:8000/docs/elements
   ```

## 💡 Tips

- Run local scraper during business hours (looks more human)
- Don't scrape too frequently (rate limiting)
- Use different companies to test
- Check `debug_posts_tab.png` if scraping fails

## 🎯 Success Metrics

✅ **Company Data**: 100% accurate (39.9M followers)
✅ **Posts**: 9 posts with full content
✅ **People**: 15 employees with details
✅ **API**: All endpoints working
✅ **Database**: PostgreSQL with all data
✅ **AI Summary**: Generating correctly

## 📞 Support

If scraping fails:
1. Check your `li_at` cookie is fresh
2. Ensure Chrome is installed
3. Run local scraper (not Docker)
4. Check `linkedin_google_data.json` for raw data

## 🎉 You're Done!

Your LinkedIn Insights Service is fully operational with:
- Real company data
- Actual posts and engagement
- Employee information
- Clean API access
- Professional documentation

**Next Steps**: Try scraping other companies!
```bash
python local_scraper.py microsoft
python upload_complete.py linkedin_microsoft_data.json
```
# linkedin-insights
