"""
Post to LinkedIn using the LinkedIn API.
"""

import os
from typing import Optional


def get_access_token() -> Optional[str]:
    """Get or refresh LinkedIn access token."""
    # For now, use environment variable
    # In production, implement OAuth flow
    return os.getenv('LINKEDIN_ACCESS_TOKEN')


def get_person_urn() -> Optional[str]:
    """Get the person URN for posting."""
    return os.getenv('LINKEDIN_PERSON_URN')


def post_to_linkedin(text: str) -> dict:
    """
    Post text to LinkedIn.

    Args:
        text: The LinkedIn post text

    Returns:
        dict with post details
    """
    import requests

    access_token = get_access_token()
    person_urn = get_person_urn()

    if not access_token:
        raise ValueError("LINKEDIN_ACCESS_TOKEN not set")
    if not person_urn:
        raise ValueError("LINKEDIN_PERSON_URN not set")

    # LinkedIn API endpoint for creating shares
    url = "https://api.linkedin.com/v2/shares"

    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json',
        'x-restli-protocol-version': '2.0.0'
    }

    payload = {
        "owner": person_urn,
        "subject": {
            "subject": "AI News Summary"
        },
        "text": {
            "text": text
        },
        "distribution": {
            "feedDistribution": "MAIN_FEED",
            "targetEntities": [],
            "thirdPartyDistributionChannels": []
        }
    }

    response = requests.post(url, json=payload, headers=headers)

    if response.status_code not in [200, 201]:
        raise Exception(f"LinkedIn API error: {response.status_code} - {response.text}")

    result = response.json()
    return {
        "status": "success",
        "post_id": result.get('id', 'unknown'),
        "response": result
    }


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    test_post = "Test post from LinkedIn Automation API"
    try:
        result = post_to_linkedin(test_post)
        print(f"Posted successfully! Post ID: {result['post_id']}")
    except Exception as e:
        print(f"Failed to post: {e}")
