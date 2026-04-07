"""Telegram callback handler for approval buttons."""

import json
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.db import approve_variant, get_post_by_id, skip_platform

from nanobot.skills.publish_to_buffer.buffer_client import publish

TELEGRAM_API = "https://api.telegram.org/bot{token}"


def _get_bot_token() -> str:
    return os.environ["TELEGRAM_BOT_TOKEN"]


def answer_callback(callback_query_id: str, text: str) -> None:
    """Send a brief notification to the user."""
    token = _get_bot_token()
    api_url = TELEGRAM_API.format(token=token)
    httpx.post(
        f"{api_url}/answerCallbackQuery",
        json={"callback_query_id": callback_query_id, "text": text},
        timeout=10.0,
    )


def edit_message(chat_id: int, message_id: int, text: str) -> None:
    """Edit the original approval message to show the result."""
    token = _get_bot_token()
    api_url = TELEGRAM_API.format(token=token)
    httpx.post(
        f"{api_url}/editMessageText",
        json={
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
            "parse_mode": "HTML",
        },
        timeout=10.0,
    )


def handle_callback(callback_data: str, callback_query_id: str,
                     chat_id: int, message_id: int) -> dict:
    """Process a Telegram callback from an inline button press.

    Callback data formats:
      - approve:{db_id}         — approve and publish a specific variant
      - skip:{platform}:{topic} — skip all variants for this platform
    """
    parts = callback_data.split(":", maxsplit=2)
    action = parts[0]

    if action == "approve" and len(parts) >= 2:
        post_id = int(parts[1])
        post = approve_variant(post_id)

        if not post:
            answer_callback(callback_query_id, "Post not found")
            return {"status": "error", "reason": "post_not_found"}

        # Publish to Buffer
        try:
            result = publish(post_id)
            status_text = (
                f"✅ Published to {post['platform'].upper()}\n\n"
                f"{post['text'][:200]}"
            )
            answer_callback(callback_query_id, f"Published to {post['platform']}!")
        except Exception as e:
            status_text = (
                f"⚠️ Approved but Buffer publish failed:\n{e}\n\n"
                f"Post ID: {post_id} — retry with publish_to_buffer skill"
            )
            answer_callback(callback_query_id, "Approved (Buffer publish failed)")
            result = {"status": "publish_failed", "error": str(e)}

        edit_message(chat_id, message_id, status_text)
        return result

    elif action == "skip" and len(parts) >= 2:
        # skip:{first_db_id} — look up the post to find topic+platform
        ref_id = int(parts[1])
        ref_post = get_post_by_id(ref_id)
        if ref_post:
            skip_platform(ref_post["topic"], ref_post["platform"])
            platform = ref_post["platform"]
            status_text = f"⏭ Skipped {platform.upper()}"
            edit_message(chat_id, message_id, status_text)
            answer_callback(callback_query_id, f"Skipped {platform}")
            return {"status": "skipped", "platform": platform}
        else:
            answer_callback(callback_query_id, "Post not found")
            return {"status": "error", "reason": "post_not_found"}

    else:
        answer_callback(callback_query_id, "Unknown action")
        return {"status": "error", "reason": "unknown_callback"}
