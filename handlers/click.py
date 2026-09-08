import random

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from basic_utils import STR, format_with_names, human_time_left
from config import (
    CLICK_COOLDOWN,
    SOSATEL_COOLDOWN,
    SUPERCLICK_CHANCE,
    SUPERCLICK_COOLDOWN,
)
from database import (
    add_chat,
    get_counts,
    get_remaining_cd,
    inc_click,
    inc_exp,
    inc_sosatel,
    inc_superclick,
    touch_user,
    try_use_cooldown,
)
from utils.media import send_click_image


router = Router(name="clicker")


async def _prepare_user(msg: Message) -> tuple[int, str]:
    if msg.chat.type in {"group", "supergroup"}:
        add_chat(msg.chat.id)
    user = msg.from_user
    touch_user(user.id, user.full_name, msg.chat.id)
    return user.id, user.full_name


async def _cooldown_message(
    msg: Message,
    user_id: int,
    field: str,
    cooldown: int,
    key: str,
) -> None:
    left = get_remaining_cd(user_id, field, cooldown)
    await msg.reply(format_with_names(STR(key), time=human_time_left(left)))


@router.message(Command("ebatmomera"))
async def click_cmd(msg: Message) -> None:
    user_id, _ = await _prepare_user(msg)
    if not try_use_cooldown(user_id, "last_click", CLICK_COOLDOWN):
        await _cooldown_message(
            msg,
            user_id,
            "last_click",
            CLICK_COOLDOWN,
            "timeleft_click",
        )
        return

    inc_click(user_id)
    inc_exp(user_id)
    clicks, _, _, _, _ = get_counts(user_id)
    await send_click_image(
        msg,
        caption=f"ВЫЕБАЛ МОМЕРА!💖🤤 Всего: {clicks}",
        image_name="clicked.jpg",
    )


@router.message(Command("ebatmomerabistro"))
async def superclick_cmd(msg: Message) -> None:
    user_id, _ = await _prepare_user(msg)
    if not try_use_cooldown(user_id, "last_superclick", SUPERCLICK_COOLDOWN):
        await msg.reply(STR("superclick_cooldown"))
        return

    inc_exp(user_id)
    if random.random() <= SUPERCLICK_CHANCE:
        inc_superclick(user_id)
        _, _, superclicks, _, _ = get_counts(user_id)
        await send_click_image(
            msg,
            caption=(
                "БЫСТРО ВЫЕБАЛ МОМЕРА!💖🤤 "
                f"Всего: {superclicks}"
            ),
            image_name="superclick.jpg",
        )
    else:
        await msg.reply(STR("superclick_fail"))


@router.message(Command("sosatmomeru"))
async def sosatel_cmd(msg: Message) -> None:
    """Register the new score type using the basic click response for now."""
    user_id, _ = await _prepare_user(msg)
    if not try_use_cooldown(user_id, "last_sosatel", SOSATEL_COOLDOWN):
        await _cooldown_message(
            msg,
            user_id,
            "last_sosatel",
            SOSATEL_COOLDOWN,
            "timeleft_sosatel",
        )
        return

    inc_sosatel(user_id)
    inc_exp(user_id)
    sosatel_clicks = get_counts(user_id)[3]
    await send_click_image(
        msg,
        caption=f"ОТСОСАЛ МОМЕРУ!💖🤤 Всего: {sosatel_clicks}",
        image_name="otsos.jpg",
    )


@router.message(Command("timeleft"))
async def timeleft_cmd(msg: Message) -> None:
    user_id = msg.from_user.id
    lines = [
        format_with_names(
            STR("timeleft_click"),
            time=human_time_left(
                get_remaining_cd(user_id, "last_click", CLICK_COOLDOWN)
            ),
        ),
        format_with_names(
            STR("timeleft_super"),
            time=human_time_left(
                get_remaining_cd(user_id, "last_superclick", SUPERCLICK_COOLDOWN)
            ),
        ),
        format_with_names(
            STR("timeleft_sosatel"),
            time=human_time_left(
                get_remaining_cd(user_id, "last_sosatel", SOSATEL_COOLDOWN)
            ),
        ),
    ]
    await msg.reply("\n".join(lines))
