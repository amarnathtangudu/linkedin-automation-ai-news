"""
Summarize AI news and generate LinkedIn-ready posts using Claude.
"""

import os
from typing import List, Dict
from anthropic import Anthropic
from news_fetcher import NewsItem


SYSTEM_PROMPT = """You are an AI news curator for LinkedIn. Your job is to:
1. Summarize the key AI news from the provided articles
2. Create an engaging, professional LinkedIn post
3. Keep it concise but informative
4. Include relevant hashtags
5. Make it sound natural and conversational, not robotic

Format the post with:
- A catchy opening hook
- 3-5 key news items with brief explanations
- A closing thought or call-to-action
- 3-5 relevant hashtags at the end

Keep the total post under 1300 characters (LinkedIn limit)."""


def generate_linkedin_post(news_items: List[NewsItem], api_key: str) -> Dict[str, str]:
    """
    Generate a LinkedIn post from news items using Claude.

    Returns a dict with:
        - 'summary': Brief summary of the news
        - 'linkedin_post': The formatted LinkedIn post
        - 'news_used': List of titles included in the post
    """
    client = Anthropic(api_key=api_key)

    # Prepare news context
    news_context = "\n\n".join([
        f"Title: {item.title}\nSource: {item.source}\nSummary: {item.summary[:500]}"
        for item in news_items[:15]  # Limit to top 15 to avoid token limits
    ])

    user_prompt = f"""Here are today's AI news articles from the past 24 hours:

{news_context}

Please create a LinkedIn post summarizing these AI news items.
Focus on the most important/interesting developments.
For each news item you include, mention the source.

Respond in this exact JSON format:
{{
    "summary": "One paragraph overview of today's AI news",
    "linkedin_post": "The full LinkedIn post text",
    "news_used": ["Title 1", "Title 2", ...]
}}"""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-5-20250929",
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}]
        )

        # Parse response - Claude often wraps JSON in markdown
        content = response.content[0].text
        import json
        import re

        # Extract JSON from markdown code blocks if present
        json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL)
        if json_match:
            content = json_match.group(1)
        else:
            # Try to find raw JSON
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)

        result = json.loads(content)
        return result

    except Exception as e:
        print(f"Error generating post: {e}")
        return {
            'summary': 'Error generating summary',
            'linkedin_post': f"Error: {str(e)}",
            'news_used': []
        }


def create_daily_summary(news_items: List[NewsItem]) -> Dict[str, str]:
    """Main entry point - generates LinkedIn post from news items."""
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY not set in environment")

    return generate_linkedin_post(news_items, api_key)


if __name__ == "__main__":
    from dotenv import load_dotenv
    from news_fetcher import fetch_all_news

    load_dotenv()

    # Test with fetched news
    print("Fetching news...")
    news = fetch_all_news(days_back=1)

    if news:
        print(f"\nGenerating LinkedIn post from {len(news)} news items...")
        result = create_daily_summary(news)
        print("\n--- Generated LinkedIn Post ---\n")
        print(result['linkedin_post'])
    else:
        print("No news items to summarize")
