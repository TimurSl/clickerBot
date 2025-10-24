import random


from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from config import CLICK_COOLDOWN, SUPERCLICK_COOLDOWN, SUPERCLICK_CHANCE
from database import (
    touch_user, add_chat, can_use, set_cooldown,
    inc_click, inc_superclick, inc_exp, get_counts, get_remaining_cd
)
from basic_utils import STR, format_with_names, human_time_left
from utils.media import send_click_image

router = Router(name="clicker")

@router.message(Command("ebatmomera"))
async def click_cmd(msg: Message):
    if msg.chat.type in {"group", "supergroup"}:
        add_chat(msg.chat.id)
    uid, name = msg.from_user.id, msg.from_user.full_name
    touch_user(uid, name, msg.chat.id)

    if not can_use(uid, "last_click", CLICK_COOLDOWN):
        left = get_remaining_cd(uid, "last_click", CLICK_COOLDOWN)
        return await msg.reply(format_with_names(STR("timeleft_click"), time=human_time_left(left)))
    inc_click(uid, 1)
    inc_exp(uid, 1)
    set_cooldown(uid, "last_click")
    clicks, _, _, _ = get_counts(uid)
    await send_click_image(
        msg,
        caption=f"ВЫЕБАЛ МОМЕРА!💖🤤 Всего: {clicks}",
        image_name="clicked.jpg"
    )

@router.message(Command("ebatmomerabistro"))
async def superclick_cmd(msg: Message):
    if msg.chat.type in {"group", "supergroup"}:
        add_chat(msg.chat.id)
    uid, name = msg.from_user.id, msg.from_user.full_name
    touch_user(uid, name, msg.chat.id)

    if not can_use(uid, "last_superclick", SUPERCLICK_COOLDOWN):
        left = get_remaining_cd(uid, "last_superclick", SUPERCLICK_COOLDOWN)
        return await msg.reply(format_with_names(STR("superclick_cooldown")))
    set_cooldown(uid, "last_superclick")
    inc_exp(uid, 1)
    if random.random() <= SUPERCLICK_CHANCE:
        inc_superclick(uid, 1)
        _, _, s, _ = get_counts(uid)
        await send_click_image(
            msg,
            caption=f"БЫСТРО ВЫЕБАЛ МОМЕРА!💖🤤 Всего: {s}",
            image_name="superclick.jpg"
        )
    else:
        await msg.reply(format_with_names(STR("superclick_fail")))

@router.message(Command("timeleft"))
async def timeleft_cmd(msg: Message):
    uid = msg.from_user.id
    left_click = get_remaining_cd(uid, "last_click", CLICK_COOLDOWN)
    left_super = get_remaining_cd(uid, "last_superclick", SUPERCLICK_COOLDOWN)
    lines = []
    lines.append(format_with_names(STR("timeleft_click"), time=human_time_left(left_click)))
    lines.append(format_with_names(STR("timeleft_super"), time=human_time_left(left_super)))
    await msg.reply("\n".join(lines))
