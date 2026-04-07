"""Send post variants to Telegram for approval with inline keyboard buttons."""

import json
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.db import get_pending_variants

TELEGRAM_API = "https://api.telegram.org/bot{token}"

PLATFORM_EMOJI = {
    "twitter": "\U0001f426",     # 🐦
    "linkedin": "\U0001f4bc",    # 💼
    "facebook": "\U0001f4d8",    # 📘
    "threads": "\U0001f9f5",     # 🧵
}


def _get_bot_token() -> str:
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise ValueError("TELEGRAM_BOT_TOKEN environment variable is not set")
    return token


def _get_chat_id() -> str:
    chat_id = os.environ.get("TELEGRAM_USER_ID")
    if not chat_id:
        raise ValueError("TELEGRAM_USER_ID environment variable is not set")
    return chat_id


def format_approval_message(platform: str, variants: list[dict]) -> str:
    """Format variants into a readable Telegram message."""
    emoji = PLATFORM_EMOJI.get(platform, "📱")
    header = f"{emoji} {platform.upper()}\n\n"

    lines = []
    for v in variants:
        variant_num = v["variant_id"]
        text = v["text"]
        lines.append(f"{variant_num}. {text}")

    return header + "\n\n".join(lines)


def build_inline_keyboard(variants: list[dict], platform: str, topic: str) -> dict:
    """Build Telegram inline keyboard with approval buttons."""
    buttons = []
    for v in variants:
        buttons.append({
            "text": f"{v['variant_id']}\ufe0f\u20e3",
            "callback_data": f"approve:{v['id']}",
        })

    # Add skip button — use first variant's db_id to reference the topic+platform
    # (callback_data max 64 bytes, so we can't include the full topic)
    first_id = variants[0]["id"] if variants else 0
    buttons.append({
        "text": "\u23ed Skip",
        "callback_data": f"skip:{first_id}",
    })

    return {"inline_keyboard": [buttons]}


def send_approval(topic: str, platform: str) -> dict:
    """Send approval message to Telegram with inline keyboard."""
    variants = get_pending_variants(topic, platform)
    if not variants:
        return {"status": "no_variants", "platform": platform, "topic": topic}

    token = _get_bot_token()
    chat_id = _get_chat_id()
    api_url = TELEGRAM_API.format(token=token)

    message_text = format_approval_message(platform, variants)
    keyboard = build_inline_keyboard(variants, platform, topic)

    response = httpx.post(
        f"{api_url}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": message_text,
            "reply_markup": keyboard,
        },
        timeout=30.0,
    )
    response.raise_for_status()
    result = response.json()

    return {
        "status": "sent",
        "platform": platform,
        "topic": topic,
        "message_id": result.get("result", {}).get("message_id"),
        "variants_count": len(variants),
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python approve.py <topic> <platform>")
        sys.exit(1)

    topic = sys.argv[1]
    platform = sys.argv[2]
    result = send_approval(topic, platform)
    print(json.dumps(result, ensure_ascii=False, indent=2))
