from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def home_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎵 راهنمای دستورات", callback_data="help"),
         InlineKeyboardButton(text="📊 وضعیت", callback_data="status")],
        [InlineKeyboardButton(text="👑 پنل مالک", callback_data="owner")]
    ])

def owner_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📈 آمار ربات", callback_data="owner_stats")],
        [InlineKeyboardButton(text="🔄 بررسی وضعیت", callback_data="status")]
    ])
