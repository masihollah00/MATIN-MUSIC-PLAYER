import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


def _int_set(raw: str) -> set[int]:
    return {int(x.strip()) for x in raw.split(",") if x.strip().isdigit()}


@dataclass(frozen=True)
class Settings:
    bot_token: str = os.getenv("BOT_TOKEN", "").strip()
    owner_ids: set[int] = None
    database_path: str = os.getenv("DATABASE_PATH", "data/matin_music.sqlite3").strip()
    max_queue: int = int(os.getenv("MAX_QUEUE", "100"))
    max_track_title: int = 250
    support_username: str = os.getenv("SUPPORT_USERNAME", "fyckiyr").strip().lstrip("@")
    support_chat_id: int = int(os.getenv("SUPPORT_CHAT_ID", "8551698739"))
    jamendo_client_id: str = os.getenv("JAMENDO_CLIENT_ID", "").strip()
    voice_api_id: int = int(os.getenv("VOICE_API_ID", "0"))
    voice_api_hash: str = os.getenv("VOICE_API_HASH", "").strip()
    voice_session_string: str = os.getenv("VOICE_SESSION_STRING", "").strip()

    def __post_init__(self):
        if self.owner_ids is None:
            object.__setattr__(self, "owner_ids", _int_set(os.getenv("OWNER_IDS", "8551698739")))


settings = Settings()
