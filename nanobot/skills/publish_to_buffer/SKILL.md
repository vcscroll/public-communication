---
name: publish_to_buffer
description: Publish approved social media posts to Buffer API
---

# Publish to Buffer

Publishes an approved post variant to the corresponding social media platform via Buffer API.

## Usage

```bash
python nanobot/skills/publish_to_buffer/buffer_client.py publish <post_db_id>
python nanobot/skills/publish_to_buffer/buffer_client.py profiles
```

## Commands

- `publish <post_db_id>` — Publish an approved post by its database ID. Reads the post text and platform from the DB, looks up the Buffer profile ID from platform config, and publishes.
- `profiles` — List all connected Buffer profiles (useful for finding profile IDs).

## Environment

Requires `BUFFER_ACCESS_TOKEN` environment variable.
