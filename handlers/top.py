from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from database import get_top
from basic_utils import STR, format_with_names

router = Router(name="top")

@router.message(Command("top"))
async def top_cmd(msg: Message):
    args = msg.text.split()
    mode = (args[1].lower() if len(args) > 1 else "normal").strip()
    column = "clicks" if mode == "normal" else "superclicks"
    title = "{normal_name}" if mode == "normal" else "{super_name}"

    data = get_top(column)
    if not data:
        return await msg.reply(STR("top_empty"))

    lines = [format_with_names(STR("top_header"), type=format_with_names(title))]
    for i, (name, count) in enumerate(data, 1):
        lines.append(STR("top_entry").format(index=i, name=name, count=count))
    await msg.reply("\n".join(lines))
