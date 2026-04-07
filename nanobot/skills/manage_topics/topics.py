"""Topic queue management CLI."""

import json
import sys
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
load_dotenv(PROJECT_ROOT / ".env")

from src.db import add_topic_to_queue, list_queued_topics, mark_topic_done, next_topic


def cmd_list() -> None:
    """List all queued topics."""
    topics = list_queued_topics()
    if not topics:
        print("Queue is empty.")
        return

    print(f"{'ID':<5} {'Priority':<10} {'Theme':<20} {'Topic'}")
    print("-" * 70)
    for t in topics:
        print(f"{t['id']:<5} {t['priority']:<10} {t.get('theme', ''):<20} {t['topic']}")


def cmd_add(topic: str, theme: str = "", priority: str = "medium") -> None:
    """Add a topic to the queue."""
    if priority not in ("high", "medium", "low"):
        print(f"Invalid priority: {priority}. Use high/medium/low.")
        sys.exit(1)
    row_id = add_topic_to_queue(topic, theme, priority)
    print(json.dumps({"status": "added", "id": row_id, "topic": topic, "priority": priority}))


def cmd_next() -> None:
    """Get the next topic to process."""
    topic = next_topic()
    if not topic:
        print("No topics in queue.")
        return
    print(json.dumps(dict(topic), ensure_ascii=False, indent=2))


def cmd_done(topic_id: int) -> None:
    """Mark a topic as done."""
    mark_topic_done(topic_id)
    print(json.dumps({"status": "done", "id": topic_id}))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage:")
        print('  python topics.py list')
        print('  python topics.py add "<topic>" [theme] [priority]')
        print('  python topics.py next')
        print('  python topics.py done <topic_id>')
        sys.exit(1)

    command = sys.argv[1]

    if command == "list":
        cmd_list()
    elif command == "add":
        if len(sys.argv) < 3:
            print('Usage: python topics.py add "<topic>" [theme] [priority]')
            sys.exit(1)
        topic = sys.argv[2]
        theme = sys.argv[3] if len(sys.argv) > 3 else ""
        priority = sys.argv[4] if len(sys.argv) > 4 else "medium"
        cmd_add(topic, theme, priority)
    elif command == "next":
        cmd_next()
    elif command == "done":
        if len(sys.argv) < 3:
            print("Usage: python topics.py done <topic_id>")
            sys.exit(1)
        cmd_done(int(sys.argv[2]))
    else:
        print(f"Unknown command: {command}")
        sys.exit(1)
