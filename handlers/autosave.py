from aiogram import Router
from aiogram.types import Message
from database import add_chat, touch_user

router = Router()

@router.message()
async def on_group_message(msg: Message):
    if msg.chat.type in ("group", "supergroup"):
        add_chat(msg.chat.id)
        touch_user(msg.from_user.id, msg.from_user.full_name, msg.chat.id)
