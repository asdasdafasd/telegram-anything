"""Настройки: город, TZ, очистка AI, статистика."""
from __future__ import annotations

from datetime import datetime

import pytz
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..database import db
from ..keyboards import back_home, kb_settings
from ..states import SettingsStates

router = Router(name="settings")


@router.callback_query(F.data == "set:city")
async def cb_city(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SettingsStates.set_city)
    if c.message:
        await c.message.edit_text(
            "🏙 <b>Ваш город для погоды</b>\nПришлите название:",
            reply_markup=back_home("cat:settings"),
        )
    await c.answer()


@router.message(SettingsStates.set_city, F.text)
async def h_city(m: Message, state: FSMContext) -> None:
    await state.clear()
    if not m.from_user: return
    city = (m.text or "").strip()[:60]
    await db.set_user_field(m.from_user.id, "city", city)
    await m.answer(f"✅ Ваш город: <b>{city}</b>", reply_markup=kb_settings())


@router.callback_query(F.data == "set:tz")
async def cb_tz(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SettingsStates.set_tz)
    if c.message:
        await c.message.edit_text(
            "🕐 <b>Часовой пояс</b>\nПришлите TZ (например: <code>Europe/Moscow</code>, "
            "<code>Asia/Almaty</code>, <code>UTC</code>):",
            reply_markup=back_home("cat:settings"),
        )
    await c.answer()


@router.message(SettingsStates.set_tz, F.text)
async def h_tz(m: Message, state: FSMContext) -> None:
    await state.clear()
    if not m.from_user: return
    tz = (m.text or "").strip()
    try:
        pytz.timezone(tz)
    except pytz.UnknownTimeZoneError:
        await m.answer("❌ Неизвестный часовой пояс. Список: https://en.wikipedia.org/wiki/List_of_tz_database_time_zones",
                       disable_web_page_preview=True); return
    await db.set_user_field(m.from_user.id, "tz", tz)
    await m.answer(f"✅ Часовой пояс: <b>{tz}</b>", reply_markup=kb_settings())


@router.callback_query(F.data == "set:clearai")
async def cb_clearai(c: CallbackQuery) -> None:
    if c.from_user:
        await db.clear_ai_history(c.from_user.id)
    await c.answer("🧹 История AI очищена", show_alert=True)


@router.callback_query(F.data == "set:stats")
async def cb_stats(c: CallbackQuery) -> None:
    if not c.from_user: return
    u = await db.get_user(c.from_user.id)
    if not u:
        await c.answer("Профиль не найден", show_alert=True); return
    total_users = await db.count_users()
    created = datetime.fromtimestamp(u["created_at"]).strftime("%d.%m.%Y")
    text = (
        f"📊 <b>Ваша статистика</b>\n\n"
        f"👤 Имя: <b>{u['full_name']}</b>\n"
        f"🆔 ID: <code>{u['user_id']}</code>\n"
        f"🏙 Город: <b>{u['city'] or '—'}</b>\n"
        f"🕐 TZ: <b>{u['tz'] or '—'}</b>\n"
        f"📅 В боте с: <b>{created}</b>\n"
        f"⚡ Действий: <b>{u['actions_cnt']}</b>\n\n"
        f"👥 Всего пользователей: <b>{total_users}</b>"
    )
    if c.message:
        await c.message.edit_text(text, reply_markup=kb_settings())
    await c.answer()
