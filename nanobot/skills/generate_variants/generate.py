"""Generate platform-specific social media post variants using Claude API."""

import json
import os
import sys
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.db import store_variants

PLATFORMS_DIR = PROJECT_ROOT / "config" / "platforms"
PROMPT_TEMPLATE = PROJECT_ROOT / "prompts" / "generate.md"
ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"


def load_platform_config(platform: str) -> dict:
    """Load platform YAML config."""
    path = PLATFORMS_DIR / f"{platform}.yml"
    if not path.exists():
        raise FileNotFoundError(f"Platform config not found: {path}")
    with open(path) as f:
        return yaml.safe_load(f)


def load_prompt_template() -> str:
    """Load the generation prompt template."""
    with open(PROMPT_TEMPLATE) as f:
        return f.read()


def build_prompt(topic: str, config: dict) -> str:
    """Merge topic and platform config into the prompt template."""
    template = load_prompt_template()

    replacements = {
        "{{topic}}": topic,
        "{{platform.platform}}": config.get("platform", ""),
        "{{platform.constraints}}": yaml.dump(
            config.get("constraints", {}), allow_unicode=True, default_flow_style=False
        ).strip(),
        "{{platform.tone}}": yaml.dump(
            config.get("tone", {}), allow_unicode=True, default_flow_style=False
        ).strip(),
        "{{platform.structure}}": yaml.dump(
            config.get("structure", []), allow_unicode=True, default_flow_style=False
        ).strip(),
        "{{platform.examples}}": "\n---\n".join(
            config.get("examples", [])
        ),
        "{{platform.avoid}}": ", ".join(config.get("avoid", [])),
    }

    for key, value in replacements.items():
        template = template.replace(key, str(value))

    return template


def call_claude(prompt: str) -> dict:
    """Call Anthropic Messages API and return parsed variants."""
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise ValueError("ANTHROPIC_API_KEY environment variable is not set")

    response = httpx.post(
        ANTHROPIC_API_URL,
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": "claude-sonnet-4-6",
            "max_tokens": 2048,
            "messages": [
                {"role": "user", "content": prompt}
            ],
        },
        timeout=60.0,
    )
    response.raise_for_status()

    data = response.json()
    text = data["content"][0]["text"]

    # Extract JSON from response (handle markdown code blocks)
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    return json.loads(text.strip())


def validate_variants(variants: list[dict], config: dict) -> list[dict]:
    """Validate variants against platform constraints."""
    max_length = config.get("constraints", {}).get("max_length", 10000)
    validated = []
    for v in variants:
        text = v.get("text", "")
        if len(text) > max_length:
            # Truncate with ellipsis if too long
            v["text"] = text[: max_length - 3] + "..."
            v["truncated"] = True
        validated.append(v)
    return validated


def generate(topic: str, platform: str) -> dict:
    """Main entry point: generate variants for a topic + platform."""
    config = load_platform_config(platform)
    prompt = build_prompt(topic, config)
    result = call_claude(prompt)

    variants = result.get("variants", [])
    variants = validate_variants(variants, config)

    # Store in database
    db_ids = store_variants(topic, platform, variants)
    for v, db_id in zip(variants, db_ids):
        v["db_id"] = db_id

    return {
        "topic": topic,
        "platform": platform,
        "variants": variants,
    }


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python generate.py <topic> <platform>")
        print("Platforms: twitter, linkedin, facebook, threads")
        sys.exit(1)

    topic = sys.argv[1]
    platform = sys.argv[2]
    result = generate(topic, platform)
    print(json.dumps(result, ensure_ascii=False, indent=2))
