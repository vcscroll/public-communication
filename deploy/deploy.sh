#!/bin/bash
# Deploy to DigitalOcean from local machine
# Usage: ./deploy/deploy.sh <server-ip>

set -euo pipefail

SERVER=${1:?"Usage: ./deploy/deploy.sh <server-ip>"}
SSH_USER="botuser"
REMOTE_DIR="~/public-communication"

echo "=== Syncing project to $SERVER ==="
rsync -avz --delete \
    --exclude '.git' \
    --exclude '.env' \
    --exclude 'data/' \
    --exclude 'memory/' \
    --exclude '__pycache__' \
    --exclude '*.db' \
    --exclude '*.pyc' \
    --exclude '.venv' \
    ./ "$SSH_USER@$SERVER:$REMOTE_DIR/"

echo "=== Building and starting container ==="
ssh "$SSH_USER@$SERVER" << REMOTE
cd $REMOTE_DIR
docker compose down || true
docker compose build --no-cache
docker compose up -d
echo ""
echo "=== Container status ==="
docker compose ps
echo ""
echo "=== Recent logs ==="
docker compose logs --tail 20
REMOTE

echo ""
echo "=== Deployed successfully ==="
echo "Monitor: ssh $SSH_USER@$SERVER 'cd $REMOTE_DIR && docker compose logs -f'"
