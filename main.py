import asyncio
import logging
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

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(name)s | %(message)s")
log = logging.getLogger("matin")
if not settings.bot_token:
    raise RuntimeError("BOT_TOKEN را در Environment هاست تنظیم کنید.")

bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
db = Database(settings.database_path)
limiter = RateLimiter(limit=7, window=10, burst=2)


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
        "💎 برای مشاهده تعرفه‌ها، بخش خرید اشتراک را باز کنید.\n"\n        "برای شروع، یکی از دکمه‌های زیر را انتخاب کنید.\n\n"
        "⚠️ <i>استریم زنده ویس‌چت هنوز به موتور پخش متصل نشده است.</i>",
        reply_markup=home_keyboard(),
    )


SUBSCRIPTION_PLANS = {
    "year": ("یک‌ساله", "۱۲ ماه", "۸۴۰٬۰۰۰ تومان"),
    "six": ("شش‌ماهه", "۶ ماه", "۴۲۰٬۰۰۰ تومان"),
    "three": ("سه‌ماهه", "۳ ماه", "۲۱۰٬۰۰۰ تومان"),
    "two": ("دوماهه", "۲ ماه", "۱۴۰٬۰۰۰ تومان"),
    "one": ("یک‌ماهه", "۱ ماه", "۷۰٬۰۰۰ تومان"),
}


async def show_pricing(message: Message):
    await message.answer(
        "╭━━ 💎 <b>پلن‌های اشتراک MATIN</b> ━━╮\\n"
        "🏆 یک‌ساله: <b>۸۴۰٬۰۰۰ تومان</b>\\n"
        "💠 شش‌ماهه: <b>۴۲۰٬۰۰۰ تومان</b>\\n"
        "🥇 سه‌ماهه: <b>۲۱۰٬۰۰۰ تومان</b>\\n"
        "🎵 دوماهه: <b>۱۴۰٬۰۰۰ تومان</b>\\n"
        "✨ یک‌ماهه: <b>۷۰٬۰۰۰ تومان</b>\\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯\\n"
        f"💬 پشتیبانی خرید: @{escape(settings.support_username)}\\n"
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
        "▫️ /play نام آهنگ — ثبت درخواست\n"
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


@dp.message(Command("play"))
async def play_cmd(message: Message):
    if not await allowed(message):
        return
    if not is_group(message):
        return await message.answer("🎧 این دستور را داخل گروه تلگرام اجرا کنید.")
    if not await db.is_enabled(message.chat.id):
        return await message.answer("⏸ درخواست موسیقی در این گروه موقتاً غیرفعال است.")
    title = safe_title((message.text or "").partition(" ")[2])
    if not title:
        return await message.answer("⚠️ نام آهنگ معتبر نیست یا بیش از حد طولانی است.\nنمونه: <code>/play نام آهنگ</code>")
    try:
        track_id = await db.add_track(message.chat.id, message.from_user.id, title, settings.max_queue)
    except ValueError:
        return await message.answer(f"🚦 ظرفیت صف ({settings.max_queue}) تکمیل شده است.")
    await message.answer(
        "╭━━ <b>درخواست ثبت شد</b> ━━╮\n"
        f"🎵 عنوان: <b>{escape(title)}</b>\n"
        f"🆔 شناسه: <code>#{track_id}</code>\n"
        "📌 وضعیت: <i>در صف درخواست‌ها</i>\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯\n"
        "برای دیدن فهرست، /queue را بزنید.\n"
        "ℹ️ <i>ثبت صف فعال است؛ پخش زنده هنوز راه‌اندازی نشده است.</i>"
    )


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
        "🟢 ضداسپم پایه: فعال\n"
        "🟠 استریم ویس‌چت: متصل نشده\n"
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
        "💎 <b>مرکز خرید اشتراک MATIN</b>\\nیکی از پلن‌ها را انتخاب کنید:",
        reply_markup=pricing_keyboard(),
    )
    await call.answer()


@dp.callback_query(F.data.startswith("plan:"))
async def cb_select_plan(call: CallbackQuery):
    plan_key = call.data.split(":", 1)[1]
    plan = SUBSCRIPTION_PLANS.get(plan_key)
    if not plan:
        return await call.answer("پلن نامعتبر است.", show_alert=True)
    name, duration, price = plan
    await call.message.answer(
        "╭━━ 💎 <b>درخواست خرید اشتراک</b> ━━╮\\n"
        f"🎫 پلن: <b>{name}</b>\\n"
        f"⏳ مدت: <b>{duration}</b>\\n"
        f"💰 مبلغ: <b>{price}</b>\\n"
        "╰━━━━━━━━━━━━━━━━━━━━╯\\n"
        f"💬 برای هماهنگی پرداخت و فعال‌سازی با @{escape(settings.support_username)} پیام بدهید.\\n"
        "⚠️ پرداخت و فعال‌سازی فعلاً دستی است؛ این پیام به‌معنی ثبت پرداخت نیست.",
        reply_markup=selected_plan_keyboard(),
    )
    await call.answer("پلن انتخاب شد.")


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
    me = await bot.get_me()
    log.info("MATIN started as @%s", me.username)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        log.info("MATIN stopped")
