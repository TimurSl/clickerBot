from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from database import get_counts, touch_user, add_chat
from basic_utils import STR, format_with_names

router = Router(name="profile")

@router.message(Command("profile"))
async def profile_cmd(msg: Message):
    if msg.chat.type in {"group", "supergroup"}:
        add_chat(msg.chat.id)

    print(f"[DEBUG] /profile from {msg.from_user.id}")
    uid, name = msg.from_user.id, msg.from_user.full_name
    touch_user(uid, name, msg.chat.id)
    normal, fast, sup, exp = get_counts(uid)
    text = format_with_names(
        STR("profile_header"),
        user=name,
        normal=normal,
        fast=fast,
        super=sup,
        exp=exp
    )
    await msg.reply(text)
