"""Buffer GraphQL API client for publishing social media posts."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Optional

import httpx
import yaml

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.db import get_post_by_id, mark_published

BUFFER_API_URL = "https://api.buffer.com"
PLATFORMS_DIR = PROJECT_ROOT / "config" / "platforms"

# Map platform names to Buffer channel service names
PLATFORM_TO_SERVICE = {
    "twitter": "twitter",
    "linkedin": "linkedin",
    "facebook": "facebook",
    "threads": "threads",
}


def _get_token() -> str:
    token = os.environ.get("BUFFER_ACCESS_TOKEN")
    if not token:
        raise ValueError("BUFFER_ACCESS_TOKEN environment variable is not set")
    return token


def _get_org_id() -> str:
    org_id = os.environ.get("BUFFER_ORGANIZATION_ID")
    if not org_id:
        raise ValueError("BUFFER_ORGANIZATION_ID environment variable is not set")
    return org_id


def _get_channel_id(platform: str) -> str:
    """Read buffer_channel_id from platform config."""
    path = PLATFORMS_DIR / f"{platform}.yml"
    with open(path) as f:
        config = yaml.safe_load(f)
    channel_id = config.get("buffer_channel_id", "")
    if not channel_id or channel_id.startswith("REPLACE_"):
        raise ValueError(
            f"Buffer channel ID not configured for {platform}. "
            f"Update config/platforms/{platform}.yml with buffer_channel_id"
        )
    return channel_id


def _graphql(query: str, variables: Optional[dict] = None) -> dict:
    """Execute a GraphQL query against Buffer API."""
    token = _get_token()
    payload = {"query": query}
    if variables:
        payload["variables"] = variables

    response = httpx.post(
        BUFFER_API_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=30.0,
    )
    response.raise_for_status()
    data = response.json()

    if "errors" in data:
        raise RuntimeError(f"Buffer GraphQL error: {data['errors']}")

    return data.get("data", {})


def get_channels() -> list[dict]:
    """List all connected Buffer channels."""
    query = """
    {
        account {
            organizations {
                id
                channels {
                    id
                    name
                    service
                }
            }
        }
    }
    """
    data = _graphql(query)
    orgs = data.get("account", {}).get("organizations", [])
    channels = []
    for org in orgs:
        for ch in org.get("channels", []):
            ch["organizationId"] = org["id"]
            channels.append(ch)
    return channels


def create_idea(text: str, platform: Optional[str] = None) -> dict:
    """Create a content idea (draft) in Buffer."""
    org_id = _get_org_id()
    content: dict = {"text": text}
    if platform:
        service = PLATFORM_TO_SERVICE.get(platform, platform)
        content["services"] = [service]

    query = """
    mutation CreateIdea($input: CreateIdeaInput!) {
        createIdea(input: $input) {
            ... on Idea {
                id
                content {
                    title
                    text
                }
            }
        }
    }
    """
    data = _graphql(query, {
        "input": {
            "organizationId": org_id,
            "content": content,
        }
    })
    return data.get("createIdea", {})


def publish_to_channel(channel_id: str, text: str) -> dict:
    """Publish a post directly to a Buffer channel."""
    query = """
    mutation CreatePost($input: CreatePostInput!) {
        createPost(input: $input) {
            ... on PostActionSuccess {
                post {
                    id
                    text
                    publishedAt
                }
            }
            ... on MutationError {
                message
            }
        }
    }
    """
    data = _graphql(query, {
        "input": {
            "channelId": channel_id,
            "schedulingType": "automatic",
            "mode": "shareNow",
            "text": text,
        }
    })
    return data.get("createPost", {})


def publish(post_db_id: int) -> dict:
    """Publish an approved post to Buffer."""
    post = get_post_by_id(post_db_id)
    if not post:
        raise ValueError(f"Post {post_db_id} not found")

    if post["status"] not in ("approved", "pending"):
        raise ValueError(
            f"Post {post_db_id} has status '{post['status']}', expected 'approved'"
        )

    channel_id = _get_channel_id(post["platform"])

    # Build post text with hashtags
    text = post["text"]
    hashtags = json.loads(post["hashtags"]) if post["hashtags"] else []
    if hashtags:
        hashtag_str = " ".join(f"#{tag.lstrip('#')}" for tag in hashtags)
        text = f"{text}\n\n{hashtag_str}"

    result = publish_to_channel(channel_id, text)

    # Mark as published in DB
    mark_published(post_db_id)

    return {
        "status": "published",
        "post_id": post_db_id,
        "platform": post["platform"],
        "buffer_result": result,
        "text_preview": text[:100] + "..." if len(text) > 100 else text,
    }


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv(PROJECT_ROOT / ".env")

    if len(sys.argv) < 2:
        print("Usage:")
        print("  python buffer_client.py channels    # list connected channels")
        print("  python buffer_client.py publish <post_db_id>")
        print("  python buffer_client.py idea <text>  # create draft idea")
        sys.exit(1)

    command = sys.argv[1]

    if command == "channels":
        channels = get_channels()
        print(json.dumps(channels, indent=2))

    elif command == "publish":
        if len(sys.argv) < 3:
            print("Usage: python buffer_client.py publish <post_db_id>")
            sys.exit(1)
        result = publish(int(sys.argv[2]))
        print(json.dumps(result, ensure_ascii=False, indent=2))

    elif command == "idea":
        if len(sys.argv) < 3:
            print("Usage: python buffer_client.py idea <text>")
            sys.exit(1)
        text = sys.argv[2]
        result = create_idea(text)
        print(json.dumps(result, ensure_ascii=False, indent=2))

    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
