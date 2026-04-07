---
name: generate_variants
description: Generate platform-specific social media post variants for a given topic
---

# Generate Variants

Generates 3 content variants for a specific social media platform based on topic and platform configuration.

## Usage

```bash
python nanobot/skills/generate_variants/generate.py <topic> <platform>
```

- `topic` — The topic or theme to write about (in Ukrainian)
- `platform` — One of: twitter, linkedin, facebook, threads

## What It Does

1. Loads the platform config from `config/platforms/{platform}.yml`
2. Reads the prompt template from `prompts/generate.md`
3. Merges topic + platform constraints into the prompt
4. Calls Claude API to generate 3 variants
5. Validates each variant against platform constraints (length, hashtags)
6. Stores variants in SQLite database
7. Returns JSON with 4 variants

## Output Format

```json
{
  "topic": "...",
  "platform": "twitter",
  "variants": [
    {"id": 1, "text": "...", "hashtags": ["..."], "db_id": 42},
    {"id": 2, "text": "...", "hashtags": ["..."], "db_id": 43},
    {"id": 3, "text": "...", "hashtags": ["..."], "db_id": 44},
    {"id": 4, "text": "...", "hashtags": ["..."], "db_id": 45}
  ]
}
```
