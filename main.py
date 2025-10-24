import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.types import Message
from config import BOT_TOKEN
from database import init_db, add_chat, touch_user
from handlers import click, invite, top, profile, invest, autosave
from handlers.invest import investments_watcher
import logging

logging.basicConfig(level=logging.INFO)

async def main():
    logging.info("🚀 Bot is starting...")

    init_db()
    bot = Bot(BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    dp = Dispatcher()

    # регистрируем все роутеры
    dp.include_routers(
        click.router,
        top.router,
        profile.router,
        invest.router,
        invite.router,
        autosave.router,
    )

    # фоновые задачи: инвайты и инвестиции
    asyncio.create_task(invite.invite_task(bot))
    asyncio.create_task(investments_watcher(bot))

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
