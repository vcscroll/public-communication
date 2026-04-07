#!/bin/bash
# SQLite backup script
# Add to crontab: 0 3 * * * /home/botuser/public-communication/deploy/backup-db.sh
#
# Usage: ./deploy/backup-db.sh

set -euo pipefail

CONTAINER="public-communication-bot"
BACKUP_DIR="/home/botuser/backups"

mkdir -p "$BACKUP_DIR"

echo "Backing up SQLite database..."
docker exec "$CONTAINER" sqlite3 /app/data/posts.db ".backup /app/data/posts-backup.db"
docker cp "$CONTAINER:/app/data/posts-backup.db" "$BACKUP_DIR/posts-$(date +%Y%m%d).db"

# Keep last 30 days
find "$BACKUP_DIR" -name "posts-*.db" -mtime +30 -delete

echo "Backup saved to $BACKUP_DIR/posts-$(date +%Y%m%d).db"
