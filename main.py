import asyncio
import logging
import os
import tempfile
from html import escape

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ChatType, ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.client.default import DefaultBotProperties

from config import settings
from database import Database
from keyboards import home_keyboard, owner_keyboard, pricing_keyboard, selected_plan_keyboard
from security import RateLimiter
from music_provider import JamendoProvider
from voice_player import VoicePlayer

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("matin")
if not settings.bot_token:
    raise RuntimeError("BOT_TOKEN را در Environment هاست تنظیم کنید.")

bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
db = Database(settings.database_path)
limiter = RateLimiter(limit=7, window=10, burst=2)
music_provider = JamendoProvider(settings.jamendo_client_id) if settings.jamendo_client_id else None
pending_music: dict[tuple[int, int], dict] = {}
voice_player = VoicePlayer(settings.voice_api_id, settings.voice_api_hash, settings.voice_session_string)


def is_owner(user_id: int) -> bool:
    return user_id in settings.owner_ids


def is_group(message: Message) -> bool:
    return message.chat.type in {ChatType.GROUP, ChatType.SUPERGROUP}


async def allowed(message: Message) -> bool:
    user_id = message.from_user.id if message.from_user else 0
    if not limiter.allow(f"{message.chat.id}:{user_id}"):
        await message.answer("🛡 <b>کمی آرام‌تر!</b> درخواست‌ها با محدودیت ضداسپم کنترل می‌شوند.")
        return False
    return True


async def is_group_admin(message: Message) -> bool:
    if not is_group(message) or not message.from_user:
        return False
    if is_owner(message.from_user.id):
        return True
    try:
        member = await bot.get_chat_member(message.chat.id, message.from_user.id)
        return member.status in {"administrator", "creator"}
    except Exception:
        return False


def safe_title(raw: str) -> str:
    value = " ".join(raw.split()).strip()
    if not value or len(value) > settings.max_track_title:
        return ""
    if any(ord(ch) < 32 for ch in value):
        return ""
    return value


@dp.message(CommandStart())
async def start(message: Message):
    await message.answer(
        "╭━━━━━━━━━━━━━━━━━━━━╮\n"
        "🎧 <b>MATIN MUSIC PLAYER</b>\n"
        "✨ <i>PREMIUM GROUP MUSIC CONTROL</i>\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯\n\n"
        "🎵 مدیریت درخواست‌های موسیقی گروه\n"
        "📚 صف اختصاصی و ذخیره‌سازی پایدار\n"
        "🛡 کنترل دسترسی و محافظت ضداسپم\n\n"
        "💎 برای مشاهده تعرفه‌ها، بخش خرید اشتراک را باز کنید.\n"
        "برای شروع، یکی از دکمه‌های زیر را انتخاب کنید.\n\n"
        "⚠️ <i>استریم زنده ویس‌چت هنوز به موتور پخش متصل نشده است.</i>",
        reply_markup=home_keyboard(),
    )


SUBSCRIPTION_PLANS = {
    "year": ("یک‌ساله", "۱۲ ماه", "۸۴۰٬۰۰۰ تومان", 365, 840000),
    "six": ("شش‌ماهه", "۶ ماه", "۴۲۰٬۰۰۰ تومان", 180, 420000),
    "three": ("سه‌ماهه", "۳ ماه", "۲۱۰٬۰۰۰ تومان", 90, 210000),
    "two": ("دوماهه", "۲ ماه", "۱۴۰٬۰۰۰ تومان", 60, 140000),
    "one": ("یک‌ماهه", "۱ ماه", "۷۰٬۰۰۰ تومان", 30, 70000),
}


async def show_pricing(message: Message):
    await message.answer(
        "╭━━ 💎 <b>پلن‌های اشتراک MATIN</b> ━━╮\n"
        "🏆 یک‌ساله: <b>۸۴۰٬۰۰۰ تومان</b>\n"
        "💠 شش‌ماهه: <b>۴۲۰٬۰۰۰ تومان</b>\n"
        "🥇 سه‌ماهه: <b>۲۱۰٬۰۰۰ تومان</b>\n"
        "🎵 دوماهه: <b>۱۴۰٬۰۰۰ تومان</b>\n"
        "✨ یک‌ماهه: <b>۷۰٬۰۰۰ تومان</b>\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯\n"
        f"💬 پشتیبانی خرید: @{escape(settings.support_username)}\n"
        "پلن را انتخاب کنید؛ ثبت و تأیید سفارش توسط پشتیبانی انجام می‌شود.",
        reply_markup=pricing_keyboard(),
    )


@dp.message(Command("buy", "plans", "subscription"))
async def buy_cmd(message: Message):
    await show_pricing(message)


@dp.message(Command("help"))
async def help_cmd(message: Message):
    await message.answer(
        "╭━━ 🎼 <b>راهنمای MATIN</b> ━━╮\n\n"
        "🎵 <b>دستورات موسیقی</b>\n"
        "▫️ /play نام آهنگ یا «پخش نام آهنگ» — جست‌وجوی موسیقی\n"
        "▫️ ریپلای به نتایج با «پخش» یا «پخش ۲» — پخش در ویس‌چت\n"
        "▫️ ریپلای به فایل صوتی با «پخش» — پخش در ویس‌چت\n"
        "▫️ توقف / مکث / ادامه — کنترل پخش زنده\n"
        "▫️ /queue — مشاهده صف گروه\n"
        "▫️ /remove شناسه — حذف درخواست\n"
        "▫️ /favorite نام آهنگ — ذخیره علاقه‌مندی\n"
        "▫️ /favorites — فهرست علاقه‌مندی‌ها\n\n"
        "🛡 <b>مدیریت گروه</b>\n"
        "▫️ /clearqueue — پاک‌کردن صف\n"
        "▫️ /music_on — فعال‌سازی درخواست‌ها\n"
        "▫️ /music_off — غیرفعال‌سازی درخواست‌ها\n\n"
        "👑 <b>مدیریت مالک</b>\n"
        "▫️ /owner — پنل اختصاصی مالک\n"
        "▫️ /status — وضعیت سرویس\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯"
    )


async def search_and_present(message: Message, raw_query: str):
    if not await allowed(message):
        return
    query = safe_title(raw_query)
    if not query:
        return await message.answer("⚠️ نام آهنگ را کامل بنویسید. نمونه: <code>پخش نام آهنگ</code>")
    if not music_provider:
        return await message.answer(
            "🔌 جست‌وجوی موسیقی هنوز فعال نشده است.\n"
            "مالک باید مقدار <code>JAMENDO_CLIENT_ID</code> را در Environment هاست تنظیم کند."
        )
    if is_group(message) and not await db.is_enabled(message.chat.id):
        return await message.answer("⏸ درخواست موسیقی در این گروه موقتاً غیرفعال است.")
    try:
        tracks = await music_provider.search(query, limit=5)
    except Exception:
        log.exception("Music search failed")
        return await message.answer("⚠️ سرویس جست‌وجوی موسیقی فعلاً پاسخ نداد؛ کمی بعد دوباره امتحان کنید.")
    if not tracks:
        return await message.answer(
            "🔎 نتیجه مجاز و قابل ارسال پیدا نشد.\n"
            "کاتالوگ متصل‌شده همه آثار تجاری جهان را پوشش نمی‌دهد."
        )

    lines = ["╭━━ 🎧 <b>نتایج جست‌وجوی MATIN</b> ━━╮"]
    for index, track in enumerate(tracks, 1):
        mins, secs = divmod(track["duration"], 60)
        lines.append(
            f"\n<b>{index}.</b> {escape(track['title'])}"
            f"\n🎤 {escape(track['artist'])}  ·  ⏱ {mins:02d}:{secs:02d}"
        )
    lines.append(
        "\n╰━━━━━━━━━━━━━━━━━━━━╯\n"
        "برای ارسال آهنگ، به همین پیام ربات ریپلای کنید و بنویسید <code>پخش</code> "
        "یا مثلاً <code>پخش ۲</code>.\n"
        "🎼 منبع: Jamendo · آثار با مجوز قابل بازنشر"
    )
    result_message = await message.answer("\n".join(lines))
    pending_music[(message.chat.id, result_message.message_id)] = {
        "user_id": message.from_user.id if message.from_user else 0,
        "tracks": tracks,
    }
    while len(pending_music) > 500:
        pending_music.pop(next(iter(pending_music)))


@dp.message(Command("play"))
async def play_cmd(message: Message):
    await search_and_present(message, (message.text or "").partition(" ")[2])


@dp.message(F.reply_to_message, F.text.regexp(r"^(پخش|بعدی)(\s+\d+)?$"))
async def reply_play_cmd(message: Message):
    key = (message.chat.id, message.reply_to_message.message_id)
    pending = pending_music.get(key)
    parts = (message.text or "").strip().split()

    if pending:
        if pending["user_id"] and message.from_user and pending["user_id"] != message.from_user.id:
            return await message.reply("🔒 این نتایج برای درخواست‌دهنده اصلی است.")
        if parts[0] == "بعدی":
            index = 1
        elif len(parts) > 1 and parts[1].isdigit():
            index = int(parts[1]) - 1
        else:
            index = 0
        tracks = pending["tracks"]
        if index < 0 or index >= len(tracks):
            return await message.reply("⚠️ شماره نتیجه معتبر نیست.")
        track = tracks[index]
        try:
            await voice_player.play(message.chat.id, track["audio"])
            await message.reply(
                "🎶 <b>پخش زنده آغاز شد</b>\n"
                f"🎵 {escape(track['title'])}\n"
                f"🎤 {escape(track['artist'])}\n"
                "🔊 خروجی: ویس‌چت همین گروه"
            )
        except Exception as exc:
            log.exception("Voice playback failed")
            await message.reply(
                "⚠️ پخش ویس‌چت انجام نشد. ویس‌چت گروه باید فعال باشد و تنظیمات موتور تماس کامل شده باشند.\n"
                f"<code>{escape(str(exc)[:220])}</code>"
            )
        return

    source_message = message.reply_to_message
    media = source_message.audio or source_message.voice
    if not media and source_message.document:
        mime = (source_message.document.mime_type or "").lower()
        if mime.startswith("audio/"):
            media = source_message.document
    if not media:
        return await message.reply("برای پخش، به یک فایل صوتی یا پیام نتایج آهنگ ریپلای کنید.")

    if not voice_player.enabled:
        return await message.reply(
            "🔌 موتور ویس‌چت هنوز تنظیم نشده است. متغیرهای VOICE_API_ID، "
            "VOICE_API_HASH و VOICE_SESSION_STRING باید در Environment هاست قرار بگیرند."
        )

    suffix = ".ogg" if source_message.voice else (os.path.splitext(getattr(media, "file_name", "") or "")[1] or ".audio")
    fd, local_path = tempfile.mkstemp(prefix="matin_voice_", suffix=suffix)
    os.close(fd)
    try:
        telegram_file = await bot.get_file(media.file_id)
        await bot.download_file(telegram_file.file_path, destination=local_path)
        voice_player.active_files[message.chat.id] = local_path
        await voice_player.play(message.chat.id, local_path)
        title = getattr(media, "title", None) or getattr(media, "file_name", None) or "فایل صوتی ارسال‌شده"
        await message.reply(
            "🎧 <b>فایل شما انتخاب شد</b>\n"
            f"🎵 {escape(title)}\n"
            "🔊 پخش در ویس‌چت همین گروه آغاز شد."
        )
    except Exception as exc:
        try:
            os.unlink(local_path)
        except OSError:
            pass
        log.exception("Reply audio voice playback failed")
        await message.reply(
            "⚠️ دریافت فایل انجام شد اما پخش ویس‌چت انجام نشد. ویس‌چت باید فعال باشد و نشست MTProto معتبر باشد.\n"
            f"<code>{escape(str(exc)[:220])}</code>"
        )


@dp.message(F.text.regexp(r"^(توقف|استپ|ادامه|ازسرگیری|مکث)$"))
async def voice_control_cmd(message: Message):
    if not is_group(message):
        return await message.answer("🎧 کنترل ویس‌چت را داخل گروه اجرا کنید.")
    command = (message.text or "").strip()
    try:
        if command in {"توقف", "استپ"}:
            await voice_player.stop(message.chat.id)
            return await message.reply("⏹ پخش متوقف شد و ربات از ویس‌چت خارج شد.")
        if command == "مکث":
            await voice_player.pause(message.chat.id)
            return await message.reply("⏸ پخش مکث شد.")
        await voice_player.resume(message.chat.id)
        await message.reply("▶️ پخش از ادامه مسیر از سر گرفته شد.")
    except Exception as exc:
        log.exception("Voice control failed")
        await message.reply(f"⚠️ کنترل پخش انجام نشد: <code>{escape(str(exc)[:220])}</code>")


@dp.message(F.text.regexp(r"^پخش\s+.+"))
async def natural_play_cmd(message: Message):
    await search_and_present(message, (message.text or "").strip()[4:])


@dp.message(Command("queue"))
async def queue_cmd(message: Message):
    if not await allowed(message):
        return
    if not is_group(message):
        return await message.answer("📚 این دستور را داخل گروه اجرا کنید.")
    rows = await db.queue(message.chat.id, 25)
    if not rows:
        return await message.answer("🎶 <b>صف موسیقی خالی است.</b>\nبا <code>/play نام آهنگ</code> درخواست ثبت کنید.")
    lines = ["╭━━ 🎶 <b>MATIN · QUEUE</b> ━━╮"]
    for i, row in enumerate(rows, 1):
        lines.append(f"{i:02d} │ {escape(row[2])}  <code>#{row[0]}</code>")
    lines.append("╰━━━━━━━━━━━━━━━━━━━━╯")
    if len(rows) == 25:
        lines.append("<i>نمایش ۲۵ درخواست نخست</i>")
    await message.answer("\n".join(lines))


@dp.message(Command("remove"))
async def remove_cmd(message: Message):
    if not await allowed(message):
        return
    if not is_group(message):
        return await message.answer("این دستور را داخل گروه اجرا کنید.")
    if not await is_group_admin(message):
        return await message.answer("🔒 فقط مدیر گروه اجازه حذف درخواست دارد.")
    raw = (message.text or "").partition(" ")[2].strip()
    if not raw.isdigit():
        return await message.answer("شناسه درخواست را وارد کنید؛ نمونه: <code>/remove 12</code>")
    ok = await db.remove_track(message.chat.id, int(raw))
    await message.answer("✅ درخواست حذف شد." if ok else "🔎 درخواست موردنظر پیدا نشد.")


@dp.message(Command("clearqueue"))
async def clear_cmd(message: Message):
    if not await allowed(message):
        return
    if not await is_group_admin(message):
        return await message.answer("🔒 فقط مدیر گروه اجازه پاک‌کردن صف را دارد.")
    count = await db.clear_queue(message.chat.id)
    await message.answer(f"🧹 صف پاک شد. <b>{count}</b> درخواست حذف شد.")


@dp.message(Command("music_off"))
async def music_off(message: Message):
    if not await is_group_admin(message):
        return await message.answer("🔒 فقط مدیر گروه می‌تواند این تنظیم را تغییر دهد.")
    await db.set_enabled(message.chat.id, False)
    await message.answer("⏸ ثبت درخواست‌های موسیقی برای این گروه غیرفعال شد.")


@dp.message(Command("music_on"))
async def music_on(message: Message):
    if not await is_group_admin(message):
        return await message.answer("🔒 فقط مدیر گروه می‌تواند این تنظیم را تغییر دهد.")
    await db.set_enabled(message.chat.id, True)
    await message.answer("▶️ ثبت درخواست‌های موسیقی برای این گروه فعال شد.")


@dp.message(Command("favorite"))
async def favorite_cmd(message: Message):
    title = safe_title((message.text or "").partition(" ")[2])
    if not title:
        return await message.answer("نمونه: <code>/favorite نام آهنگ</code>")
    await db.add_favorite(message.from_user.id, title)
    await message.answer(f"⭐ <b>{escape(title)}</b> به علاقه‌مندی‌های شما افزوده شد.")


@dp.message(Command("favorites"))
async def favorites_cmd(message: Message):
    rows = await db.favorites(message.from_user.id)
    if not rows:
        return await message.answer("⭐ هنوز علاقه‌مندی‌ای ثبت نکرده‌اید.")
    body = "\n".join(f"{i}. {escape(title)}" for i, title in enumerate(rows, 1))
    await message.answer("╭━━ ⭐ <b>علاقه‌مندی‌های شما</b> ━━╮\n" + body + "\n╰━━━━━━━━━━━━━━━━━━━━╯")


@dp.message(Command("status"))
async def status_cmd(message: Message):
    await message.answer(
        "╭━━ 📡 <b>وضعیت MATIN</b> ━━╮\n"
        "🟢 ربات: فعال و پاسخ‌گو\n"
        "🟢 پایگاه داده: SQLite\n"
        "🟢 صف گروهی: فعال\n"
        f"{'🟢' if music_provider else '🟠'} جست‌وجوی Jamendo: {'متصل' if music_provider else 'نیازمند Client ID'}\n"
        "🟢 ارسال فایل صوتی در همان چت: پس از اتصال کاتالوگ\n"
        f"موتور ویس‌چت: {'تنظیم شده' if voice_player.enabled else 'نیازمند تنظیمات MTProto'}\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯"
    )


@dp.message(Command("owner"))
async def owner_cmd(message: Message):
    if not message.from_user or not is_owner(message.from_user.id):
        return await message.answer("⛔ این پنل فقط برای مالک اصلی است.")
    await message.answer(
        "╭━━ 👑 <b>MATIN · OWNER CONSOLE</b> ━━╮\n"
        "🛡 دسترسی مالک تأیید شد.\n"
        "📊 گزارش و ابزارهای مدیریتی را انتخاب کنید.\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯",
        reply_markup=owner_keyboard(),
    )


@dp.callback_query(F.data == "buy_menu")
async def cb_buy_menu(call: CallbackQuery):
    await call.message.answer(
        "💎 <b>مرکز خرید اشتراک MATIN</b>\nیکی از پلن‌ها را انتخاب کنید:",
        reply_markup=pricing_keyboard(),
    )
    await call.answer()


@dp.callback_query(F.data.startswith("plan:"))
async def cb_select_plan(call: CallbackQuery):
    plan_key = call.data.split(":", 1)[1]
    plan = SUBSCRIPTION_PLANS.get(plan_key)
    if not plan:
        return await call.answer("پلن نامعتبر است.", show_alert=True)
    name, duration, price, duration_days, amount_toman = plan
    username = call.from_user.username
    order_id = await db.create_order(
        call.from_user.id, username, plan_key, name, duration_days, amount_toman
    )
    buyer_tag = f"@{escape(username)}" if username else "بدون نام کاربری"
    support_notified = False
    try:
        await bot.send_message(
            settings.support_chat_id,
            "╭━━ 🛎 <b>سفارش اشتراک جدید</b> ━━╮\n"
            f"🆔 سفارش: <code>#{order_id}</code>\n"
            f"👤 کاربر: {buyer_tag}\n"
            f"🔢 شناسه کاربر: <code>{call.from_user.id}</code>\n"
            f"💎 پلن: <b>{name}</b> ({duration})\n"
            f"💰 مبلغ: <b>{price}</b>\n"
            "🟠 وضعیت: در انتظار بررسی پرداخت\n"
            "╰━━━━━━━━━━━━━━━━━━━━╯\n"
            f"برای تأیید پس از بررسی پرداخت: <code>/approve_order {order_id}</code>\n"
            f"برای رد سفارش: <code>/reject_order {order_id}</code>"
        )
        support_notified = True
    except Exception:
        log.exception("Could not notify support about order %s", order_id)
    await call.message.answer(
        "╭━━ 💎 <b>سفارش شما ثبت شد</b> ━━╮\n"
        f"🆔 شماره سفارش: <code>#{order_id}</code>\n"
        f"🎫 پلن: <b>{name}</b>\n"
        f"⏳ مدت: <b>{duration}</b>\n"
        f"💰 مبلغ: <b>{price}</b>\n"
        "🟠 وضعیت: در انتظار تأیید پشتیبانی\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯\n"
        f"{'✅ اعلان سفارش برای پشتیبانی ارسال شد.' if support_notified else '⚠️ سفارش ذخیره شد اما اعلان خودکار به پشتیبانی نرسید.'}\n"
        f"💬 برای هماهنگی پرداخت با @{escape(settings.support_username)} گفتگو کنید.\n"
        "⚠️ اشتراک فقط پس از بررسی پرداخت و تأیید مالک فعال می‌شود.",
        reply_markup=selected_plan_keyboard(),
    )
    await call.answer("سفارش ثبت شد.")


@dp.message(Command("my_subscription"))
async def my_subscription(message: Message):
    row = await db.get_subscription(message.from_user.id)
    if not row:
        return await message.answer("💎 هنوز اشتراک فعالی برای حساب شما ثبت نشده است.")
    from datetime import datetime, timezone
    plan_name, expires_at = row
    try:
        expiry = datetime.fromisoformat(expires_at)
        active = expiry > datetime.now(timezone.utc)
        status = "🟢 فعال" if active else "🔴 منقضی‌شده"
        expiry_text = expiry.strftime("%Y-%m-%d %H:%M UTC")
    except ValueError:
        status, expiry_text = "🟠 نیازمند بررسی", expires_at
    await message.answer(
        "╭━━ 💎 <b>اشتراک من</b> ━━╮\n"
        f"🎫 پلن: <b>{escape(plan_name)}</b>\n"
        f"📡 وضعیت: {status}\n"
        f"📅 پایان اعتبار: <code>{escape(expiry_text)}</code>\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯"
    )


@dp.message(Command("orders"))
async def orders_cmd(message: Message):
    if not message.from_user or not is_owner(message.from_user.id):
        return await message.answer("⛔ فقط مالک به سفارش‌ها دسترسی دارد.")
    rows = await db.pending_orders()
    if not rows:
        return await message.answer("📭 سفارش در انتظار بررسی وجود ندارد.")
    lines = ["╭━━ 🛎 <b>سفارش‌های در انتظار</b> ━━╮"]
    for row in rows:
        oid, uid, username, plan_name, days, amount, created = row
        tag = f"@{escape(username)}" if username else "بدون یوزرنیم"
        lines.append(
            f"\n🆔 <code>#{oid}</code> | {escape(plan_name)} | {amount:,} تومان"
            f"\n👤 {tag} | <code>{uid}</code> | {days} روز"
            f"\n✅ <code>/approve_order {oid}</code>  ❌ <code>/reject_order {oid}</code>"
        )
    lines.append("\n╰━━━━━━━━━━━━━━━━━━━━╯")
    await message.answer("".join(lines))


@dp.message(Command("approve_order"))
async def approve_order_cmd(message: Message):
    if not message.from_user or not is_owner(message.from_user.id):
        return await message.answer("⛔ فقط مالک می‌تواند سفارش را تأیید کند.")
    raw = (message.text or "").partition(" ")[2].strip()
    if not raw.isdigit():
        return await message.answer("نمونه: <code>/approve_order 15</code>")
    result = await db.approve_order(int(raw))
    if not result:
        return await message.answer("🔎 سفارش پیدا نشد یا قبلاً تعیین‌تکلیف شده است.")
    try:
        await bot.send_message(
            result["user_id"],
            "🎉 <b>اشتراک شما فعال شد!</b>\n"
            f"💎 پلن: <b>{escape(result['plan_name'])}</b>\n"
            f"📅 اعتبار تا: <code>{escape(result['expires_at'])}</code>\n"
            "برای بررسی وضعیت از /my_subscription استفاده کنید."
        )
    except Exception:
        log.warning("Could not notify buyer %s", result["user_id"])
    await message.answer(f"✅ سفارش <code>#{raw}</code> تأیید و اشتراک فعال شد.")


@dp.message(Command("reject_order"))
async def reject_order_cmd(message: Message):
    if not message.from_user or not is_owner(message.from_user.id):
        return await message.answer("⛔ فقط مالک می‌تواند سفارش را رد کند.")
    raw = (message.text or "").partition(" ")[2].strip()
    if not raw.isdigit():
        return await message.answer("نمونه: <code>/reject_order 15</code>")
    order = await db.order_by_id(int(raw))
    ok = await db.reject_order(int(raw))
    if not ok:
        return await message.answer("🔎 سفارش پیدا نشد یا قبلاً تعیین‌تکلیف شده است.")
    if order:
        try:
            await bot.send_message(
                order[1],
                f"ℹ️ سفارش <code>#{raw}</code> تأیید نشد. برای پیگیری با @{escape(settings.support_username)} تماس بگیرید."
            )
        except Exception:
            pass
    await message.answer(f"❌ سفارش <code>#{raw}</code> رد شد.")


@dp.callback_query(F.data == "home")
async def cb_home(call: CallbackQuery):
    await call.message.answer("🎧 <b>منوی اصلی MATIN</b>", reply_markup=home_keyboard())
    await call.answer()


@dp.callback_query(F.data == "help")
async def cb_help(call: CallbackQuery):
    await call.message.answer("برای فهرست کامل دستورات /help را ارسال کنید.")
    await call.answer()


@dp.callback_query(F.data == "status")
async def cb_status(call: CallbackQuery):
    await call.message.answer("📡 ربات فعال است؛ استریم ویس‌چت هنوز متصل نشده است.")
    await call.answer()


@dp.callback_query(F.data == "queue_help")
async def cb_queue(call: CallbackQuery):
    await call.message.answer("🎶 برای دیدن صف، در گروه دستور /queue را ارسال کنید.")
    await call.answer()


@dp.callback_query(F.data == "favorites_help")
async def cb_favorites(call: CallbackQuery):
    await call.message.answer("⭐ برای مشاهده علاقه‌مندی‌ها دستور /favorites را ارسال کنید.")
    await call.answer()


@dp.callback_query(F.data == "owner")
async def cb_owner(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return await call.answer("⛔ دسترسی مالک لازم است.", show_alert=True)
    await call.message.answer("👑 <b>پنل مالک MATIN</b>", reply_markup=owner_keyboard())
    await call.answer()


@dp.callback_query(F.data == "owner_stats")
async def cb_owner_stats(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return await call.answer("⛔ دسترسی غیرمجاز", show_alert=True)
    stats = await db.stats()
    await call.message.answer(
        "╭━━ 📊 <b>آمار سامانه</b> ━━╮\n"
        f"🎵 درخواست‌های در صف: <b>{stats['queued_tracks']}</b>\n"
        f"👥 گروه‌های دارای صف: <b>{stats['active_groups']}</b>\n"
        f"⭐ علاقه‌مندی‌های ذخیره‌شده: <b>{stats['favorites']}</b>\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯"
    )
    await call.answer()


@dp.callback_query(F.data == "security_status")
async def cb_security(call: CallbackQuery):
    if not is_owner(call.from_user.id):
        return await call.answer("⛔ دسترسی غیرمجاز", show_alert=True)
    await call.message.answer(
        "🛡 <b>گزارش امنیت پایه</b>\n"
        "🟢 محدودیت نرخ درخواست: فعال\n"
        "🟢 کنترل دسترسی مالک: فعال\n"
        "🟢 کنترل دسترسی مدیر گروه: فعال\n"
        "🟢 اعتبارسنجی ورودی: فعال\n"
        "🟠 پایش شبکه و محافظت DDoS: وابسته به زیرساخت هاست"
    )
    await call.answer()


async def main():
    await db.init()
    if voice_player.enabled:
        try:
            await voice_player.start()
        except Exception:
            log.exception('Voice chat engine failed to start')
    me = await bot.get_me()
    log.info("MATIN started as @%s", me.username)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("MATIN stopped")
