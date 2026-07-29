"""Развлечения: анекдоты, факты, цитаты, животные, мемы, гороскоп, магический шар, кубик, монета, викторина."""
from __future__ import annotations

import random

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder

from ..database import db
from ..keyboards import back_home, kb_ent, kb_horoscope
from ..services import apis
from ..states import EntStates

router = Router(name="entertainment")


EIGHT_BALL = [
    "🎱 Определённо да.", "🎱 Бесспорно.", "🎱 Можешь на это рассчитывать.",
    "🎱 Скорее всего.", "🎱 Знаки говорят да.", "🎱 Пока не ясно, попробуй снова.",
    "🎱 Спроси позже.", "🎱 Лучше не рассказывать.", "🎱 Не рассчитывай на это.",
    "🎱 Ответ — нет.", "🎱 Мои источники говорят «нет».", "🎱 Очень сомнительно.",
]

SIGNS = {
    "aries": "♈ Овен", "taurus": "♉ Телец", "gemini": "♊ Близнецы",
    "cancer": "♋ Рак", "leo": "♌ Лев", "virgo": "♍ Дева",
    "libra": "♎ Весы", "scorpio": "♏ Скорпион", "sagittarius": "♐ Стрелец",
    "capricorn": "♑ Козерог", "aquarius": "♒ Водолей", "pisces": "♓ Рыбы",
}


@router.callback_query(F.data == "e:joke")
async def cb_joke(c: CallbackQuery) -> None:
    try:
        text = await apis.joke_ru()
    except Exception:
        text = await apis.joke_en()
    kb = InlineKeyboardBuilder()
    kb.button(text="😂 Ещё", callback_data="e:joke")
    kb.button(text="⭐ В избранное", callback_data=f"fav_add:joke:{text[:60]}")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    kb.adjust(2, 1)
    if c.message:
        await c.message.edit_text(f"😂 {text}", reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data == "e:fact")
async def cb_fact(c: CallbackQuery) -> None:
    try:
        f_en = await apis.useless_fact()
        c_fact = await apis.cat_fact()
        text = f"🧠 <b>Факт:</b>\n{f_en}\n\n🐱 <b>О котах:</b>\n{c_fact}"
    except Exception as e:
        text = f"❌ {e}"
    kb = InlineKeyboardBuilder()
    kb.button(text="🔄 Ещё", callback_data="e:fact")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(text, reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data == "e:quote")
async def cb_quote(c: CallbackQuery) -> None:
    try:
        q, author = await apis.quote_random()
        text = f"💬 <i>«{q}»</i>\n\n— <b>{author}</b>"
    except Exception as e:
        text = f"❌ {e}"
    kb = InlineKeyboardBuilder()
    kb.button(text="🔄 Ещё", callback_data="e:quote")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(text, reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data == "e:cat")
async def cb_cat(c: CallbackQuery) -> None:
    try:
        url = await apis.random_cat_image()
    except Exception as e:
        await c.answer(f"❌ {e}", show_alert=True); return
    kb = InlineKeyboardBuilder()
    kb.button(text="🐱 Ещё котика", callback_data="e:cat")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.answer_photo(url, caption="🐱", reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data == "e:dog")
async def cb_dog(c: CallbackQuery) -> None:
    try:
        url = await apis.random_dog_image()
    except Exception as e:
        await c.answer(f"❌ {e}", show_alert=True); return
    kb = InlineKeyboardBuilder()
    kb.button(text="🐶 Ещё пёсика", callback_data="e:dog")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.answer_photo(url, caption="🐶", reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data == "e:fox")
async def cb_fox(c: CallbackQuery) -> None:
    try:
        url = await apis.random_fox_image()
    except Exception as e:
        await c.answer(f"❌ {e}", show_alert=True); return
    kb = InlineKeyboardBuilder()
    kb.button(text="🦊 Ещё", callback_data="e:fox")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.answer_photo(url, caption="🦊", reply_markup=kb.as_markup())
    await c.answer()


@router.callback_query(F.data == "e:meme")
async def cb_meme(c: CallbackQuery) -> None:
    try:
        d = await apis.random_meme()
    except Exception as e:
        await c.answer(f"❌ {e}", show_alert=True); return
    kb = InlineKeyboardBuilder()
    kb.button(text="🖼 Ещё мем", callback_data="e:meme")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.answer_photo(
            d["url"],
            caption=f"🖼 <b>{d['title']}</b>\n<i>r/{d['src']}</i>",
            reply_markup=kb.as_markup(),
        )
    await c.answer()


# ================= ГОРОСКОП =================
@router.callback_query(F.data == "e:horoscope")
async def cb_hor(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text("🔮 <b>Гороскоп</b>\nВыберите знак:", reply_markup=kb_horoscope())
    await c.answer()


@router.callback_query(F.data.startswith("h:"))
async def cb_hor_sign(c: CallbackQuery) -> None:
    sign = (c.data or "").split(":")[1]
    try:
        text = await apis.horoscope(sign)
    except Exception as e:
        await c.answer(f"❌ {e}", show_alert=True); return
    # переведём на русский через deep_translator
    try:
        import asyncio
        from deep_translator import GoogleTranslator
        loop = asyncio.get_running_loop()
        ru = await loop.run_in_executor(None,
            lambda: GoogleTranslator(source="en", target="ru").translate(text))
    except Exception:
        ru = text
    kb = InlineKeyboardBuilder()
    kb.button(text="◀️ Знаки", callback_data="e:horoscope")
    kb.button(text="🏠 Меню", callback_data="home")
    if c.message:
        await c.message.edit_text(
            f"{SIGNS.get(sign, sign)} — сегодня\n\n{ru}",
            reply_markup=kb.as_markup(),
        )
    await c.answer()


# ================= МАГИЧЕСКИЙ ШАР =================
@router.callback_query(F.data == "e:8ball")
async def cb_8ball(c: CallbackQuery) -> None:
    ans = random.choice(EIGHT_BALL)
    kb = InlineKeyboardBuilder()
    kb.button(text="🎱 Спросить ещё", callback_data="e:8ball")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(ans, reply_markup=kb.as_markup())
    await c.answer()


# ================= КУБИК =================
@router.callback_query(F.data == "e:dice")
async def cb_dice(c: CallbackQuery) -> None:
    vals = {6: random.randint(1,6), 20: random.randint(1,20), 100: random.randint(1,100)}
    text = ("🎲 <b>Кубики:</b>\n\n"
            f"• d6: <b>{vals[6]}</b>\n• d20: <b>{vals[20]}</b>\n• d100: <b>{vals[100]}</b>")
    kb = InlineKeyboardBuilder()
    kb.button(text="🎲 Ещё раз", callback_data="e:dice")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(text, reply_markup=kb.as_markup())
    await c.answer()


# ================= МОНЕТА =================
@router.callback_query(F.data == "e:coin")
async def cb_coin(c: CallbackQuery) -> None:
    side = random.choice(["🪙 Орёл", "🪙 Решка"])
    kb = InlineKeyboardBuilder()
    kb.button(text="🪙 Ещё раз", callback_data="e:coin")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(f"{side}!", reply_markup=kb.as_markup())
    await c.answer()


# ================= ВЫБОР ИЗ ВАРИАНТОВ =================
@router.callback_query(F.data == "e:choose")
async def cb_choose(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(EntStates.choose_options)
    if c.message:
        await c.message.edit_text(
            "🎯 <b>Выбрать вариант</b>\nПришлите варианты через запятую:\n"
            "<code>кофе, чай, вода</code>",
            reply_markup=back_home("cat:ent"),
        )
    await c.answer()


@router.message(EntStates.choose_options, F.text)
async def h_choose(m: Message, state: FSMContext) -> None:
    await state.clear()
    opts = [x.strip() for x in (m.text or "").split(",") if x.strip()]
    if len(opts) < 2:
        await m.answer("Нужно минимум 2 варианта через запятую."); return
    pick = random.choice(opts)
    await m.answer(f"🎯 Мой выбор: <b>{pick}</b>", reply_markup=kb_ent())


# ================= ЧИСЛОВОЙ ФАКТ =================
@router.callback_query(F.data == "e:numfact")
async def cb_numfact(c: CallbackQuery) -> None:
    try:
        text = await apis.number_fact(random.randint(1, 500))
    except Exception as e:
        text = f"❌ {e}"
    # Перевод
    try:
        import asyncio
        from deep_translator import GoogleTranslator
        loop = asyncio.get_running_loop()
        ru = await loop.run_in_executor(None,
            lambda: GoogleTranslator(source="en", target="ru").translate(text))
    except Exception:
        ru = text
    kb = InlineKeyboardBuilder()
    kb.button(text="🔢 Ещё", callback_data="e:numfact")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(f"🔢 {ru}", reply_markup=kb.as_markup())
    await c.answer()


# ================= ЧТО ПОСМОТРЕТЬ =================
@router.callback_query(F.data == "e:whatwatch")
async def cb_whatwatch(c: CallbackQuery) -> None:
    picks = [
        "🎬 <b>Начало</b> (Inception, 2010) — Нолан",
        "🎬 <b>Интерстеллар</b> (2014) — Нолан",
        "🎬 <b>Форрест Гамп</b> (1994)",
        "📺 <b>Во все тяжкие</b> (сериал)",
        "📺 <b>Игра престолов</b>",
        "📺 <b>Тёмный</b> (Dark, 2017)",
        "🎬 <b>Крёстный отец</b> (1972)",
        "🎬 <b>Матрица</b> (1999)",
        "🎬 <b>Побег из Шоушенка</b> (1994)",
        "📺 <b>Мир Дикого запада</b>",
    ]
    kb = InlineKeyboardBuilder()
    kb.button(text="🎬 Ещё", callback_data="e:whatwatch")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(f"🍿 Попробуйте:\n\n{random.choice(picks)}",
                                  reply_markup=kb.as_markup())
    await c.answer()


# ================= ВИКТОРИНА =================
@router.callback_query(F.data == "e:trivia")
async def cb_trivia(c: CallbackQuery, state: FSMContext) -> None:
    try:
        q = await apis.trivia_question()
    except Exception as e:
        await c.answer(f"❌ {e}", show_alert=True); return
    if not q:
        await c.answer("Не смог получить вопрос", show_alert=True); return
    await state.set_state(EntStates.trivia_answer)
    await state.update_data(correct=q["correct"], question=q["question"])
    kb = InlineKeyboardBuilder()
    for i, opt in enumerate(q["options"]):
        kb.button(text=f"{chr(65+i)}. {opt[:60]}", callback_data=f"triv:{i}")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    kb.adjust(1, 1, 1, 1, 1)
    # Сохраним варианты для проверки
    await state.update_data(options=q["options"])
    if c.message:
        await c.message.edit_text(
            f"🧩 <b>Викторина</b> [{q['category']} • {q['difficulty']}]\n\n"
            f"<b>{q['question']}</b>",
            reply_markup=kb.as_markup(),
        )
    await c.answer()


@router.callback_query(EntStates.trivia_answer, F.data.startswith("triv:"))
async def cb_trivia_answer(c: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    idx = int((c.data or "triv:0").split(":")[1])
    opts = data.get("options", [])
    correct = data.get("correct", "")
    picked = opts[idx] if idx < len(opts) else ""
    ok = picked == correct
    await state.clear()
    kb = InlineKeyboardBuilder()
    kb.button(text="🧩 Ещё вопрос", callback_data="e:trivia")
    kb.button(text="◀️ Назад", callback_data="cat:ent")
    if c.message:
        await c.message.edit_text(
            ("✅ <b>Верно!</b>" if ok else "❌ <b>Неверно.</b>") +
            f"\n\nПравильный ответ: <b>{correct}</b>",
            reply_markup=kb.as_markup(),
        )
    await c.answer("👍" if ok else "😔")
