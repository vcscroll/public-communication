# Public Communication

**Nanobot + Claude API + Buffer — self-hosted on DigitalOcean**

---

## 1. Problem

Manual cross-posting across Twitter/X, Facebook, Threads, LinkedIn is repetitive. Each platform has different tone, length, and format requirements. No existing tool generates platform-adapted variants and handles approval + publishing in one pipeline or heavy orchestration.

## 2. Solution

A lightweight Node.js service (Nanobot framework) running on DigitalOcean VPS that:

1. Generates platform-specific post variants via Claude API
2. Sends variants to Telegram for approval
3. Publishes approved variant to all platforms via Buffer API

## 3. Architecture

```
┌─────────────┐     ┌──────────────┐     ┌──────────┐     ┌────────┐
│  Trigger    │────▶│  Claude API  │────▶│ Telegram  │────▶│ Buffer │
│(cron/or via |     |              |     |           |     |        |
|  telegram)  │     │  (generate)  │     │ (approve) │     │ (post) │
└─────────────┘     └──────────────┘     └──────────┘     └────────┘

Trigger options:
  - cron job (daily)
  - Telegram command: /post <topic>
  - HTTP webhook
```

## 4. Components

### 4.1 Nanobot Agent (`/agents/content-pipeline.yml`)

Single agent config that defines:
- System prompt for content generation
- Tools: `generate_variants`, `send_approval`, `publish_to_buffer`
- Model: `claude-opus-4-6`

### 4.2 Platform Configs (`/config/platforms/`)

One YAML file per platform. This is the core of content quality control.

```yaml
# config/platforms/twitter.yml
platform: twitter
buffer_profile_id: "xxxxx"
constraints:
  max_length: 280
  hashtags: 1-3
  media: optional
  threads: false           # single tweet, no threads
tone:
  voice: "direct, sharp, opinionated"
  language: "uk"           # Ukrainian
  formality: low
  humor: allowed
  emoji: minimal
examples:
  - "OKR — це не про цілі. Це про систему виконання. Різниця — як між картою і GPS."
  - "Кожен наказ без метрики — це побажання. Кожна метрика без власника — це статистика."
avoid:
  - corporate jargon
  - passive voice
  - threads longer than 1 tweet
```

```yaml
# config/platforms/linkedin.yml
platform: linkedin
buffer_profile_id: "yyyyy"
constraints:
  max_length: 3000
  hashtags: 3-5
  media: recommended
tone:
  voice: "analytical, professional, thought-leadership"
  language: "uk"
  formality: high
  humor: rare
  emoji: none
structure:
  - hook (1 line, bold statement)
  - context (2-3 sentences)
  - insight (core value)
  - call-to-action (question or link)
examples:
  - |
    Чому 80% OKR-впроваджень провалюються?
    
    Не через методологію. Через ілюзію, що цілепокладання = управління.
    
    OKR працює лише як частина системи: Delivery Unit + PDCA + зворотній зв'язок.
    
    Які системні бар'єри ви бачите у своїх організаціях?
avoid:
  - clickbait hooks
  - "I'm humbled to announce"
  - listicles without depth
```

```yaml
# config/platforms/facebook.yml
platform: facebook
buffer_profile_id: "zzzzz"
constraints:
  max_length: 2000
  hashtags: 0-2
  media: optional
tone:
  voice: "conversational, accessible, educational"
  language: "uk"
  formality: medium
  humor: welcome
  emoji: moderate
```

```yaml
# config/platforms/threads.yml
platform: threads
buffer_profile_id: "wwwww"
constraints:
  max_length: 500
  hashtags: 0-1
  media: optional
tone:
  voice: "casual, punchy, provocative"
  language: "uk"
  formality: low
  humor: encouraged
  emoji: allowed
```

### 4.3 Topics Config (`/config/topics.yml`)

```yaml
# Content themes and recurring topics
themes:
  - id: okr
    name: "OKR та результативне управління"
    keywords: [okr, kpi, objectives, key results, delivery]
  - id: defense_reform
    name: "Трансформація оборонного сектору"
    keywords: [mod, ministry of defense, reform, digitization]
  - id: civic_tech
    name: "Civic Tech та прозорість"
    keywords: [hromada, transparency, open data, governance]

# Topic queue — filled manually or via RSS/news
queue:
  - topic: "Чому OKR без CFR — це половина системи"
    theme: okr
    priority: high
  - topic: "Delivery Unit як механізм виконання стратегії"
    theme: okr
    priority: medium
```

### 4.4 Generation Prompt Template (`/prompts/generate.md`)

```markdown
You are a social media content strategist.

TOPIC: {{topic}}
THEME CONTEXT: {{theme.name}}

PLATFORM: {{platform.platform}}
CONSTRAINTS: {{platform.constraints}}
TONE: {{platform.tone}}
STRUCTURE: {{platform.structure}}
EXAMPLES: {{platform.examples}}
AVOID: {{platform.avoid}}

Generate exactly 3 variants of a post for this platform.
Return ONLY valid JSON:
{
  "variants": [
    { "id": 1, "text": "...", "hashtags": ["..."] },
    { "id": 2, "text": "...", "hashtags": ["..."] },
    { "id": 3, "text": "...", "hashtags": ["..."] }
  ]
}
```

## 5. Approval Flow

```
1. Cron fires or user sends /post <topic> to Telegram bot or user uses command in telegram to start generation (user can choose for which platfrom is generated)
2. For each platform in /config/platforms/:
   - Load platform config
   - Call Claude API with merged prompt
   - Store 3 variants in memory/SQLite
3. Send Telegram message:
   ┌────────────────────────────────────┐
   │ 🐦 TWITTER                         │
   │                                    │
   │ 1. [variant text]                  │
   │ 2. [variant text]                  │
   │ 3. [variant text]                  │
   │                                    │
   │ [1️⃣] [2️⃣] [3️⃣] [skip]            │
   ├────────────────────────────────────┤
   │ 💼 LINKEDIN                        │
   │ ...                                │
   │ [1️⃣] [2️⃣] [3️⃣] [skip]            │
   └────────────────────────────────────┘

4. User taps button → callback triggers Buffer publish
5. Confirmation message sent back
```

## 6. File Structure

```
public-communication/
├── agents/
│   └── content-pipeline.yml    # Nanobot agent definition
├── config/
│   ├── platforms/
│   │   ├── twitter.yml
│   │   ├── linkedin.yml
│   │   ├── facebook.yml
│   │   └── threads.yml
│   ├── topics.yml
│   └── buffer.yml              # Buffer API credentials + profile IDs
├── prompts/
│   └── generate.md             # Prompt template
├── src/
│   ├── index.ts                # Entry point, cron setup
│   ├── generator.ts            # Claude API calls, prompt merging
│   ├── telegram.ts             # Bot, inline keyboards, callbacks
│   ├── buffer.ts               # Buffer API client
│   └── db.ts                   # SQLite: topics queue, post history
├── .env                        # API keys (CLAUDE_API_KEY, BUFFER_TOKEN, TELEGRAM_BOT_TOKEN)
├── package.json
└── Dockerfile                  # For DigitalOcean deployment
```

## 7. Tech Stack

| Component       | Choice                     | Reason                          |
|-----------------|----------------------------|---------------------------------|
| Runtime         | Node.js 20+               | Nanobot requirement             |
| Framework       | Nanobot                    | Lightweight agent orchestration |
| AI              | Claude API (Sonnet)        | Cost-efficient, high quality    |
| Publishing      | Buffer API                 | Multi-platform, queue, drafts   |
| Approval UI     | Telegram Bot API           | Inline buttons, free, stable    |
| Storage         | SQLite                     | Post history, topic queue       |
| Deployment      | Docker on DigitalOcean VPS | Already provisioned             |
| Process manager | systemd or Docker Compose  | Auto-restart                    |

## 8. API Dependencies

| Service    | Auth               | Free tier                  |
|------------|--------------------|-----------------------------|
| Claude API | API key (header)   | Pay-per-token (~$2-5/mo)   |
| Buffer     | OAuth2 / token     | 3 channels free             |
| Telegram   | Bot token          | Unlimited, free             |

## 9. Setup Sequence

```bash
# 1. Buffer
#    - Sign up → connect platforms → create app → get access_token
#    - GET /profiles.json → copy profile_ids to config/buffer.yml

# 2. Telegram
#    - @BotFather → /newbot → copy token to .env

# 3. Claude API
#    - console.anthropic.com → create API key → .env

# 4. Deploy
git clone <repo> ~/public-communication
cd ~/public-communication
cp .env.example .env
# fill in API keys
docker compose up -d

# 5. Test
# Send /post "OKR без CFR" to your Telegram bot
```

## 10. Future Extensions

- **Analytics feedback loop**: Buffer analytics → adjust tone configs
- **Image generation**: Nano Banana Pro integration for media attachments
- **A/B tracking**: log which variant numbers get picked → refine prompts
- **Multi-language**: add `language` field per platform config for EN/UK variants
