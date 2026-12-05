from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

SUPPORT_URL = "https://t.me/fyckiyr"


def home_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎧 راهنمای موزیک", callback_data="help"),
            InlineKeyboardButton(text="📡 وضعیت سرویس", callback_data="status"),
        ],
        [
            InlineKeyboardButton(text="💎 خرید اشتراک", callback_data="buy_menu"),
            InlineKeyboardButton(text="🎼 صف درخواست‌ها", callback_data="queue_help"),
        ],
        [
            InlineKeyboardButton(text="⭐ علاقه‌مندی‌ها", callback_data="favorites_help"),
            InlineKeyboardButton(text="💬 پشتیبانی و خرید", url=SUPPORT_URL),
        ],
        [InlineKeyboardButton(text="👑 پنل مالک", callback_data="owner")],
    ])


def pricing_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏆 یک‌ساله | ۸۴۰ هزار تومان", callback_data="plan:year")],
        [InlineKeyboardButton(text="💠 شش‌ماهه | ۴۲۰ هزار تومان", callback_data="plan:six")],
        [InlineKeyboardButton(text="🥇 سه‌ماهه | ۲۱۰ هزار تومان", callback_data="plan:three")],
        [InlineKeyboardButton(text="🎵 دوماهه | ۱۴۰ هزار تومان", callback_data="plan:two")],
        [InlineKeyboardButton(text="✨ یک‌ماهه | ۷۰ هزار تومان", callback_data="plan:one")],
        [InlineKeyboardButton(text="💬 ارتباط با پشتیبانی", url=SUPPORT_URL)],
        [InlineKeyboardButton(text="↩️ بازگشت به منوی اصلی", callback_data="home")],
    ])


def selected_plan_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 ثبت سفارش نزد پشتیبانی", url=SUPPORT_URL)],
        [InlineKeyboardButton(text="💎 مشاهده همه پلن‌ها", callback_data="buy_menu")],
    ])


def owner_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 آمار سامانه", callback_data="owner_stats")],
        [InlineKeyboardButton(text="🛡 وضعیت امنیت", callback_data="security_status")],
        [InlineKeyboardButton(text="📚 راهنمای مدیریت", callback_data="help")],
    ])
