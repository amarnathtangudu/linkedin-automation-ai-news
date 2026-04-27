"""
Fetch AI news from multiple sources for the previous day.
Supports RSS feeds and NewsAPI.
"""

import feedparser
import requests
import os
from datetime import datetime, timedelta
from typing import List, Dict
from dataclasses import dataclass


@dataclass
class NewsItem:
    title: str
    summary: str
    source: str
    url: str
    published: datetime


# AI News RSS Feeds
RSS_FEEDS = {
    "MIT Technology Review - AI": "https://www.technologyreview.com/feed/ai/",
    "TechCrunch - AI": "https://techcrunch.com/category/artificial-intelligence/feed/",
    "The Batch (DeepLearning.AI)": "https://www.deeplearning.ai/the-batch/feed/",
    "ArXiv AI": "http://export.arxiv.org/rss/cs.AI",
    "Hacker News - AI tag": "https://hnrss.org/newest?q=artificial+intelligence",
}


def fetch_rss_feed(url: str, source_name: str, days_back: int = 1) -> List[NewsItem]:
    """Fetch news from an RSS feed, filtering by date."""
    items = []
    cutoff_date = datetime.now() - timedelta(days=days_back)

    try:
        feed = feedparser.parse(url)
        for entry in feed.entries:
            # Parse published date
            published = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                published = datetime(*entry.published_parsed[:6])
            elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
                published = datetime(*entry.updated_parsed[:6])

            # Only include items from the previous day
            if published and cutoff_date <= published <= datetime.now():
                items.append(NewsItem(
                    title=entry.title,
                    summary=entry.get('summary', entry.get('description', '')),
                    source=source_name,
                    url=entry.link,
                    published=published
                ))
    except Exception as e:
        print(f"Error fetching {source_name}: {e}")

    return items


def fetch_newsapi(days_back: int = 1) -> List[NewsItem]:
    """Fetch AI news from NewsAPI."""
    api_key = os.getenv('NEWSAPI_KEY')
    if not api_key:
        print("NEWSAPI_KEY not set, skipping NewsAPI")
        return []

    items = []
    yesterday = datetime.now() - timedelta(days=days_back)
    date_str = yesterday.strftime('%Y-%m-%d')

    try:
        response = requests.get(
            'https://newsapi.org/v2/everything',
            params={
                'q': 'artificial intelligence OR AI OR machine learning OR LLM',
                'from': date_str,
                'to': date_str,
                'sortBy': 'publishedAt',
                'apiKey': api_key,
                'language': 'en',
                'pageSize': 50
            }
        )
        data = response.json()

        if data.get('status') == 'ok':
            for article in data.get('articles', []):
                published = datetime.fromisoformat(article['publishedAt'].replace('Z', '+00:00'))
                items.append(NewsItem(
                    title=article['title'],
                    summary=article.get('description', ''),
                    source=article.get('source', {}).get('name', 'NewsAPI'),
                    url=article['url'],
                    published=published.replace(tzinfo=None)
                ))
    except Exception as e:
        print(f"Error fetching NewsAPI: {e}")

    return items


def fetch_all_news(days_back: int = 1) -> List[NewsItem]:
    """Fetch news from all configured sources."""
    all_items = []

    # Fetch from RSS feeds
    for feed_url, source_name in RSS_FEEDS.items():
        print(f"Fetching {source_name}...")
        items = fetch_rss_feed(feed_url, source_name, days_back)
        all_items.extend(items)
        print(f"  Found {len(items)} items from {source_name}")

    # Fetch from NewsAPI
    print("Fetching NewsAPI...")
    newsapi_items = fetch_newsapi(days_back)
    all_items.extend(newsapi_items)
    print(f"  Found {len(newsapi_items)} items from NewsAPI")

    # Remove duplicates by URL
    seen_urls = set()
    unique_items = []
    for item in all_items:
        if item.url not in seen_urls:
            seen_urls.add(item.url)
            unique_items.append(item)

    print(f"\nTotal unique news items: {len(unique_items)}")
    return unique_items


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    news = fetch_all_news(days_back=1)
    print(f"\nFetched {len(news)} news items from the previous day")
    for item in news[:5]:
        print(f"  - [{item.source}] {item.title}")
