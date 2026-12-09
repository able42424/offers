# ============ handlers.py ============
import asyncio
import html
import random
import time

from aiogram import BaseMiddleware, Bot, F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandObject, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message

from config import (
    ADMIN_IDS, START_BALANCE, DAILY_BONUS, WORK_COOLDOWN, SHOP_ITEMS,
    CASINO_MIN_BET, CASINO_MAX_BET,
)
from database import (
    get_user, create_user, update_user, change_balance,
    add_note, get_notes, delete_note,
    top_users, all_users_count, all_users_ids,
)
from keyboards import (
    main_menu_kb, back_kb, shop_kb, games_kb, rps_kb, admin_kb,
)
from utils import (
    format_money, work_income, casino_win_chance, slots_result, rps_winner,
)

router = Router()

RPS_REWARD = 20          # награда за победу в камень/ножницы/бумага
STEAL_COOLDOWN = 300     # секунд между попытками кражи
_steal_cd: dict[int, float] = {}

RPS_NAMES = {"rock": "🪨", "scissors": "✂️", "paper": "📄"}


# ---------- вспомогательное ----------
def is_admin(uid: int) -> bool:
    return uid in ADMIN_IDS


def esc(s) -> str:
    return html.escape(s or "")


def fmt_left(sec) -> str:
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    parts = []
    if h:
        parts.append(f"{h} ч")
    if m:
        parts.append(f"{m} мин")
    if s or not parts:
        parts.append(f"{s} сек")
    return " ".join(parts)


def statuses(u: dict) -> str:
    out = [name for key, (name, _, _) in SHOP_ITEMS.items() if u.get(key)]
    return ", ".join(out) or "нет"


class Form(StatesGroup):
    bet = State()
    broadcast = State()
    ban = State()
    unban = State()
    give = State()


# ---------- middleware: регистрация + проверка бана ----------
class UserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):
        user = event.from_user
        if user and not user.is_bot:
            u = await get_user(user.id)
            if not u:
                await create_user(user.id, user.username, user.first_name)
                if START_BALANCE:
                    await change_balance(user.id, START_BALANCE, "start_bonus")
                u = await get_user(user.id)
            if u and u["banned"] and not is_admin(user.id):
                if isinstance(event, CallbackQuery):
                    await event.answer("🚫 Вы забанены", show_alert=True)
                return
        return await handler(event, data)


router.message.outer_middleware(UserMiddleware())
router.callback_query.outer_middleware(UserMiddleware())


# ---------- отмена ----------
@router.message(StateFilter("*"), Command("cancel"))
@router.message(StateFilter("*"), F.text.lower() == "отмена")
async def cancel(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("❌ Отменено.", reply_markup=main_menu_kb(is_admin(m.from_user.id)))


# ---------- /start, /menu, помощь ----------
@router.message(CommandStart())
async def cmd_start(m: Message, state: FSMContext):
    await state.clear()
    u = await get_user(m.from_user.id)
    await m.answer(
        f"👋 Привет, <b>{esc(m.from_user.first_name)}</b>!\n\n"
        f"Твой баланс: <b>{format_money(u['balance'])}</b> 💰\n"
        f"Выбирай действие в меню ниже.",
        reply_markup=main_menu_kb(is_admin(m.from_user.id)),
    )


@router.message(Command("menu"))
async def cmd_menu(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("🏠 Главное меню", reply_markup=main_menu_kb(is_admin(m.from_user.id)))


HELP_TEXT = (
    "❓ <b>Помощь</b>\n\n"
    "👤 Профиль — твоя статистика\n"
    "💰 Баланс — сколько у тебя монет\n"
    "🎁 Бонус — ежедневная награда (раз в 24 ч)\n"
    "💼 Работа — заработок раз в минуту\n"
    "🛒 Магазин — покупка статусов\n"
    "🎮 Игры — казино, слоты, камень/ножницы/бумага\n"
    "🏆 Топ — самые богатые\n\n"
    "<b>Команды:</b>\n"
    "/note текст — добавить заметку\n"
    "/delnote номер — удалить заметку\n"
    "/vip — для владельцев VIP\n"
    "/steal — ответом на сообщение игрока: попытка кражи\n"
    "/cancel — отменить текущее действие"
)


@router.message(F.text == "❓ Помощь")
@router.message(Command("help"))
async def help_cmd(m: Message, state: FSMContext):
    await state.clear()
    await m.answer(HELP_TEXT)


# ---------- профиль / баланс ----------
@router.message(F.text == "👤 Профиль")
async def profile(m: Message, state: FSMContext):
    await state.clear()
    u = await get_user(m.from_user.id)
    reg = time.strftime("%d.%m.%Y", time.localtime(u["reg_date"] or time.time()))
    await m.answer(
        f"👤 <b>Профиль</b>\n\n"
        f"Имя: {esc(u['first_name'])}\n"
        f"ID: <code>{u['user_id']}</code>\n"
        f"💰 Баланс: <b>{format_money(u['balance'])}</b>\n"
        f"🏅 Статусы: {statuses(u)}\n"
        f"✅ Побед: {u['wins']}  ❌ Поражений: {u['losses']}\n"
        f"⚠️ Предупреждений: {u['warns']}\n"
        f"📅 Регистрация: {reg}"
    )


@router.message(F.text == "💰 Баланс")
async def balance(m: Message, state: FSMContext):
    await state.clear()
    u = await get_user(m.from_user.id)
    await m.answer(f"💰 Твой баланс: <b>{format_money(u['balance'])}</b>")


# ---------- бонус / работа ----------
@router.message(F.text == "🎁 Бонус")
async def daily(m: Message, state: FSMContext):
    await state.clear()
    u = await get_user(m.from_user.id)
    now = int(time.time())
    left = u["last_daily"] + 86400 - now
    if left > 0:
        await m.answer(f"⏳ Бонус уже получен. Приходи через <b>{fmt_left(left)}</b>.")
        return
    await change_balance(m.from_user.id, DAILY_BONUS, "daily")
    await update_user(m.from_user.id, last_daily=now)
    u = await get_user(m.from_user.id)
    await m.answer(
        f"🎁 Ты получил <b>{DAILY_BONUS}</b> 💰\n"
        f"Баланс: <b>{format_money(u['balance'])}</b>"
    )


@router.message(F.text == "💼 Работа")
async def work(m: Message, state: FSMContext):
    await state.clear()
    u = await get_user(m.from_user.id)
    now = int(time.time())
    left = u["last_work"] + WORK_COOLDOWN - now
    if left > 0:
        await m.answer(f"⏳ Ты устал. Отдохни ещё <b>{fmt_left(left)}</b>.")
        return
    income = work_income(u["premium"])
    await change_balance(m.from_user.id, income, "work")
    await update_user(m.from_user.id, last_work=now)
    u = await get_user(m.from_user.id)
    extra = " (Premium x2 💎)" if u["premium"] else ""
    await m.answer(
        f"💼 Ты поработал и заработал <b>{income}</b> 💰{extra}\n"
        f"Баланс: <b>{format_money(u['balance'])}</b>"
    )


# ---------- магазин ----------
@router.message(F.text == "🛒 Магазин")
async def shop(m: Message, state: FSMContext):
    await state.clear()
    u = await get_user(m.from_user.id)
    lines = [
        f"{name} — <b>{price}</b>💰\n<i>{desc}</i>"
        for name, price, desc in SHOP_ITEMS.values()
    ]
    await m.answer(
        "🛒 <b>Магазин</b>\n\n" + "\n\n".join(lines) +
        f"\n\nТвой баланс: <b>{format_money(u['balance'])}</b>",
        reply_markup=shop_kb(),
    )


@router.callback_query(F.data.startswith("buy:"))
async def buy(cb: CallbackQuery):
    item_id = cb.data.split(":", 1)[1]
    if item_id not in SHOP_ITEMS:
        await cb.answer("Товар не найден", show_alert=True)
        return
    name, price, _ = SHOP_ITEMS[item_id]
    u = await get_user(cb.from_user.id)
    if u[item_id]:
        await cb.answer(f"У тебя уже есть {name}", show_alert=True)
        return
    if u["balance"] < price:
        await cb.answer(
            f"Не хватает монет. Нужно {price}, у тебя {u['balance']}", show_alert=True
        )
        return
    await change_balance(cb.from_user.id, -price, f"buy:{item_id}")
    await update_user(cb.from_user.id, **{item_id: 1})
    await cb.answer(f"✅ Куплено: {name}", show_alert=True)


@router.message(Command("vip"))
async def vip_cmd(m: Message):
    u = await get_user(m.from_user.id)
    if not u["vip"]:
        await m.answer("⭐ Эта команда только для VIP. Купи статус в магазине.")
        return
    await m.answer(
        "⭐ <b>VIP-зона</b>\n\nДобро пожаловать! Твой статус активен навсегда."
    )


# ---------- кража (использует щит) ----------
@router.message(Command("steal"))
async def steal(m: Message):
    if not m.reply_to_message or not m.reply_to_message.from_user:
        await m.answer("Ответь командой /steal на сообщение игрока.")
        return
    victim = m.reply_to_message.from_user
    if victim.is_bot or victim.id == m.from_user.id:
        await m.answer("Нельзя красть у себя или у бота.")
        return
    left = _steal_cd.get(m.from_user.id, 0) + STEAL_COOLDOWN - time.time()
    if left > 0:
        await m.answer(f"⏳ Подожди ещё {fmt_left(left)}.")
        return
    v = await get_user(victim.id)
    if not v:
        await m.answer("Этот игрок ещё не зарегистрирован в боте.")
        return
    _steal_cd[m.from_user.id] = time.time()
    if v["shield"]:
        await m.answer("🛡 У жертвы есть щит — кража не удалась.")
        return
    if v["balance"] < 50:
        await m.answer("У него слишком мало монет.")
        return
    if random.random() < 0.4:
        amount = min(100, max(1, v["balance"] // 10))
        await change_balance(victim.id, -amount, f"stolen_by:{m.from_user.id}")
        await change_balance(m.from_user.id, amount, f"steal:{victim.id}")
        await m.answer(f"🦹 Успех! Ты украл <b>{amount}</b> 💰")
    else:
        u = await get_user(m.from_user.id)
        fine = min(u["balance"], 30)
        if fine:
            await change_balance(m.from_user.id, -fine, "steal_fail")
        await m.answer(f"🚨 Тебя поймали! Штраф: <b>{fine}</b> 💰")


# ---------- игры ----------
@router.message(F.text == "🎮 Игры")
async def games(m: Message, state: FSMContext):
    await state.clear()
    await m.answer("🎮 <b>Выбери игру:</b>", reply_markup=games_kb())


@router.callback_query(F.data == "game:rps")
async def game_rps(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    await cb.message.edit_text(
        f"🪨✂️📄 <b>Камень, ножницы, бумага</b>\nПобеда = +{RPS_REWARD} 💰\n\nВыбирай:",
        reply_markup=rps_kb(),
    )
    await cb.answer()


@router.callback_query(F.data.in_({"game:casino", "game:slots"}))
async def game_bet(cb: CallbackQuery, state: FSMContext):
    game = cb.data.split(":")[1]
    u = await get_user(cb.from_user.id)
    await state.set_state(Form.bet)
    await state.update_data(game=game)
    if game == "casino":
        chance = int(casino_win_chance(u["lucky"]) * 100)
        text = (
            f"🎲 <b>Казино</b>\nШанс выигрыша: <b>{chance}%</b> (выигрыш x2)\n"
        )
    else:
        text = (
            "🎰 <b>Слоты</b>\n"
            "3 одинаковых — x5 (7️⃣7️⃣7️⃣ с 🍀 — x7), 2 одинаковых — x1.5\n"
        )
    text += (
        f"\nСтавка от {CASINO_MIN_BET} до {CASINO_MAX_BET}.\n"
        f"Твой баланс: <b>{format_money(u['balance'])}</b>\n\n"
        "Отправь ставку числом или напиши «отмена»."
    )
    await cb.message.edit_text(text, reply_markup=back_kb())
    await cb.answer()


@router.callback_query(F.data.startswith("rps:"))
async def rps_play(cb: CallbackQuery):
    player = cb.data.split(":", 1)[1]
    if player not in RPS_NAMES:
        await cb.answer()
        return
    bot_choice = random.choice(list(RPS_NAMES))
    res = rps_winner(player, bot_choice)
    u = await get_user(cb.from_user.id)
    if res == "win":
        await change_balance(cb.from_user.id, RPS_REWARD, "rps_win")
        await update_user(cb.from_user.id, wins=u["wins"] + 1)
        result = f"🎉 Ты выиграл! +{RPS_REWARD} 💰"
    elif res == "lose":
        await update_user(cb.from_user.id, losses=u["losses"] + 1)
        result = "😕 Ты проиграл."
    else:
        result = "🤝 Ничья."
    u = await get_user(cb.from_user.id)
    text = (
        f"Ты: {RPS_NAMES[player]}   Бот: {RPS_NAMES[bot_choice]}\n\n"
        f"{result}\nБаланс: <b>{format_money(u['balance'])}</b>\n\nЕщё раз?"
    )
    try:
        await cb.message.edit_text(text, reply_markup=rps_kb())
    except TelegramBadRequest:
        pass
    await cb.answer()


@router.callback_query(F.data == "back_main")
async def back_main(cb: CallbackQuery, state: FSMContext):
    await state.clear()
    try:
        await cb.message.delete()
    except Exception:
        pass
    await cb.message.answer(
        "🏠 Главное меню", reply_markup=main_menu_kb(is_admin(cb.from_user.id))
    )
    await cb.answer()


# ---------- заметки ----------
@router.message(F.text == "📝 Заметки")
async def notes_menu(m: Message, state: FSMContext):
    await state.clear()
    notes = await get_notes(m.from_user.id)
    if notes:
        lines = [f"<b>#{nid}</b> — {esc(text[:200])}" for nid, text, _ in notes[:15]]
        body = "\n".join(lines)
        if len(notes) > 15:
            body += f"\n… и ещё {len(notes) - 15}"
    else:
        body = "<i>Заметок пока нет.</i>"
    await m.answer(
        f"📝 <b>Твои заметки</b>\n\n{body}\n\n"
        "➕ /note текст — добавить\n🗑 /delnote номер — удалить"
    )


@router.message(Command("note"))
async def note_add(m: Message, command: CommandObject):
    text = (command.args or "").strip()
    if not text:
        await m.answer("Использование: <code>/note текст заметки</code>")
        return
    if len(text) > 500:
        await m.answer("Заметка слишком длинная (максимум 500 символов).")
        return
    await add_note(m.from_user.id, text)
    await m.answer("✅ Заметка сохранена.")


@router.message(Command("delnote"))
async def note_del(m: Message, command: CommandObject):
    arg = (command.args or "").strip().lstrip("#")
    if not arg.isdigit():
        await m.answer("Использование: <code>/delnote номер</code>")
        return
    ok = await delete_note(int(arg), m.from_user.id)
    await m.answer("🗑 Заметка удалена." if ok else "Заметка с таким номером не найдена.")


# ---------- топ ----------
@router.message(F.text == "🏆 Топ")
async def top(m: Message, state: FSMContext):
    await state.clear()
    rows = await top_users(10)
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for i, (uid, first_name, username, bal) in enumerate(rows):
        name = esc(first_name) or (f"@{esc(username)}" if username else str(uid))
        mark = medals[i] if i < 3 else f"{i + 1}."
        lines.append(f"{mark} {name} — <b>{format_money(bal)}</b> 💰")
    await m.answer("🏆 <b>Топ богачей</b>\n\n" + ("\n".join(lines) or "Пока никого нет."))


# ---------- админ-панель ----------
@router.message(F.text == "⚙️ Админ-панель")
async def admin_panel(m: Message, state: FSMContext):
    await state.clear()
    if not is_admin(m.from_user.id):
        return
    await m.answer("⚙️ <b>Админ-панель</b>", reply_markup=admin_kb())


@router.callback_query(F.data.startswith("admin:"))
async def admin_cb(cb: CallbackQuery, state: FSMContext):
    if not is_admin(cb.from_user.id):
        await cb.answer("Нет доступа", show_alert=True)
        return
    action = cb.data.split(":", 1)[1]

    if action == "stats":
        n = await all_users_count()
        await cb.message.answer(f"📊 Пользователей в базе: <b>{n}</b>")
    elif action == "users":
        rows = await top_users(30)
        lines = [
            f"<code>{uid}</code> {esc(fn)} — {format_money(bal)}"
            for uid, fn, un, bal in rows
        ]
        await cb.message.answer(
            "📋 <b>Пользователи (топ 30 по балансу):</b>\n\n" + ("\n".join(lines) or "пусто")
        )
    elif action == "broadcast":
        await state.set_state(Form.broadcast)
        await cb.message.answer("📢 Отправь текст рассылки (или «отмена»).")
    elif action == "ban":
        await state.set_state(Form.ban)
        await cb.message.answer("🚫 Отправь ID пользователя для бана (или «отмена»).")
    elif action == "unban":
        await state.set_state(Form.unban)
        await cb.message.answer("✅ Отправь ID пользователя для разбана (или «отмена»).")
    elif action == "give":
        await state.set_state(Form.give)
        await cb.message.answer(
            "💰 Отправь: <code>ID сумма</code>\nНапример: <code>123456789 500</code>"
        )
    await cb.answer()


@router.message(Form.broadcast)
async def do_broadcast(m: Message, state: FSMContext, bot: Bot):
    if not is_admin(m.from_user.id):
        await state.clear()
        return
    if not m.text:
        await m.answer("Нужен текст. Отправь текст или «отмена».")
        return
    await state.clear()
    ids = await all_users_ids()
    await m.answer(f"📢 Рассылка запущена, получателей: {len(ids)}")
    ok = fail = 0
    for uid in ids:
        try:
            await bot.send_message(uid, m.html_text)
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.05)
    await m.answer(f"✅ Готово.\nДоставлено: {ok}\nОшибок: {fail}")


@router.message(Form.ban)
async def do_ban(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        await state.clear()
        return
    if not m.text or not m.text.strip().lstrip("-").isdigit():
        await m.answer("Нужен числовой ID или «отмена».")
        return
    uid = int(m.text.strip())
    if is_admin(uid):
        await m.answer("Нельзя забанить админа.")
        return
    if not await get_user(uid):
        await m.answer("Пользователь не найден в базе.")
        return
    await update_user(uid, banned=1)
    await state.clear()
    await m.answer(f"🚫 Пользователь <code>{uid}</code> забанен.")


@router.message(Form.unban)
async def do_unban(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        await state.clear()
        return
    if not m.text or not m.text.strip().lstrip("-").isdigit():
        await m.answer("Нужен числовой ID или «отмена».")
        return
    uid = int(m.text.strip())
    if not await get_user(uid):
        await m.answer("Пользователь не найден в базе.")
        return
    await update_user(uid, banned=0)
    await state.clear()
    await m.answer(f"✅ Пользователь <code>{uid}</code> разбанен.")


@router.message(Form.give)
async def do_give(m: Message, state: FSMContext):
    if not is_admin(m.from_user.id):
        await state.clear()
        return
    parts = (m.text or "").split()
    if len(parts) != 2 or not parts[0].lstrip("-").isdigit() or not parts[1].lstrip("-").isdigit():
        await m.answer("Формат: <code>ID сумма</code> или «отмена».")
        return
    uid, amount = int(parts[0]), int(parts[1])
    if not await get_user(uid):
        await m.answer("Пользователь не найден в базе.")
        return
    await change_balance(uid, amount, f"admin_give:{m.from_user.id}")
    await state.clear()
    await m.answer(f"💰 Пользователю <code>{uid}</code> выдано <b>{amount}</b> монет.")


# ---------- обработка ставки (казино / слоты) ----------
# ВАЖНО: этот хендлер должен быть после обработчиков меню
@router.message(Form.bet)
async def process_bet(m: Message, state: FSMContext):
    if not m.text or not m.text.strip().isdigit():
        await m.answer("Введи ставку числом или напиши «отмена».")
        return
    bet = int(m.text.strip())
    if bet < CASINO_MIN_BET or bet > CASINO_MAX_BET:
        await m.answer(f"Ставка должна быть от {CASINO_MIN_BET} до {CASINO_MAX_BET}.")
        return
    u = await get_user(m.from_user.id)
    if u["balance"] < bet:
        await m.answer(f"Недостаточно монет. Твой баланс: {format_money(u['balance'])}")
        return

    data = await state.get_data()
    game = data.get("game", "casino")
    await state.clear()
    uid = m.from_user.id

    if game == "casino":
        if random.random() < casino_win_chance(u["lucky"]):
            await change_balance(uid, bet, "casino_win")
            await update_user(uid, wins=u["wins"] + 1)
            result = f"🎲 <b>Победа!</b> +{format_money(bet)} 💰"
        else:
            await change_balance(uid, -bet, "casino_lose")
            await update_user(uid, losses=u["losses"] + 1)
            result = f"🎲 <b>Проигрыш.</b> −{format_money(bet)} 💰"
    else:
        symbols, mult = slots_result(u["lucky"])
        net = int(bet * mult) - bet
        await change_balance(uid, net, "slots")
        if net > 0:
            await update_user(uid, wins=u["wins"] + 1)
            result = f"🎰 {' | '.join(symbols)}\n\n<b>Выигрыш x{mult}!</b> +{format_money(net)} 💰"
        else:
            await update_user(uid, losses=u["losses"] + 1)
            result = f"🎰 {' | '.join(symbols)}\n\n<b>Не повезло.</b> −{format_money(bet)} 💰"

    u = await get_user(uid)
    await m.answer(
        f"{result}\nБаланс: <b>{format_money(u['balance'])}</b>",
        reply_markup=games_kb(),
    )


# ---------- подключение ----------
def register_all(dp):
    dp.include_router(router)
