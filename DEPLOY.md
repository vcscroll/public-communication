# Deploy to DigitalOcean

## Prerequisites

- DigitalOcean account with SSH key added
- `.env` file with all API keys filled in

## 1. Create Droplet

- **Image:** Ubuntu 24.04 LTS
- **Size:** Basic $6/mo (1 vCPU, 1 GB RAM)
- **Region:** Frankfurt or Amsterdam
- **Auth:** SSH key

## 2. Provision Server (once, as root)

```bash
ssh root@<SERVER_IP> < deploy/setup-server.sh
```

Then copy your SSH key for the bot user:

```bash
ssh-copy-id botuser@<SERVER_IP>
```

## 3. Transfer Secrets (once)

```bash
./deploy/push-env.sh <SERVER_IP>
```

## 4. Deploy

```bash
./deploy/deploy.sh <SERVER_IP>
```

## 5. Verify

Send `/post "Test topic"` to `@VisiNanoBot` in Telegram.

## 6. Set Up Daily Backup (on server)

```bash
ssh botuser@<SERVER_IP>
crontab -e
# Add: 0 3 * * * /home/botuser/public-communication/deploy/backup-db.sh
```

## Common Commands

```bash
# Logs
ssh botuser@<SERVER_IP> 'cd ~/public-communication && docker compose logs -f'

# Restart
ssh botuser@<SERVER_IP> 'cd ~/public-communication && docker compose restart'

# Redeploy after code changes
./deploy/deploy.sh <SERVER_IP>
```
