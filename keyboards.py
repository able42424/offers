from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton
)


def main_menu_kb(is_admin: bool = False) -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="💰 Баланс")],
        [KeyboardButton(text="🛒 Магазин"), KeyboardButton(text="🎮 Игры")],
        [KeyboardButton(text="📝 Заметки"), KeyboardButton(text="🏆 Топ")],
        [KeyboardButton(text="🎁 Бонус"), KeyboardButton(text="💼 Работа")],
        [KeyboardButton(text="❓ Помощь")],
    ]
    if is_admin:
        rows.append([KeyboardButton(text="⚙️ Админ-панель")])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)


def back_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")]
    ])


def shop_kb():
    from config import SHOP_ITEMS
    buttons = []
    for item_id, (name, price, _) in SHOP_ITEMS.items():
        buttons.append([InlineKeyboardButton(
            text=f"{name} — {price}💰", callback_data=f"buy:{item_id}"
        )])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def games_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎲 Казино", callback_data="game:casino")],
        [InlineKeyboardButton(text="🎰 Слоты", callback_data="game:slots")],
        [InlineKeyboardButton(text="🪨 Камень/Ножницы/Бумага",
                              callback_data="game:rps")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")],
    ])


def rps_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🪨", callback_data="rps:rock"),
            InlineKeyboardButton(text="✂️", callback_data="rps:scissors"),
            InlineKeyboardButton(text="📄", callback_data="rps:paper"),
        ],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")],
    ])


def admin_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin:stats")],
        [InlineKeyboardButton(text="📢 Рассылка", callback_data="admin:broadcast")],
        [InlineKeyboardButton(text="🚫 Бан", callback_data="admin:ban")],
        [InlineKeyboardButton(text="✅ Разбан", callback_data="admin:unban")],
        [InlineKeyboardButton(text="💰 Выдать монеты", callback_data="admin:give")],
        [InlineKeyboardButton(text="📋 Список пользователей", callback_data="admin:users")],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data="back_main")],
    ])
