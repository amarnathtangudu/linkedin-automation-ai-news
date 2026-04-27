# LinkedIn AI News Automation

Automatically fetch AI news, summarize with Claude, and post to LinkedIn. Built with FastAPI.

## Features

- Fetches AI news from multiple sources (RSS feeds + NewsAPI)
- Summarizes news using Claude (Anthropic API)
- Posts to LinkedIn via API
- Tracks all runs in a CSV file
- REST API with endpoints for manual runs and viewing history

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` with your credentials:

- **ANTHROPIC_API_KEY**: Get from [Anthropic Console](https://console.anthropic.com/)
- **LINKEDIN_ACCESS_TOKEN**: LinkedIn API access token
- **LINKEDIN_PERSON_URN**: Your LinkedIn person URN
- **NEWSAPI_KEY** (optional): For additional news sources

### 3. Run the server

```bash
cd src
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/run` | Trigger a manual run |
| `GET` | `/runs` | List last N runs (default 10) |
| `GET` | `/runs/{run_id}` | Get details of a specific run |
| `GET` | `/stats` | Get summary statistics |
| `GET` | `/csv` | Download the CSV file |
| `GET` | `/last-post` | Get the last LinkedIn post |
| `GET` | `/health` | Health check |

### Example: Trigger a run

```bash
curl -X POST http://localhost:8000/run \
  -H "Content-Type: application/json" \
  -d '{"days_back": 1, "skip_linkedin": false, "force_run": false}'
```

### Example: View last runs

```bash
curl http://localhost:8000/runs?limit=5
```

## Running Daily

### Option 1: Cron job

```bash
# Add to crontab (runs daily at 9 AM)
0 9 * * * curl -X POST http://localhost:8000/run -H "Content-Type: application/json" -d '{"days_back": 1}'
```

### Option 2: Python script with schedule

```bash
pip install schedule
```

Create `scheduler.py`:

```python
import schedule
import requests
import time

def job():
    requests.post('http://localhost:8000/run', json={'days_back': 1})

schedule.every().day.at("09:00").do(job)

while True:
    schedule.run_pending()
    time.sleep(60)
```

## LinkedIn API Setup

1. Go to [LinkedIn Developers](https://www.linkedin.com/developers/apps)
2. Create a new app
3. Get your Client ID and Client Secret
4. Generate an access token (OAuth 2.0)
5. Get your Person URN from the API response

## Project Structure

```
linkedin-automation-ai-news/
├── src/
│   ├── main.py           # FastAPI application
│   ├── news_fetcher.py   # News fetching (RSS + NewsAPI)
│   ├── summarizer.py     # Claude-powered summarization
│   ├── linkedin_poster.py # LinkedIn API integration
│   └── csv_tracker.py    # CSV logging/tracking
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## CSV Output

The `posted_news.csv` file contains:

| Column | Description |
|--------|-------------|
| run_id | Unique run identifier |
| timestamp | When the run executed |
| news_count | Number of news items fetched |
| sources | Comma-separated list of sources |
| summary | AI-generated summary |
| linkedin_post | Final LinkedIn post text |
| status | success/failed/posted |
| error | Error message (if failed) |

## License

MIT
