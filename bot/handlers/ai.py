"""AI: чат с историей, специализированные функции, генерация картинок, STT."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from ..database import db
from ..keyboards import kb_ai, main_menu, back_home
from ..services.ai import AIError, chat_completion, generate_image, one_shot, transcribe_audio
from ..states import AIStates

router = Router(name="ai")


# ---------- ВСПОМОГАТЕЛЬНЫЕ ----------
SPECIALIZED = {
    "ai:write": (
        "✍️ <b>Написать текст</b>\nОпишите, что нужно написать (пост, статья, поздравление…):",
        "Ты — талантливый копирайтер. Пиши грамотно, живо, по существу.",
        "Копирайтер",
    ),
    "ai:ideas": (
        "🌟 <b>Идеи / брейншторм</b>\nНа какую тему нужны идеи?",
        "Ты — креативный генератор идей. Выдавай 7 неочевидных, но применимых идей с кратким пояснением каждой.",
        "Брейншторм",
    ),
    "ai:summarize": (
        "📚 <b>Пересказ / TL;DR</b>\nПришлите текст, который нужно кратко пересказать:",
        "Кратко перескажи присланный текст в 3-7 пунктах. Сохрани смысл, убери воду.",
        "TL;DR",
    ),
    "ai:grammar": (
        "🔤 <b>Исправить грамматику</b>\nПришлите текст для проверки:",
        "Исправь грамматику, пунктуацию и стилистику. Верни только исправленный текст, "
        "затем краткое пояснение основных правок.",
        "Корректор",
    ),
    "ai:code": (
        "💻 <b>Помощь с кодом</b>\nОпишите задачу или пришлите код с вопросом:",
        "Ты — опытный senior разработчик. Давай качественные, идиоматичные решения "
        "с краткими пояснениями. Код оформляй в markdown-блоках.",
        "Код",
    ),
    "ai:email": (
        "📧 <b>Написать письмо</b>\nОпишите цель письма и адресата:",
        "Составь письмо в деловом, но живом стиле. Формат: тема, приветствие, тело, подпись.",
        "Email",
    ),
    "ai:eli5": (
        "📊 <b>Объяснить простыми словами</b>\nЧто нужно объяснить?",
        "Объясни концепцию так, как объяснил бы 10-летнему. Используй аналогии и примеры.",
        "ELI5",
    ),
    "ai:roleplay": (
        "🎭 <b>Ролевой диалог</b>\nОпишите роль (например: «ты — Шерлок Холмс»):",
        "Играй заданную роль последовательно, отвечай в характере персонажа.",
        "Ролевая",
    ),
}


async def _safe_send(msg: Message, text: str) -> None:
    """Разбить длинный ответ на куски ≤4000 симв."""
    CHUNK = 3800
    if len(text) <= CHUNK:
        await msg.answer(text)
        return
    for i in range(0, len(text), CHUNK):
        await msg.answer(text[i : i + CHUNK])


# ---------- ЧАТ ----------
@router.callback_query(F.data == "ai:chat")
async def cb_chat(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AIStates.chatting)
    await state.update_data(system="Ты — дружелюбный, эрудированный ассистент. Отвечай на русском.", mode="chat")
    if c.message:
        await c.message.edit_text(
            "💬 <b>Чат с AI</b>\n\n"
            "Задавайте вопросы обычными сообщениями. Я помню контекст диалога.\n"
            "Команды: /cancel — выйти, кнопка «🧹 Очистить историю» — сбросить контекст.",
            reply_markup=back_home("cat:ai"),
        )
    await c.answer()


@router.callback_query(F.data == "ai:clear")
async def cb_clear(c: CallbackQuery) -> None:
    if c.from_user:
        await db.clear_ai_history(c.from_user.id)
    await c.answer("🧹 История AI очищена", show_alert=True)


# ---------- СПЕЦИАЛИЗИРОВАННЫЕ ----------
@router.callback_query(F.data.in_(list(SPECIALIZED.keys())))
async def cb_specialized(c: CallbackQuery, state: FSMContext) -> None:
    intro, system, mode = SPECIALIZED[c.data]  # type: ignore[index]
    await state.set_state(AIStates.chatting)
    await state.update_data(system=system, mode=mode)
    if c.message:
        await c.message.edit_text(intro, reply_markup=back_home("cat:ai"))
    await c.answer()


# ---------- ГЕНЕРАЦИЯ КАРТИНКИ ----------
@router.callback_query(F.data == "ai:image")
async def cb_image(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AIStates.image_prompt)
    if c.message:
        await c.message.edit_text(
            "🖼 <b>Генерация картинки</b>\n\n"
            "Пришлите описание на английском (лучшее качество) или русском.\n"
            "Пример: <i>a cyberpunk cat wearing sunglasses, neon lights, ultra detailed</i>",
            reply_markup=back_home("cat:ai"),
        )
    await c.answer()


@router.message(AIStates.image_prompt, F.text)
async def img_prompt(m: Message, state: FSMContext) -> None:
    prompt = (m.text or "").strip()
    if not prompt:
        return
    thinking = await m.answer("🎨 Генерирую… это может занять 10-30 секунд.")
    try:
        data = await generate_image(prompt)
        await thinking.delete()
        await m.answer_photo(
            BufferedInputFile(data, filename="ai.png"),
            caption=f"🖼 <i>{prompt[:200]}</i>",
            reply_markup=kb_ai(),
        )
    except AIError as e:
        await thinking.edit_text(f"❌ {e}")
    except Exception as e:
        await thinking.edit_text(f"❌ Ошибка: {e}")
    await state.clear()


# ---------- STT ----------
@router.callback_query(F.data.in_({"ai:stt"}))
async def cb_stt(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "🎤 <b>Распознавание речи</b>\n\n"
            "Пришлите голосовое сообщение или аудиофайл — я расшифрую в текст.",
            reply_markup=back_home("cat:ai"),
        )
    await c.answer()


@router.message(F.voice | F.audio)
async def on_voice(m: Message, state: FSMContext) -> None:
    # Реагируем на голос ТОЛЬКО если пользователь не в FSM или в состоянии STT
    cur = await state.get_state()
    if cur is not None and not cur.endswith("chatting"):
        return
    thinking = await m.answer("🎙 Расшифровываю…")
    try:
        file = m.voice or m.audio
        assert file is not None
        buf = await m.bot.download(file.file_id)  # type: ignore[union-attr]
        assert buf is not None
        text = await transcribe_audio(buf.read(), filename="v.ogg")
        await thinking.edit_text(f"📝 <b>Расшифровка:</b>\n\n{text or '(пусто)'}")
    except AIError as e:
        await thinking.edit_text(f"❌ {e}")
    except Exception as e:
        await thinking.edit_text(f"❌ Ошибка: {e}")


# ---------- ТЕКСТОВЫЙ ЧАТ (ловим сообщение в состоянии chatting) ----------
@router.message(AIStates.chatting, F.text)
async def ai_message(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    system = data.get("system", "Ты — дружелюбный ассистент.")
    mode = data.get("mode", "chat")
    user_id = m.from_user.id if m.from_user else 0
    user_text = m.text or ""

    thinking = await m.answer("💭 Думаю…")
    try:
        if mode == "chat":
            history = await db.get_ai_history(user_id, limit=10)
            history.append({"role": "user", "content": user_text})
            answer = await chat_completion(history, system=system)
            await db.add_ai_msg(user_id, "user", user_text)
            await db.add_ai_msg(user_id, "assistant", answer)
        else:
            answer = await one_shot(user_text, system=system)
        await thinking.delete()
        await _safe_send(m, answer)
    except AIError as e:
        await thinking.edit_text(f"❌ {e}")
    except Exception as e:
        await thinking.edit_text(f"❌ Ошибка: {e}")
