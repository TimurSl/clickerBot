import random, asyncio
from aiogram import Router, Bot, F
from aiogram.types import CallbackQuery, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from config import INVITE_INTERVAL, INVITE_TIMEOUT, INVITE_SUPERCLICK_CHANCE
from database import add_chat, get_all_chats, touch_user, inc_click, inc_superclick, inc_exp
from basic_utils import STR, format_with_names
from utils.media import send_click_image

router = Router(name="invite")

# active_invites: chat_id -> True (приглашение активно)
active_invites = {}

async def invite_task(bot: Bot):
    while True:
        await asyncio.sleep(INVITE_INTERVAL)
        chats = get_all_chats()
        for chat_id in chats:
            builder = InlineKeyboardBuilder()
            builder.row(
                InlineKeyboardButton(text=STR("invite_accept"), callback_data=f"accept"),
                InlineKeyboardButton(text=STR("invite_decline"), callback_data=f"decline")
            )
            active_invites[chat_id] = True
            try:
                await bot.send_message(chat_id, format_with_names(STR("invite_message")), reply_markup=builder.as_markup())
            except Exception:
                # чат мог быть удалён/бот удалён
                active_invites.pop(chat_id, None)
                continue

        # окно активности
        await asyncio.sleep(INVITE_TIMEOUT)
        for chat_id in list(active_invites.keys()):
            active_invites.pop(chat_id, None)

@router.callback_query(F.data == "accept")
async def accept_invite(callback: CallbackQuery):
    chat_id = callback.message.chat.id
    if not active_invites.get(chat_id):
        return await callback.answer(STR("invite_expired"), show_alert=True)

    # только первое нажатие от любого пользователя — закрывает приглашение
    active_invites.pop(chat_id, None)

    uid, name = callback.from_user.id, callback.from_user.full_name
    touch_user(uid, name, chat_id)
    inc_exp(uid, 1)

    if random.random() <= INVITE_SUPERCLICK_CHANCE:
        inc_superclick(uid, 1)
        await send_click_image(
            callback.message,
            caption= "ВЫЕБАЛ МОМЕРА БЫСТРО! 💖🤤💖🤤",
            image_name="superclick.jpg",
            user=callback.from_user
        )
    else:
        inc_click(uid, 1)
        await send_click_image(
            callback.message,
            caption="ВЫЕБАЛ МОМЕРА! 💖🤤",
            image_name="clicked.jpg",
            user=callback.from_user
        )
    await callback.answer()

@router.callback_query(F.data == "decline")
async def decline_invite(callback: CallbackQuery):
    await callback.answer(STR("invite_declined_toast"), show_alert=True)
