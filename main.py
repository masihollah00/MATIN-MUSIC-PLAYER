import asyncio
import logging
import os
from pathlib import Path

import aiosqlite
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DATABASE_PATH = os.getenv("DATABASE_PATH", "matin_music.sqlite3").strip()
OWNER_IDS = {
    int(value.strip())
    for value in os.getenv("OWNER_IDS", "8551698739").split(",")
    if value.strip().isdigit()
}

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("matin-music-player")

bot = Bot(token=BOT_TOKEN) if BOT_TOKEN else None
dp = Dispatcher()


async def init_database() -> None:
    Path(DATABASE_PATH).parent.mkdir(parents=True, exist_ok=True) if Path(DATABASE_PATH).parent != Path(".") else None
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                requested_by INTEGER NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def add_track(chat_id: int, user_id: int, title: str) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO tracks (chat_id, requested_by, title) VALUES (?, ?, ?)",
            (chat_id, user_id, title[:300]),
        )
        await db.commit()
        return int(cursor.lastrowid)


async def get_queue(chat_id: int, limit: int = 20):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute(
            "SELECT id, requested_by, title, created_at FROM tracks WHERE chat_id=? ORDER BY id LIMIT ?",
            (chat_id, limit),
        )
        return await cursor.fetchall()


async def clear_queue(chat_id: int) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cursor = await db.execute("DELETE FROM tracks WHERE chat_id=?", (chat_id,))
        await db.commit()
        return cursor.rowcount


def is_owner(user_id: int) -> bool:
    return user_id in OWNER_IDS


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "🎵 به MATIN MUSIC PLAYER خوش آمدید!\n\n"
        "برای افزودن درخواست: /play نام آهنگ\n"
        "نمایش صف: /queue\n"
        "راهنما: /help\n\n"
        "توجه: موتور پخش صوت در ویس‌چت هنوز به این نسخه متصل نشده است."
    )


@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "🎧 راهنمای MATIN MUSIC PLAYER\n"
        "/play نام آهنگ — افزودن درخواست به صف\n"
        "/queue — مشاهده صف همین گفتگو\n"
        "/clearqueue — پاک‌کردن صف (فقط مدیر ربات)\n"
        "/status — وضعیت سرویس"
    )


@dp.message(Command("play"))
async def play_command(message: Message):
    title = (message.text or "").partition(" ")[2].strip()
    if not title:
        await message.answer("نام آهنگ را بعد از دستور بنویس. مثال: /play نام آهنگ")
        return
    if message.chat.type == "private":
        await message.answer("برای ثبت درخواست آهنگ، دستور را داخل گروه ارسال کن.")
        return
    user_id = message.from_user.id if message.from_user else 0
    request_id = await add_track(message.chat.id, user_id, title)
    await message.answer(
        f"➕ درخواست شما به صف اضافه شد.\n"
        f"شناسه: {request_id}\n"
        f"عنوان: {title[:300]}\n\n"
        "پخش ویس‌چت هنوز فعال نیست؛ این نسخه فعلاً صف درخواست‌ها را مدیریت می‌کند."
    )


@dp.message(Command("queue"))
async def queue_command(message: Message):
    if message.chat.type == "private":
        await message.answer("این دستور را داخل گروه اجرا کن.")
        return
    rows = await get_queue(message.chat.id)
    if not rows:
        await message.answer("صف درخواست‌ها خالی است.")
        return
    lines = ["🎶 صف درخواست‌ها:"]
    for index, row in enumerate(rows, start=1):
        lines.append(f"{index}. {row[2]}  ·  درخواست #{row[0]}")
    await message.answer("\n".join(lines))


@dp.message(Command("clearqueue"))
async def clear_queue_command(message: Message):
    user_id = message.from_user.id if message.from_user else 0
    if not is_owner(user_id):
        await message.answer("⛔ فقط مدیر تعیین‌شده ربات اجازه اجرای این دستور را دارد.")
        return
    if message.chat.type == "private":
        await message.answer("این دستور را داخل گروه اجرا کن.")
        return
    count = await clear_queue(message.chat.id)
    await message.answer(f"صف پاک شد. تعداد درخواست‌های حذف‌شده: {count}")


@dp.message(Command("status"))
async def status_command(message: Message):
    await message.answer(
        "🟢 ربات آنلاین است.\n"
        "مدیریت صف: فعال\n"
        "ذخیره‌سازی SQLite: فعال\n"
        "پخش زنده ویس‌چت: هنوز متصل نشده"
    )


@dp.message(F.new_chat_members)
async def welcome_new_members(message: Message):
    if bot is None:
        return
    me = await bot.get_me()
    if any(member.id == me.id for member in message.new_chat_members):
        await message.answer("🎵 MATIN MUSIC PLAYER به گروه اضافه شد. برای راهنما /help را بفرستید.")


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is missing. Set it in the hosting provider's environment variables.")
    await init_database()
    log.info("Starting MATIN MUSIC PLAYER bot")
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Bot stopped")
