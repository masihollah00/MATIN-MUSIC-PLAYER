# MATIN MUSIC PLAYER

Telegram group music player project.

## Current stage
This repository contains the bot control layer: commands, per-chat request queues, and owner controls. **Voice-chat audio streaming is not implemented yet** and must be integrated and tested separately before claiming playback works.

## Requirements
- Python 3.11+
- A Telegram bot token from BotFather
- A host that supports a persistent Python process

## Setup
1. Install dependencies: `pip install -r requirements.txt`
2. Set environment variables using the host's environment/secrets panel:
   - `BOT_TOKEN`: token from BotFather
   - `OWNER_IDS`: comma-separated Telegram numeric user IDs allowed to run owner commands
   - `DATABASE_PATH`: optional SQLite file path (default: `matin_music.sqlite3`)
3. Start with `python main.py`

Never commit your real bot token or other secrets to GitHub.
