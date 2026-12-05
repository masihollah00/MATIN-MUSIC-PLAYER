from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def home_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🎧 راهنمای موزیک", callback_data="help"),
            InlineKeyboardButton(text="📡 وضعیت سرویس", callback_data="status"),
        ],
        [
            InlineKeyboardButton(text="🎼 صف درخواست‌ها", callback_data="queue_help"),
            InlineKeyboardButton(text="⭐ علاقه‌مندی‌ها", callback_data="favorites_help"),
        ],
        [InlineKeyboardButton(text="👑 پنل مالک", callback_data="owner")],
    ])

def owner_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 آمار سامانه", callback_data="owner_stats")],
        [InlineKeyboardButton(text="🛡 وضعیت امنیت", callback_data="security_status")],
        [InlineKeyboardButton(text="📚 راهنمای مدیریت", callback_data="help")],
    ])
