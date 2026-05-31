# 📣 playwright-social-poster

> Post to Reddit, X/Twitter, Discord, Telegram, Hacker News, and Dev.to from a single command — no official API keys required for most platforms.

## Features
- Reddit: auto-post to subreddits with flair selection
- X/Twitter: text + image posts via Playwright (bypasses API rate limits)
- Discord: webhook + browser posting
- Telegram: bot API posting to channels/groups
- Hacker News: Show HN / Ask HN posts
- Dev.to: article publishing via API

## Setup
```bash
pip install playwright requests python-dotenv
playwright install chromium
cp .env.example .env
python social_post_all.py --post post.json
```

## .env
```
REDDIT_USERNAME=your_username
REDDIT_PASSWORD=your_password
TELEGRAM_BOT_TOKEN=your_token
TELEGRAM_CHANNEL=@your_channel
DEVTO_API_KEY=your_key
DISCORD_WEBHOOK=https://discord.com/api/webhooks/...
```

## Post format (`post.json`)
```json
{
  "title": "I built a tool that...",
  "body": "Long description here",
  "url": "https://github.com/...",
  "subreddits": ["Python", "learnpython"],
  "tags": ["python", "automation"]
}
```

## License
MIT © Sabino Gervasio
