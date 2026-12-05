import asyncio
import logging
from html import escape

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from config import settings
from database import Database
from keyboards import home_keyboard, owner_keyboard

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("matin")
if not settings.bot_token:
    raise RuntimeError("BOT_TOKEN را در Environment هاست تنظیم کنید.")

bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
db = Database(settings.database_path)


def owner(user_id: int) -> bool:
    return user_id in settings.owner_ids


async def group_admin(message: Message) -> bool:
    if message.chat.type == ChatType.PRIVATE:
        return False
    if message.from_user and owner(message.from_user.id):
        return True
    try:
        member = await bot.get_chat_member(message.chat.id, message.from_user.id)
        return member.status in {"administrator", "creator"}
    except Exception:
        return False


def group_only(message: Message) -> bool:
    return message.chat.type in {ChatType.GROUP, ChatType.SUPERGROUP}


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "<b>🎧 MATIN MUSIC PLAYER</b>\n"
        "موتور مدیریت موسیقی و صف درخواست‌های گروه\n\n"
        "برای دیدن امکانات /help را بزنید.\n"
        "<i>توجه: موتور پخش زنده ویس‌چت هنوز به پروژه متصل نشده است.</i>",
        reply_markup=home_keyboard()
    )


@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "<b>🎼 دستورات MATIN</b>\n"
        "/play نام آهنگ — افزودن درخواست به صف\n"
        "/queue — نمایش صف\n"
        "/remove شناسه — حذف درخواست از صف (مدیر گروه)\n"
        "/clearqueue — پاک‌کردن صف (مدیر گروه)\n"
        "/favorite نام آهنگ — ذخیره علاقه‌مندی شخصی\n"
        "/favorites — نمایش علاقه‌مندی‌ها\n"
        "/status — وضعیت ربات\n"
        "/owner — پنل مالک"
    )


@dp.message(Command("play"))
async def play_cmd(message: Message):
    if not group_only(message):
        await message.answer("این دستور را داخل گروه اجرا کنید.")
        return
    if not await db.is_enabled(message.chat.id):
        await message.answer("مدیریت موسیقی برای این گروه موقتاً غیرفعال است.")
        return
    title = (message.text or "").partition(" ")[2].strip()
    if not title:
        await message.answer("نام آهنگ را بنویسید. نمونه: /play نام آهنگ")
        return
    try:
        track_id = await db.add_track(message.chat.id, message.from_user.id, title, settings.max_queue)
    except ValueError:
        await message.answer(f"ظرفیت صف این گروه ({settings.max_queue}) تکمیل است.")
        return
    await message.answer(
        f"➕ درخواست ثبت شد\nشناسه: <code>{track_id}</code>\nعنوان: <b>{escape(title[:250])}</b>\n"
        "برای مشاهده صف /queue را بزنید.\n"
        "<i>این نسخه صف را مدیریت می‌کند؛ پخش زنده هنوز فعال نشده است.</i>"
    )


@dp.message(Command("queue"))
async def queue_cmd(message: Message):
    if not group_only(message):
        await message.answer("این دستور را داخل گروه اجرا کنید.")
        return
    rows = await db.queue(message.chat.id, 30)
    if not rows:
        await message.answer("🎶 صف این گروه خالی است.")
        return
    lines = ["<b>🎶 صف پخش / درخواست‌ها</b>"]
    for i, row in enumerate(rows, 1):
        lines.append(f"{i}. {escape(row[2])}  <code>#{row[0]}</code>")
    if len(rows) == 30:
        lines.append("… فقط ۳۰ درخواست نخست نمایش داده شد.")
    await message.answer("\n".join(lines))


@dp.message(Command("remove"))
async def remove_cmd(message: Message):
    if not group_only(message):
        return await message.answer("این دستور را داخل گروه اجرا کنید.")
    if not await group_admin(message):
        return await message.answer("⛔ فقط مدیر گروه می‌تواند درخواست حذف کند.")
    raw = (message.text or "").partition(" ")[2].strip()
    if not raw.isdigit():
        return await message.answer("شناسه درخواست را وارد کنید. نمونه: /remove 12")
    ok = await db.remove_track(message.chat.id, int(raw))
    await message.answer("درخواست حذف شد." if ok else "درخواستی با این شناسه پیدا نشد.")


@dp.message(Command("clearqueue"))
async def clear_cmd(message: Message):
    if not group_only(message):
        return await message.answer("این دستور را داخل گروه اجرا کنید.")
    if not await group_admin(message):
        return await message.answer("⛔ فقط مدیر گروه می‌تواند صف را پاک کند.")
    count = await db.clear_queue(message.chat.id)
    await message.answer(f"صف پاک شد. {count} درخواست حذف شد.")


@dp.message(Command("favorite"))
async def favorite_cmd(message: Message):
    title = (message.text or "").partition(" ")[2].strip()
    if not title:
        return await message.answer("نمونه: /favorite نام آهنگ")
    await db.add_favorite(message.from_user.id, title)
    await message.answer("⭐ به علاقه‌مندی‌های شخصی شما اضافه شد.")


@dp.message(Command("favorites"))
async def favorites_cmd(message: Message):
    rows = await db.favorites(message.from_user.id)
    if not rows:
        return await message.answer("هنوز علاقه‌مندی‌ای ذخیره نکرده‌اید.")
    await message.answer("<b>⭐ علاقه‌مندی‌های شما</b>\n" + "\n".join(f"{i}. {escape(x)}" for i, x in enumerate(rows, 1)))


@dp.message(Command("status"))
async def status_cmd(message: Message):
    await message.answer(
        "🟢 <b>MATIN MUSIC PLAYER</b>\n"
        "ربات: آنلاین و پاسخ‌گو\n"
        "پایگاه داده: SQLite\n"
        "صف درخواست‌ها: فعال\n"
        "استریم ویس‌چت: هنوز متصل نشده"
    )


@dp.message(Command("owner"))
async def owner_cmd(message: Message):
    if not message.from_user or not owner(message.from_user.id):
        return await message.answer("⛔ این بخش مخصوص مالک ربات است.")
    await message.answer("<b>👑 پنل مالک MATIN</b>", reply_markup=owner_keyboard())


@dp.callback_query(F.data == "help")
async def cb_help(call: CallbackQuery):
    await call.message.answer("برای راهنما /help را ارسال کنید.")
    await call.answer()


@dp.callback_query(F.data == "status")
async def cb_status(call: CallbackQuery):
    await call.message.answer("🟢 ربات آنلاین است؛ استریم ویس‌چت هنوز به موتور پخش متصل نشده.")
    await call.answer()


@dp.callback_query(F.data == "owner")
async def cb_owner(call: CallbackQuery):
    if not call.from_user or not owner(call.from_user.id):
        await call.answer("دسترسی مالک لازم است.", show_alert=True)
        return
    await call.message.answer("<b>👑 پنل مالک</b>", reply_markup=owner_keyboard())
    await call.answer()


@dp.callback_query(F.data == "owner_stats")
async def cb_owner_stats(call: CallbackQuery):
    if not call.from_user or not owner(call.from_user.id):
        await call.answer("دسترسی غیرمجاز", show_alert=True)
        return
    stats = await db.stats()
    await call.message.answer(
        "<b>📊 آمار ذخیره‌شده</b>\n"
        f"درخواست‌های در صف: {stats['queued_tracks']}\n"
        f"گروه‌های دارای صف: {stats['active_groups']}\n"
        f"علاقه‌مندی‌ها: {stats['favorites']}"
    )
    await call.answer()


async def main():
    await db.init()
    me = await bot.get_me()
    log.info("Started as @%s", me.username)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("Stopped")
