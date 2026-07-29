"""Главное меню, /start, /help, /about, роутинг категорий."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..database import db
from ..keyboards import (
    kb_ai, kb_ent, kb_fav, kb_img, kb_info, kb_media, kb_prod,
    kb_settings, kb_social, kb_text, kb_translate, kb_utils, main_menu,
)

router = Router(name="start")


WELCOME = (
    "👋 <b>Привет, {name}!</b>\n\n"
    "Я — <b>Telegram Anything Bot</b> 🤖\n"
    "Умею <b>всё</b>: AI, загрузка видео, погода, курсы, переводы, "
    "заметки, напоминания, обработка фото, генерация паролей, "
    "гороскоп, мемы и ещё <b>100+ функций</b>.\n\n"
    "👇 Выберите категорию:"
)

HELP_TEXT = (
    "<b>📖 Справка</b>\n\n"
    "• <b>/start</b> — главное меню\n"
    "• <b>/menu</b> — то же самое\n"
    "• <b>/help</b> — этот текст\n"
    "• <b>/cancel</b> — отменить текущее действие\n"
    "• <b>/about</b> — о боте\n\n"
    "Внутри бот полностью управляется <b>кнопками</b> — просто следуйте меню.\n"
    "В любой момент можно нажать «🏠 Главное меню».\n\n"
    "🔑 <b>Расширенные функции</b> (AI, погода, новости, фильмы) требуют "
    "бесплатных API-ключей. Список — в файле <code>.env.example</code>."
)

ABOUT_TEXT = (
    "<b>ℹ️ О боте</b>\n\n"
    "🤖 <b>Telegram Anything Bot</b> — швейцарский нож в Telegram.\n\n"
    "📦 <b>Категории:</b>\n"
    "• 🤖 AI-помощник (LLaMA-3, генерация картинок)\n"
    "• 🎬 Медиа & Загрузки (YouTube, TikTok, Instagram…)\n"
    "• 🛠 Утилиты (QR, пароли, конвертеры, хэши…)\n"
    "• 🌍 Инфо (погода, курсы, новости, крипта, IP…)\n"
    "• 🌐 Переводчик (100+ языков, TTS, STT)\n"
    "• 🎮 Развлечения (мемы, гороскоп, викторина…)\n"
    "• 📝 Продуктивность (заметки, задачи, Pomodoro)\n"
    "• 🖼 Обработка фото (ресайз, фильтры, EXIF)\n"
    "• ✍️ Текстовые инструменты (транслит, Zalgo, slug…)\n"
    "• 👤 Соц. & Профили\n\n"
    "🆓 <b>Все внешние API — бесплатные</b>.\n"
    "🔒 Данные хранятся локально в SQLite и не передаются третьим лицам.\n\n"
    "💻 Сделано с ❤️ на aiogram 3."
)


async def _register(msg: Message | CallbackQuery) -> None:
    u = msg.from_user
    if u:
        await db.upsert_user(u.id, u.username, u.full_name)


@router.message(CommandStart())
async def cmd_start(m: Message, state: FSMContext) -> None:
    await state.clear()
    await _register(m)
    await m.answer(
        WELCOME.format(name=m.from_user.first_name if m.from_user else "друг"),
        reply_markup=main_menu(),
    )


@router.message(Command("menu"))
async def cmd_menu(m: Message, state: FSMContext) -> None:
    await state.clear()
    await m.answer("🏠 <b>Главное меню</b>", reply_markup=main_menu())


@router.message(Command("help"))
async def cmd_help(m: Message) -> None:
    await m.answer(HELP_TEXT, reply_markup=main_menu())


@router.message(Command("about"))
async def cmd_about(m: Message) -> None:
    await m.answer(ABOUT_TEXT, reply_markup=main_menu())


@router.message(Command("cancel"))
async def cmd_cancel(m: Message, state: FSMContext) -> None:
    cur = await state.get_state()
    await state.clear()
    if cur:
        await m.answer("❌ Действие отменено.", reply_markup=main_menu())
    else:
        await m.answer("Нечего отменять.", reply_markup=main_menu())


# ---------------- Callback: возврат в главное меню ----------------
@router.callback_query(F.data == "home")
async def cb_home(c: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if c.message:
        try:
            await c.message.edit_text("🏠 <b>Главное меню</b>", reply_markup=main_menu())
        except Exception:
            await c.message.answer("🏠 <b>Главное меню</b>", reply_markup=main_menu())
    await c.answer()


# ---------------- Роутинг категорий ----------------
CATEGORY_MAP = {
    "cat:ai":       ("🤖 <b>AI-помощник</b>\nВыберите функцию:", kb_ai),
    "cat:media":    ("🎬 <b>Медиа &amp; Загрузки</b>\nВыберите функцию:", kb_media),
    "cat:utils":    ("🛠 <b>Утилиты</b>\nВыберите инструмент:", kb_utils),
    "cat:info":     ("🌍 <b>Инфо &amp; Мир</b>\nВыберите сервис:", kb_info),
    "cat:tr":       ("🌐 <b>Переводчик</b>\nВыберите режим:", kb_translate),
    "cat:ent":      ("🎮 <b>Развлечения</b>\nВыберите:", kb_ent),
    "cat:prod":     ("📝 <b>Продуктивность</b>\nВыберите:", kb_prod),
    "cat:img":      ("🖼 <b>Работа с фото</b>\nВыберите:", kb_img),
    "cat:text":     ("✍️ <b>Текстовые инструменты</b>\nВыберите:", kb_text),
    "cat:social":   ("👤 <b>Соц. &amp; Профили</b>\nВыберите:", kb_social),
    "cat:fav":      ("⭐ <b>Избранное</b>\nВыберите категорию:", kb_fav),
    "cat:settings": ("⚙️ <b>Настройки</b>", kb_settings),
}


@router.callback_query(F.data.startswith("cat:"))
async def cb_category(c: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    key = c.data or ""
    if key == "cat:help":
        if c.message:
            await c.message.edit_text(HELP_TEXT, reply_markup=main_menu())
        await c.answer(); return
    if key == "cat:about":
        if c.message:
            await c.message.edit_text(ABOUT_TEXT, reply_markup=main_menu())
        await c.answer(); return
    entry = CATEGORY_MAP.get(key)
    if not entry:
        await c.answer("Неизвестная категория", show_alert=True); return
    text, kb_func = entry
    if c.message:
        try:
            await c.message.edit_text(text, reply_markup=kb_func())
        except Exception:
            await c.message.answer(text, reply_markup=kb_func())
    await c.answer()
