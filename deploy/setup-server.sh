#!/bin/bash
# Run on a fresh DigitalOcean droplet as root
# Usage: ssh root@<server-ip> < deploy/setup-server.sh

set -euo pipefail

echo "=== Updating system ==="
apt-get update && apt-get upgrade -y

echo "=== Installing Docker ==="
curl -fsSL https://get.docker.com | sh

echo "=== Installing Docker Compose plugin ==="
apt-get install -y docker-compose-plugin

echo "=== Creating bot user ==="
useradd -m -s /bin/bash botuser || echo "User botuser already exists"
usermod -aG docker botuser

echo "=== Enabling Docker on boot ==="
systemctl enable docker

echo "=== Configuring firewall ==="
ufw default deny incoming
ufw default allow outgoing
ufw allow ssh
ufw --force enable

echo "=== Server ready ==="
echo "Next steps:"
echo "  1. Copy SSH key: ssh-copy-id botuser@$(hostname -I | awk '{print $1}')"
echo "  2. Transfer secrets: ./deploy/push-env.sh <server-ip>"
echo "  3. Deploy: ./deploy/deploy.sh <server-ip>"
