#!/bin/bash
set -e

# Write nanobot config with resolved env vars to ~/.nanobot/config.json
mkdir -p /root/.nanobot

cat > /root/.nanobot/config.json << EOF
{
  "agents": {
    "defaults": {
      "model": "anthropic/claude-sonnet-4-6",
      "workspace": "/app"
    }
  },
  "providers": {
    "anthropic": {
      "apiKey": "${ANTHROPIC_API_KEY}"
    }
  },
  "channels": {
    "telegram": {
      "enabled": true,
      "token": "${TELEGRAM_BOT_TOKEN}",
      "allowFrom": ["${TELEGRAM_USER_ID}"],
      "streaming": false
    }
  },
  "tools": {
    "exec": {
      "enable": true
    }
  }
}
EOF

# Write .env file so Python scripts can load it via dotenv
cat > /app/.env << ENVEOF
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN}
TELEGRAM_USER_ID=${TELEGRAM_USER_ID}
BUFFER_ACCESS_TOKEN=${BUFFER_ACCESS_TOKEN}
BUFFER_ORGANIZATION_ID=${BUFFER_ORGANIZATION_ID}
ENVEOF

# Copy our SOUL.md to workspace root (nanobot reads /app/SOUL.md since workspace=/app)
cp /app/nanobot/SOUL.md /app/SOUL.md

# Symlink skills to workspace root so nanobot discovers them at /app/skills/
ln -sfn /app/nanobot/skills /app/skills

# Also symlink to ~/.nanobot for good measure
ln -sf /app/nanobot/SOUL.md /root/.nanobot/SOUL.md

echo "Config written to /root/.nanobot/config.json"
exec nanobot gateway
