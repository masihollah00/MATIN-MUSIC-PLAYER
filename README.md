# 🎧 MATIN MUSIC PLAYER

**PREMIUM TELEGRAM GROUP MUSIC CONTROL**

A Persian-first Telegram music-bot control panel with group queues, favorites, moderation controls, owner tools, subscription-plan display, and basic anti-flood protection.

## ✨ Features currently implemented
- 🎵 Persistent per-group request queues (SQLite)
- 📚 Queue display and request removal
- ⭐ Per-user favorites
- 👮 Group-admin controls to clear queues and enable/disable requests
- 👑 Owner-only dashboard and usage statistics
- 🛡 Basic per-user/per-chat anti-flood limiter
- 💎 Subscription menu with five displayed plans
- 💬 Selected-plan handoff to the configured Telegram support account
- 🧹 Input validation and HTML escaping for user-supplied titles
- 📱 Persian messages with rich Telegram HTML formatting and colorful emoji layouts

## 💎 Subscription prices
- One year: 840,000 toman
- Six months: 420,000 toman
- Three months: 210,000 toman
- Two months: 140,000 toman
- One month: 70,000 toman

Orders are currently finalized manually with Telegram support. No payment gateway, automatic payment verification, subscription activation, or expiry enforcement is implemented yet.

## ⚠️ Honest playback status
This repository currently implements the **music request and moderation control plane**. It does **not** yet stream audio into Telegram group voice chats. A real voice-chat player requires a compatible MTProto/call-streaming engine, Telegram API ID and API hash, a properly secured client session, and host support for the required media stack. Do not treat queue registration as audio playback.

Telegram Bot API messages do not support arbitrary font colors; the interface uses bold/italic/code formatting, structured layouts, and colorful emoji instead.

## 🚀 Deploy
- Python 3.11+
- Install dependencies: `pip install -r requirements.txt`
- Configure `BOT_TOKEN` in the host's secret/environment panel.
- `OWNER_IDS` defaults to `8551698739`.
- `SUPPORT_USERNAME` defaults to `fyckiyr`.
- Optional: `DATABASE_PATH=data/matin_music.sqlite3`, `MAX_QUEUE=100`.
- Startup command: `python main.py`

Never commit bot tokens, Telegram API hashes, or user session strings.
