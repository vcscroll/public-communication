---
name: manage_topics
description: Manage the topic queue — list, add, remove, and get next topic
---

# Manage Topics

CRUD operations on the topic queue stored in SQLite.

## Usage

```bash
python nanobot/skills/manage_topics/topics.py list
python nanobot/skills/manage_topics/topics.py add "<topic>" [theme] [priority]
python nanobot/skills/manage_topics/topics.py next
python nanobot/skills/manage_topics/topics.py done <topic_id>
```

## Commands

- `list` — Show all queued topics with their priority and theme
- `add "<topic>" [theme] [priority]` — Add a new topic (priority: high/medium/low, default: medium)
- `next` — Get and claim the highest-priority topic for processing
- `done <topic_id>` — Mark a topic as completed
