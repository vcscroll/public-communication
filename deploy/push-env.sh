#!/bin/bash
# Securely transfer .env to server (one-time setup)
# Usage: ./deploy/push-env.sh <server-ip>

set -euo pipefail

SERVER=${1:?"Usage: ./deploy/push-env.sh <server-ip>"}
SSH_USER="botuser"

if [ ! -f .env ]; then
    echo "Error: .env file not found in current directory"
    exit 1
fi

echo "Transferring .env to $SSH_USER@$SERVER..."
ssh "$SSH_USER@$SERVER" "mkdir -p ~/public-communication"
scp .env "$SSH_USER@$SERVER:~/public-communication/.env"
echo "Done. Secrets transferred securely."
