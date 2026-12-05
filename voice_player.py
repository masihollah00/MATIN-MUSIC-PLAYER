import inspect
import logging
from pathlib import Path

from pyrogram import Client
from pytgcalls import PyTgCalls
from pytgcalls.types import MediaStream

log = logging.getLogger("matin.voice")


class VoicePlayer:
    """MTProto user-session bridge for Telegram group voice chats."""

    def __init__(self, api_id: int, api_hash: str, session_string: str):
        self.enabled = bool(api_id and api_hash and session_string)
        self.client = None
        self.calls = None
        if self.enabled:
            self.client = Client(
                "matin_voice",
                api_id=api_id,
                api_hash=api_hash,
                session_string=session_string,
                in_memory=True,
            )
            self.calls = PyTgCalls(self.client)
        self.active_files: dict[int, str] = {}

    async def _call(self, result):
        if inspect.isawaitable(result):
            return await result
        return result

    async def start(self):
        if not self.enabled:
            log.warning("Voice chat engine is disabled: MTProto credentials are missing")
            return False
        await self._call(self.client.start())
        await self._call(self.calls.start())
        log.info("Voice chat engine started")
        return True

    async def play(self, chat_id: int, source: str):
        if not self.enabled:
            raise RuntimeError("VOICE_API_ID / VOICE_API_HASH / VOICE_SESSION_STRING تنظیم نشده‌اند.")
        media = MediaStream(
            source,
            video_flags=MediaStream.Flags.IGNORE,
        )
        await self._call(self.calls.play(chat_id, media))

    async def pause(self, chat_id: int):
        if not self.enabled:
            raise RuntimeError("موتور ویس‌چت فعال نیست.")
        await self._call(self.calls.pause(chat_id))

    async def resume(self, chat_id: int):
        if not self.enabled:
            raise RuntimeError("موتور ویس‌چت فعال نیست.")
        await self._call(self.calls.resume(chat_id))

    async def stop(self, chat_id: int):
        if not self.enabled:
            raise RuntimeError("موتور ویس‌چت فعال نیست.")
        await self._call(self.calls.leave_call(chat_id))
        old = self.active_files.pop(chat_id, None)
        if old:
            try:
                Path(old).unlink(missing_ok=True)
            except OSError:
                log.exception("Could not remove temporary audio file")
