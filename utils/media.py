import os
from aiogram.types import FSInputFile, Message, User

from utils.formatting import format_user_link

async def send_click_image(msg: Message, caption: str, image_name: str, user: User = None):
    if user:
        user_text = format_user_link(user)
    else:
        user_text = format_user_link(msg.from_user)

    full_caption = f"{user_text} {caption}"

    path = os.path.join("assets", image_name)
    if os.path.exists(path):
        await msg.answer_photo(FSInputFile(path), caption=full_caption)
    else:
        await msg.reply(full_caption)
