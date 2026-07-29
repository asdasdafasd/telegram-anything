"""Точка входа: aiogram 3 bot + Scheduler для напоминаний."""
from __future__ import annotations

import asyncio
import logging
import time

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand

from .config import config
from .database import db
from .handlers import build_router
from .services.http import close_session

log = logging.getLogger(__name__)


async def _reminder_loop(bot: Bot) -> None:
    """Каждые 15 сек проверяем due-напоминания и рассылаем."""
    while True:
        try:
            now = int(time.time())
            for r in await db.due_reminders(now):
                try:
                    await bot.send_message(
                        r["user_id"],
                        f"⏰ <b>Напоминание #{r['id']}:</b>\n\n{r['text']}",
                    )
                except Exception as e:
                    log.warning("Failed to send reminder %s: %s", r["id"], e)
                finally:
                    await db.mark_reminder_fired(r["id"])
        except Exception as e:
            log.exception("reminder loop error: %s", e)
        await asyncio.sleep(15)


async def _set_bot_commands(bot: Bot) -> None:
    await bot.set_my_commands(
        [
            BotCommand(command="start",  description="🏠 Главное меню"),
            BotCommand(command="menu",   description="📋 Открыть меню"),
            BotCommand(command="help",   description="❓ Справка"),
            BotCommand(command="cancel", description="❌ Отменить действие"),
            BotCommand(command="about",  description="ℹ️ О боте"),
        ]
    )


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    if not config:
        raise RuntimeError("Config not loaded — check BOT_TOKEN in .env")

    # инициализация БД (переопределим путь на config)
    db.path = config.db_path
    await db.connect()

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(build_router())

    await _set_bot_commands(bot)
    log.info("Bot started as @%s", (await bot.get_me()).username)

    reminder_task = asyncio.create_task(_reminder_loop(bot))
    try:
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        reminder_task.cancel()
        try:
            await reminder_task
        except asyncio.CancelledError:
            pass
        await bot.session.close()
        await close_session()
        await db.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
