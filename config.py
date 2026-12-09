import os
from dotenv import load_dotenv
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = [int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()]
START_BALANCE = 100
DAILY_BONUS = 50
WORK_COOLDOWN = 60
WORK_MIN = 10
WORK_MAX = 50
SHOP_ITEMS = {
    "vip":      ("⭐ VIP", 500, "Статус VIP + доступ к /vip"),
    "premium":  ("💎 Premium", 1500, "Статус Premium + бонус к работе x2"),
    "lucky":    ("🍀 Удача", 300, "Шанс выиграть в казино выше"),
    "shield":   ("🛡 Щит", 400, "Защита от кражи баланса"),
}
CASINO_MIN_BET = 10
CASINO_MAX_BET = 1000
CASINO_WIN_CHANCE = 0.45
SLOT_SYMBOLS = ["🍒", "🍋", "🍇", "💎", "7️⃣", "🎰"]
