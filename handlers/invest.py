import random, time, asyncio
from aiogram import Router, Bot, F
from aiogram.filters import Command
from aiogram.types import Message
from config import (
    INVEST_MIN_HOURS, INVEST_MAX_HOURS, INVEST_LOSE_CHANCE,
    INVEST_GROWTH_MIN, INVEST_GROWTH_MAX
)
from database import (
    touch_user, add_chat, get_user_clicks, update_clicks,
    add_investment, get_active_investments, pop_finished_investments
)
from basic_utils import STR, format_with_names, human_time_left

router = Router(name="investments")

@router.message(Command("invest"))
async def invest_cmd(msg: Message):
    if msg.chat.type in {"group", "supergroup"}:
        add_chat(msg.chat.id)
    parts = msg.text.split()
    if len(parts) != 3 or not (parts[1].isdigit() and parts[2].isdigit()):
        return await msg.reply(STR("invest_usage"))

    amount = int(parts[1])
    hours = int(parts[2])
    if hours < INVEST_MIN_HOURS or hours > INVEST_MAX_HOURS:
        return await msg.reply(
            STR("invest_hours_range").format(min_h=INVEST_MIN_HOURS, max_h=INVEST_MAX_HOURS)
        )

    uid, name = msg.from_user.id, msg.from_user.full_name
    touch_user(uid, name, msg.chat.id)
    current = get_user_clicks(uid)
    if amount <= 0 or current < amount:
        return await msg.reply(format_with_names(STR("invest_not_enough")))

    update_clicks(uid, -amount)
    add_investment(uid, name, msg.chat.id, amount, hours)
    await msg.reply(format_with_names(STR("invest_created"), name=name, amount=amount, hours=hours))

@router.message(Command("invest_status"))
async def invest_status(msg: Message):
    uid = msg.from_user.id
    data = get_active_investments(uid)
    if not data:
        return await msg.reply(STR("invest_status_empty"))

    lines = [STR("invest_status_header")]
    now = time.time()
    for i, inv in enumerate(data, 1):
        left = int(inv["end_time"] - now)
        lines.append(
            format_with_names(
                STR("invest_status_line"),
                index=i,
                amount=inv["amount"],
                time=human_time_left(left)
            )
        )
    await msg.reply("\n".join(lines))

async def investments_watcher(bot: Bot):
    """Периодически завершает инвестиции и уведомляет игроков в их чатах."""
    while True:
        finished = pop_finished_investments()
        for inv in finished:
            uid = inv["user_id"]
            name = inv["name"]
            chat_id = inv["chat_id"]
            amount = inv["amount"]

            # исход: fail / success
            if random.random() < INVEST_LOSE_CHANCE:
                try:
                    await bot.send_message(chat_id, format_with_names(
                        STR("invest_finished_fail"),
                        name=name, amount=amount
                    ))
                except Exception:
                    pass
                continue

            multiplier = round(random.uniform(INVEST_GROWTH_MIN, INVEST_GROWTH_MAX), 2)
            profit = int(amount * multiplier)
            update_clicks(uid, profit)
            try:
                await bot.send_message(chat_id, format_with_names(
                    STR("invest_finished_success"),
                    name=name, profit=profit, multiplier=multiplier
                ))
            except Exception:
                pass

        await asyncio.sleep(300)  # проверка каждые 5 минут
