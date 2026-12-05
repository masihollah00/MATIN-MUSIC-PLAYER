# 🎧 MATIN MUSIC PLAYER

**PREMIUM TELEGRAM GROUP MUSIC CONTROL**

A Persian-first Telegram music-bot control panel with group queues, favorites, moderation controls, owner tools, subscription-plan display, and basic anti-flood protection.

## ✨ Features currently implemented
- 🎵 Persistent per-group request queues (SQLite)
- 🔎 Jamendo catalog search with license filtering
- ▶️ Reply-to-play: reply to search results with `پخش` or `پخش ۲` to send audio in the same chat
- 🏷️ Track attribution and source/license link in audio captions
- 📚 Queue display and request removal
- ⭐ Per-user favorites
- 👮 Group-admin controls to clear queues and enable/disable requests
- 👑 Owner-only dashboard and usage statistics
- 🛡 Basic per-user/per-chat anti-flood limiter
- 💎 Subscription menu with five displayed plans
- 💬 Purchase requests stored in SQLite and sent to the configured support account
- 🧾 Owner-only pending-order review with approve/reject commands
- ⏳ Manual subscription activation and expiry timestamps after owner approval
- 🔎 User command to check current subscription status
- 🧹 Input validation and HTML escaping for user-supplied titles
- 📱 Persian messages with rich Telegram HTML formatting and colorful emoji layouts

## 💎 Subscription prices
- One year: 840,000 toman
- Six months: 420,000 toman
- Three months: 210,000 toman
- Two months: 140,000 toman
- One month: 70,000 toman

Orders are stored in SQLite and sent to the support account. The owner reviews payment manually, then uses /approve_order ORDER_ID or /reject_order ORDER_ID. Approval activates a subscription and extends any still-active subscription. Users can check it with /my_subscription. There is no payment gateway or automatic payment verification; expiry is displayed but the bot does not yet restrict music commands when a subscription expires.

## 🎼 Licensed music search setup
- Create a Jamendo developer application and set its `JAMENDO_CLIENT_ID` in the host environment.
- The integration searches Jamendo's catalog of independent tracks, not every commercial song in the world.
- It filters out NonCommercial and NoDerivatives Creative Commons licenses and includes attribution links. Availability still depends on the source catalog and each track's rights.
- In a group or private chat, send `/play song name` or `پخش song name`; reply to the results message with `پخش` or `پخش ۲` to send that selected audio in the same chat.

## ⚠️ Honest playback status
This repository now supports **catalog search and sending licensed audio files as Telegram audio messages in the same chat**. It does **not** yet stream audio into Telegram group voice chats. A real voice-chat player still requires a compatible MTProto/call-streaming engine, Telegram API ID and API hash, a properly secured client session, and host support for the required media stack. Do not treat queue registration as audio playback.

Telegram Bot API messages do not support arbitrary font colors; the interface uses bold/italic/code formatting, structured layouts, and colorful emoji instead.

## 🚀 Deploy
- Python 3.11+
- Install dependencies: `pip install -r requirements.txt`
- Configure `BOT_TOKEN` in the host's secret/environment panel.
- `OWNER_IDS` defaults to `8551698739`.
- `SUPPORT_USERNAME` defaults to `fyckiyr`.
- `SUPPORT_CHAT_ID` defaults to `8551698739`; the support account must open the bot once so it can receive order notifications.
- Set `JAMENDO_CLIENT_ID` from your own Jamendo developer application to enable catalog search.
- Owner commands: `/orders`, `/approve_order ID`, `/reject_order ID`.
- User command: `/my_subscription`.
- Optional: `DATABASE_PATH=data/matin_music.sqlite3`, `MAX_QUEUE=100`.
- Startup command: `python main.py`

Never commit bot tokens, Telegram API hashes, or user session strings.


## Live group voice chat
- Configure `VOICE_API_ID`, `VOICE_API_HASH`, and `VOICE_SESSION_STRING` as private host environment variables. Never commit or share the session string.
- Install dependencies from `requirements.txt` on a Linux host with compatible PyTgCalls wheels.
- A group admin must start the Telegram voice chat. Then reply to a search result or an audio/voice file with `پخش` to stream it into that group's active call.
- Use `توقف`, `مکث`, and `ادامه` in the group to control playback.
- The regular Bot API token alone cannot join a group call; the MTProto session is a separate required component.
