"""Продуктивность: заметки, задачи, напоминания, Pomodoro, возраст, дни до, калории, чаевые."""
from __future__ import annotations

import asyncio
import re
import time
from datetime import datetime, timedelta

import pytz
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from ..database import db
from ..keyboards import (back_home, kb_notes_menu, kb_pomodoro, kb_prod,
                         kb_rem_menu, kb_tasks_menu)
from ..states import ProdStates

router = Router(name="productivity")


# ================= ЗАМЕТКИ =================
@router.callback_query(F.data == "p:notes")
async def cb_notes(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text("📝 <b>Заметки</b>", reply_markup=kb_notes_menu())
    await c.answer()


@router.callback_query(F.data == "note:new")
async def cb_note_new(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProdStates.note_body)
    if c.message:
        await c.message.edit_text(
            "📝 <b>Новая заметка</b>\nПришлите текст заметки. Первая строка = заголовок.",
            reply_markup=back_home("p:notes"),
        )
    await c.answer()


async def _save_note(m: Message) -> None:
    if not m.from_user:
        return
    text = m.text or ""
    lines = text.strip().split("\n", 1)
    title = lines[0][:80]
    body = lines[1] if len(lines) > 1 else lines[0]
    nid = await db.add_note(m.from_user.id, title, body)
    await m.answer(f"✅ Заметка #{nid} «{title}» сохранена.", reply_markup=kb_notes_menu())


@router.callback_query(F.data == "note:list")
async def cb_note_list(c: CallbackQuery) -> None:
    if not c.from_user: return
    notes = await db.list_notes(c.from_user.id, limit=20)
    if not notes:
        if c.message:
            await c.message.edit_text("📭 Заметок пока нет.", reply_markup=kb_notes_menu())
        await c.answer(); return
    kb = InlineKeyboardBuilder()
    for n in notes:
        title = (n["title"] or n["body"][:30]).replace("\n", " ")
        kb.button(text=f"📄 {title[:40]}", callback_data=f"note:v:{n['id']}")
    kb.button(text="◀️ Назад", callback_data="p:notes")
    kb.adjust(1)
    if c.message:
        await c.message.edit_text(f"📝 <b>Ваши заметки:</b> ({len(notes)})",
                                  reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data.startswith("note:v:"))
async def cb_note_view(c: CallbackQuery) -> None:
    if not c.from_user: return
    nid = int((c.data or "note:v:0").split(":")[2])
    note = await db.get_note(c.from_user.id, nid)
    if not note:
        await c.answer("Не найдено", show_alert=True); return
    kb = InlineKeyboardBuilder()
    kb.button(text="🗑 Удалить", callback_data=f"note:d:{nid}")
    kb.button(text="◀️ К списку", callback_data="note:list")
    kb.adjust(2)
    dt = datetime.fromtimestamp(note["created_at"]).strftime("%d.%m.%Y %H:%M")
    if c.message:
        await c.message.edit_text(
            f"📄 <b>{note['title']}</b>\n<i>{dt}</i>\n\n{note['body']}",
            reply_markup=kb.as_markup(),
        )
    await c.answer()


@router.callback_query(F.data.startswith("note:d:"))
async def cb_note_del(c: CallbackQuery) -> None:
    if not c.from_user: return
    nid = int((c.data or "note:d:0").split(":")[2])
    await db.delete_note(c.from_user.id, nid)
    await c.answer("🗑 Удалено", show_alert=True)
    # обновим список
    await cb_note_list(c)


# ================= ЗАДАЧИ =================
@router.callback_query(F.data == "p:tasks")
async def cb_tasks(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text("✅ <b>Задачи</b>", reply_markup=kb_tasks_menu())
    await c.answer()


@router.callback_query(F.data == "task:new")
async def cb_task_new(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProdStates.task_text)
    if c.message:
        await c.message.edit_text(
            "➕ Пришлите текст новой задачи:",
            reply_markup=back_home("p:tasks"),
        )
    await c.answer()


@router.message(ProdStates.task_text, F.text)
async def h_task_new(m: Message, state: FSMContext) -> None:
    await state.clear()
    if not m.from_user: return
    tid = await db.add_task(m.from_user.id, (m.text or "").strip()[:300])
    await m.answer(f"✅ Задача #{tid} добавлена.", reply_markup=kb_tasks_menu())


@router.callback_query(F.data == "task:list")
async def cb_task_list(c: CallbackQuery) -> None:
    if not c.from_user: return
    tasks = await db.list_tasks(c.from_user.id)
    if not tasks:
        if c.message:
            await c.message.edit_text("📭 Задач нет.", reply_markup=kb_tasks_menu())
        await c.answer(); return
    kb = InlineKeyboardBuilder()
    for t in tasks:
        mark = "✅" if t["done"] else "⬜"
        kb.button(text=f"{mark} {t['text'][:40]}", callback_data=f"task:t:{t['id']}")
        kb.button(text="🗑", callback_data=f"task:d:{t['id']}")
    kb.button(text="◀️ Назад", callback_data="p:tasks")
    kb.adjust(2)
    if c.message:
        await c.message.edit_text(
            f"✅ <b>Задачи:</b> ({sum(1 for t in tasks if not t['done'])} осталось)",
            reply_markup=kb.as_markup(),
        )
    await c.answer()


@router.callback_query(F.data.startswith("task:t:"))
async def cb_task_toggle(c: CallbackQuery) -> None:
    if not c.from_user: return
    tid = int((c.data or "task:t:0").split(":")[2])
    await db.toggle_task(c.from_user.id, tid)
    await cb_task_list(c)


@router.callback_query(F.data.startswith("task:d:"))
async def cb_task_del(c: CallbackQuery) -> None:
    if not c.from_user: return
    tid = int((c.data or "task:d:0").split(":")[2])
    await db.delete_task(c.from_user.id, tid)
    await c.answer("🗑 Удалено")
    await cb_task_list(c)


@router.callback_query(F.data == "task:clear")
async def cb_task_clear(c: CallbackQuery) -> None:
    if not c.from_user: return
    n = await db.clear_done_tasks(c.from_user.id)
    await c.answer(f"🧹 Удалено выполненных: {n}", show_alert=True)
    await cb_task_list(c)


# ================= НАПОМИНАНИЯ =================
@router.callback_query(F.data == "p:rem")
async def cb_rem(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "⏰ <b>Напоминания</b>\n\nБот пришлёт сообщение в указанное время.",
            reply_markup=kb_rem_menu(),
        )
    await c.answer()


@router.callback_query(F.data == "rem:new")
async def cb_rem_new(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProdStates.reminder_text)
    if c.message:
        await c.message.edit_text(
            "➕ <b>Новое напоминание</b>\nПришлите текст напоминания:",
            reply_markup=back_home("p:rem"),
        )
    await c.answer()


@router.message(ProdStates.reminder_text, F.text)
async def h_rem_text(m: Message, state: FSMContext) -> None:
    await state.update_data(text=(m.text or "").strip()[:300])
    await state.set_state(ProdStates.reminder_time)
    await m.answer(
        "🕐 Когда напомнить?\n\n"
        "Форматы:\n"
        "• <code>через 10 минут</code>\n"
        "• <code>через 2 часа</code>\n"
        "• <code>завтра 09:00</code>\n"
        "• <code>2024-12-31 23:59</code>\n"
        "• <code>15.03 18:00</code>",
    )


TIME_PATTERNS = [
    (re.compile(r"через\s+(\d+)\s*мин", re.I), lambda m: timedelta(minutes=int(m.group(1)))),
    (re.compile(r"через\s+(\d+)\s*час", re.I), lambda m: timedelta(hours=int(m.group(1)))),
    (re.compile(r"через\s+(\d+)\s*дн",  re.I), lambda m: timedelta(days=int(m.group(1)))),
    (re.compile(r"через\s+(\d+)\s*сек", re.I), lambda m: timedelta(seconds=int(m.group(1)))),
]


def _parse_when(text: str, tz: str) -> datetime | None:
    text = text.strip().lower()
    tzinfo = pytz.timezone(tz)
    now = datetime.now(tzinfo)
    for pat, delta_fn in TIME_PATTERNS:
        m = pat.search(text)
        if m:
            return now + delta_fn(m)
    if text.startswith("завтра"):
        m = re.search(r"(\d{1,2}):(\d{2})", text)
        h, mn = (int(m.group(1)), int(m.group(2))) if m else (9, 0)
        tomorrow = now + timedelta(days=1)
        return tomorrow.replace(hour=h, minute=mn, second=0, microsecond=0)
    for fmt in ("%Y-%m-%d %H:%M", "%d.%m %H:%M", "%d.%m.%Y %H:%M"):
        try:
            dt = datetime.strptime(text, fmt)
            if fmt == "%d.%m %H:%M":
                dt = dt.replace(year=now.year)
            return tzinfo.localize(dt)
        except ValueError:
            continue
    return None


@router.message(ProdStates.reminder_time, F.text)
async def h_rem_time(m: Message, state: FSMContext) -> None:
    if not m.from_user: return
    data = await state.get_data()
    user = await db.get_user(m.from_user.id)
    tz = user["tz"] if user and user["tz"] else "Europe/Moscow"
    when = _parse_when((m.text or ""), tz)
    if not when:
        await m.answer("❌ Не разобрал время. Попробуйте ещё раз."); return
    fire_at = int(when.timestamp())
    if fire_at <= int(time.time()):
        await m.answer("❌ Время уже в прошлом."); return
    text = data.get("text", "напоминание")
    rid = await db.add_reminder(m.from_user.id, text, fire_at)
    await state.clear()
    await m.answer(
        f"⏰ Напомню #{rid}: <b>{when.strftime('%d.%m.%Y %H:%M')}</b> ({tz})\n"
        f"📝 <i>{text}</i>",
        reply_markup=kb_rem_menu(),
    )


@router.callback_query(F.data == "rem:list")
async def cb_rem_list(c: CallbackQuery) -> None:
    if not c.from_user: return
    rems = await db.list_reminders(c.from_user.id)
    if not rems:
        if c.message:
            await c.message.edit_text("📭 Напоминаний нет.", reply_markup=kb_rem_menu())
        await c.answer(); return
    kb = InlineKeyboardBuilder()
    lines = ["⏰ <b>Ваши напоминания:</b>\n"]
    for r in rems[:15]:
        dt = datetime.fromtimestamp(r["fire_at"]).strftime("%d.%m %H:%M")
        lines.append(f"#{r['id']} — {dt}: {r['text'][:50]}")
        kb.button(text=f"🗑 #{r['id']}", callback_data=f"rem:d:{r['id']}")
    kb.button(text="◀️ Назад", callback_data="p:rem")
    kb.adjust(3, 3, 3, 3, 3, 1)
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data.startswith("rem:d:"))
async def cb_rem_del(c: CallbackQuery) -> None:
    if not c.from_user: return
    rid = int((c.data or "rem:d:0").split(":")[2])
    await db.delete_reminder(c.from_user.id, rid)
    await c.answer("🗑 Удалено")
    await cb_rem_list(c)


# ================= POMODORO =================
@router.callback_query(F.data == "p:pomo")
async def cb_pomo(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "🍅 <b>Pomodoro-таймер</b>\nВыберите длительность:",
            reply_markup=kb_pomodoro(),
        )
    await c.answer()


@router.callback_query(F.data.startswith("pomo:"))
async def cb_pomo_start(c: CallbackQuery) -> None:
    if not c.from_user: return
    mins = int((c.data or "pomo:25").split(":")[1])
    fire = int(time.time()) + mins * 60
    text = f"🍅 Таймер {mins} мин" if mins > 15 else f"☕ Перерыв {mins} мин"
    await db.add_reminder(c.from_user.id, text + " — время вышло!", fire)
    await c.answer(f"⏱ Запущено на {mins} мин", show_alert=True)
    if c.message:
        await c.message.edit_text(
            f"⏱ <b>Таймер {mins} мин</b> запущен.\n"
            f"Я напомню в {datetime.fromtimestamp(fire).strftime('%H:%M')}.",
            reply_markup=kb_pomodoro(),
        )


# ================= СЕГОДНЯ =================
@router.callback_query(F.data == "p:today")
async def cb_today(c: CallbackQuery) -> None:
    if not c.from_user: return
    user = await db.get_user(c.from_user.id)
    tz = user["tz"] if user and user["tz"] else "Europe/Moscow"
    now = datetime.now(pytz.timezone(tz))
    tasks = await db.list_tasks(c.from_user.id)
    active = [t for t in tasks if not t["done"]]
    rems = await db.list_reminders(c.from_user.id)
    text = (
        f"📅 <b>Сегодня: {now.strftime('%A, %d %B %Y')}</b>\n"
        f"🕐 Время: <b>{now.strftime('%H:%M')}</b> ({tz})\n\n"
        f"✅ Активных задач: <b>{len(active)}</b>\n"
        f"⏰ Напоминаний: <b>{len(rems)}</b>"
    )
    if c.message:
        await c.message.edit_text(text, reply_markup=kb_prod())
    await c.answer()


# ================= МИРОВОЕ ВРЕМЯ =================
@router.callback_query(F.data == "p:worldtime")
async def cb_wt(c: CallbackQuery) -> None:
    zones = [("Москва","Europe/Moscow"),("Лондон","Europe/London"),
             ("Нью-Йорк","America/New_York"),("Токио","Asia/Tokyo"),
             ("Дубай","Asia/Dubai"),("Сидней","Australia/Sydney")]
    lines = ["🕐 <b>Мировое время:</b>\n"]
    for name, tz in zones:
        now = datetime.now(pytz.timezone(tz))
        lines.append(f"• {name}: <code>{now.strftime('%d.%m %H:%M')}</code>")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_prod())
    await c.answer()


# ================= ВОЗРАСТ =================
@router.callback_query(F.data == "p:age")
async def cb_age(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProdStates.note_body)
    await state.update_data(mode="age")
    if c.message:
        await c.message.edit_text(
            "🎂 <b>Возраст</b>\nПришлите вашу дату рождения:\n<code>ДД.ММ.ГГГГ</code>",
            reply_markup=back_home("cat:prod"),
        )
    await c.answer()


@router.callback_query(F.data == "p:until")
async def cb_until(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProdStates.note_body)
    await state.update_data(mode="until")
    if c.message:
        await c.message.edit_text(
            "📆 <b>Дней до даты</b>\nПришлите дату <code>ДД.ММ.ГГГГ</code>:",
            reply_markup=back_home("cat:prod"),
        )
    await c.answer()


@router.callback_query(F.data == "p:calories")
async def cb_cal(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProdStates.note_body)
    await state.update_data(mode="calories")
    if c.message:
        await c.message.edit_text(
            "🧮 <b>Норма калорий (BMR × 1.4)</b>\n\n"
            "Формат: <code>вес пол рост возраст</code>\n"
            "Пример: <code>75 м 178 30</code>",
            reply_markup=back_home("cat:prod"),
        )
    await c.answer()


@router.callback_query(F.data == "p:split")
async def cb_split(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProdStates.note_body)
    await state.update_data(mode="split")
    if c.message:
        await c.message.edit_text(
            "💰 <b>Раздел счёта</b>\n\n"
            "Формат: <code>сумма чаевые%% человек</code>\n"
            "Пример: <code>3500 10 4</code>",
            reply_markup=back_home("cat:prod"),
        )
    await c.answer()


# Универсальный обработчик расширенных калькуляторов на состоянии note_body с mode
@router.message(ProdStates.note_body, F.text)
async def h_prod_dispatch(m: Message, state: FSMContext) -> None:
    """Диспетчер: сохранение заметки ИЛИ калькуляторы — по mode."""
    data = await state.get_data()
    mode = data.get("mode")
    if not mode:
        await state.clear()
        await _save_note(m)
        return
    await state.clear()
    text = (m.text or "").strip()
    if mode == "age":
        try:
            dt = datetime.strptime(text, "%d.%m.%Y")
        except ValueError:
            await m.answer("Формат: <code>ДД.ММ.ГГГГ</code>"); return
        now = datetime.now()
        years = now.year - dt.year - ((now.month, now.day) < (dt.month, dt.day))
        days = (now - dt).days
        await m.answer(
            f"🎂 Вам <b>{years}</b> лет = <b>{days:,}</b> дней = <b>{days*24:,}</b> часов",
            reply_markup=kb_prod(),
        )
    elif mode == "until":
        try:
            dt = datetime.strptime(text, "%d.%m.%Y")
        except ValueError:
            await m.answer("Формат: <code>ДД.ММ.ГГГГ</code>"); return
        delta = (dt - datetime.now()).days
        if delta < 0:
            await m.answer(f"📆 Дата уже прошла ({abs(delta)} дн. назад).", reply_markup=kb_prod())
        else:
            await m.answer(f"📆 До <b>{text}</b>: <b>{delta}</b> дней.", reply_markup=kb_prod())
    elif mode == "calories":
        parts = text.split()
        if len(parts) != 4:
            await m.answer("Формат: <code>вес пол рост возраст</code>"); return
        try:
            w, sex, h, age = float(parts[0]), parts[1].lower(), float(parts[2]), int(parts[3])
        except ValueError:
            await m.answer("Проверьте числа."); return
        if sex in ("м","m","муж"):
            bmr = 10*w + 6.25*h - 5*age + 5
        else:
            bmr = 10*w + 6.25*h - 5*age - 161
        await m.answer(
            f"🧮 <b>BMR:</b> {bmr:.0f} ккал/сут\n\n"
            f"• Сидячий образ: <b>{bmr*1.2:.0f}</b>\n"
            f"• Лёгкая активность: <b>{bmr*1.375:.0f}</b>\n"
            f"• Средняя: <b>{bmr*1.55:.0f}</b>\n"
            f"• Высокая: <b>{bmr*1.725:.0f}</b>",
            reply_markup=kb_prod(),
        )
    elif mode == "split":
        parts = text.split()
        if len(parts) != 3:
            await m.answer("Формат: <code>сумма чаевые%% человек</code>"); return
        try:
            total, tip, people = float(parts[0]), float(parts[1]), int(parts[2])
        except ValueError:
            await m.answer("Проверьте числа."); return
        with_tip = total * (1 + tip/100)
        per = with_tip / people
        await m.answer(
            f"💰 Сумма: <b>{total:.2f}</b>\n"
            f"💵 С чаевыми ({tip}%): <b>{with_tip:.2f}</b>\n"
            f"👥 На {people} чел.: <b>{per:.2f}</b> каждому",
            reply_markup=kb_prod(),
        )
