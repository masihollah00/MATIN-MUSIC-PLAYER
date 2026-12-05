# MATIN MUSIC PLAYER

Advanced Telegram group music-bot control plane.

## Included now
- Group-specific persistent request queues (SQLite)
- Queue listing, request removal, and moderator-only queue clearing
- Per-user favorites
- Owner-only dashboard and basic persisted statistics
- Inline navigation and configurable queue limit
- Owner ID configured by default as `8551698739`

## Important playback status
This commit does **not** yet stream audio into Telegram group voice chats. Voice-chat playback requires a separate MTProto client and call-streaming engine, plus API credentials and deployment support. Commands must not be presented as working playback controls until that engine is integrated and tested.

## Deploy
- Python 3.11+
- Install: `pip install -r requirements.txt`
- Set `BOT_TOKEN` in the host's secret/environment settings.
- `OWNER_IDS` defaults to `8551698739`; change it in the host if needed.
- Start command: `python main.py`

Never commit a real bot token, API hash, session string, or other secret to GitHub.
