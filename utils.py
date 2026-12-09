import random
from config import WORK_MIN, WORK_MAX


def format_money(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def work_income(premium: int) -> int:
    base = random.randint(WORK_MIN, WORK_MAX)
    return base * 2 if premium else base


def casino_win_chance(lucky: int) -> float:
    from config import CASINO_WIN_CHANCE
    return CASINO_WIN_CHANCE + (0.1 if lucky else 0)


def slots_result(lucky: int):
    from config import SLOT_SYMBOLS
    s = [random.choice(SLOT_SYMBOLS) for _ in range(3)]
    if s[0] == s[1] == s[2]:
        mult = 7 if (lucky and s[0] == "7️⃣") else 5
        return s, mult
    if s[0] == s[1] or s[1] == s[2] or s[0] == s[2]:
        return s, 1.5
    return s, 0


def rps_winner(player: str, bot: str) -> str:
    if player == bot:
        return "draw"
    beats = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
    return "win" if beats[player] == bot else "lose"
