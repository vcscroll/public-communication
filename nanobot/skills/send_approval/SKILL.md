---
name: send_approval
description: Send generated post variants to Telegram for user approval with inline buttons
---

# Send Approval

Sends generated variants to a Telegram chat as a formatted message with inline keyboard buttons for approval.

## Usage

```bash
python nanobot/skills/send_approval/approve.py <topic> <platform>
```

Reads pending variants from the database for the given topic+platform, formats them into a Telegram message, and sends it with inline buttons (1/2/3/skip).

## Message Format

```
🐦 TWITTER

1. [variant text]

2. [variant text]

3. [variant text]

4. [variant text]

[1️⃣] [2️⃣] [3️⃣] [4️⃣] [⏭ Skip]
```

## Callback Data Format

Button callbacks use the format: `approve:{db_id}` or `skip:{platform}:{topic}`
