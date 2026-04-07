"""SQLite database layer for post history and topic queue."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "posts.db"
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "db" / "schema.sql"


def _get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create tables if they don't exist."""
    conn = _get_conn()
    with open(SCHEMA_PATH) as f:
        conn.executescript(f.read())
    conn.close()


def store_variants(
    topic: str, platform: str, variants: list[dict]
) -> list[int]:
    """Insert generated variants with status=pending. Returns list of row IDs."""
    conn = _get_conn()
    ids = []
    for v in variants:
        cursor = conn.execute(
            "INSERT INTO posts (topic, platform, variant_id, text, hashtags, status) "
            "VALUES (?, ?, ?, ?, ?, 'pending')",
            (
                topic,
                platform,
                v["id"],
                v["text"],
                json.dumps(v.get("hashtags", []), ensure_ascii=False),
            ),
        )
        ids.append(cursor.lastrowid)
    conn.commit()
    conn.close()
    return ids


def approve_variant(post_id: int) -> Optional[dict]:
    """Mark a post as approved and return its data."""
    conn = _get_conn()
    conn.execute("UPDATE posts SET status = 'approved' WHERE id = ?", (post_id,))
    conn.commit()
    row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def mark_published(post_id: int) -> None:
    """Mark a post as published with timestamp."""
    conn = _get_conn()
    conn.execute(
        "UPDATE posts SET status = 'published', published_at = ? WHERE id = ?",
        (datetime.utcnow().isoformat(), post_id),
    )
    conn.commit()
    conn.close()


def skip_platform(topic: str, platform: str) -> None:
    """Mark all pending variants for a topic+platform as skipped."""
    conn = _get_conn()
    conn.execute(
        "UPDATE posts SET status = 'skipped' WHERE topic = ? AND platform = ? AND status = 'pending'",
        (topic, platform),
    )
    conn.commit()
    conn.close()


def get_pending_variants(topic: str, platform: str) -> list[dict]:
    """Get pending variants for a topic+platform."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM posts WHERE topic = ? AND platform = ? AND status = 'pending' ORDER BY variant_id",
        (topic, platform),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_post_by_id(post_id: int) -> Optional[dict]:
    """Get a single post by ID."""
    conn = _get_conn()
    row = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_post_history(limit: int = 20) -> list[dict]:
    """Get recent published posts."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM posts WHERE status = 'published' ORDER BY published_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# --- Topic queue ---


def add_topic_to_queue(topic: str, theme: str = "", priority: str = "medium") -> int:
    """Add a topic to the queue. Returns row ID."""
    conn = _get_conn()
    cursor = conn.execute(
        "INSERT INTO topic_queue (topic, theme, priority) VALUES (?, ?, ?)",
        (topic, theme, priority),
    )
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def next_topic() -> Optional[dict]:
    """Get and claim the highest-priority queued topic."""
    priority_order = {"high": 0, "medium": 1, "low": 2}
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM topic_queue WHERE status = 'queued' ORDER BY created_at ASC"
    ).fetchall()
    conn.close()

    if not rows:
        return None

    sorted_rows = sorted(rows, key=lambda r: priority_order.get(r["priority"], 1))
    top = sorted_rows[0]

    conn = _get_conn()
    conn.execute(
        "UPDATE topic_queue SET status = 'processing' WHERE id = ?", (top["id"],)
    )
    conn.commit()
    conn.close()
    return dict(top)


def mark_topic_done(topic_id: int) -> None:
    """Mark a topic as done."""
    conn = _get_conn()
    conn.execute(
        "UPDATE topic_queue SET status = 'done' WHERE id = ?", (topic_id,)
    )
    conn.commit()
    conn.close()


def list_queued_topics() -> list[dict]:
    """List all queued topics."""
    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM topic_queue WHERE status = 'queued' ORDER BY created_at ASC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# Auto-initialize on import
init_db()
