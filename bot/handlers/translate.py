"""Переводы, словарь, TTS, определение языка, разговорник, транслитерация."""
from __future__ import annotations

import asyncio
import io

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from ..keyboards import back_home, kb_translate, kb_translate_lang
from ..states import TranslateStates

router = Router(name="translate")


PHRASES = {
    "🇬🇧 Английский": [
        ("Привет", "Hello"),
        ("Спасибо", "Thank you"),
        ("Извините", "Excuse me / Sorry"),
        ("Сколько стоит?", "How much is it?"),
        ("Где туалет?", "Where is the restroom?"),
        ("Помогите!", "Help!"),
    ],
    "🇩🇪 Немецкий": [
        ("Привет", "Hallo"), ("Спасибо", "Danke"), ("Извините", "Entschuldigung"),
        ("Сколько стоит?", "Was kostet das?"), ("Помогите!", "Hilfe!"),
    ],
    "🇪🇸 Испанский": [
        ("Привет", "Hola"), ("Спасибо", "Gracias"), ("Извините", "Perdón"),
        ("Сколько стоит?", "¿Cuánto cuesta?"), ("Помогите!", "¡Ayuda!"),
    ],
}


@router.callback_query(F.data == "tr:text")
async def cb_translate(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "🌐 <b>Переводчик</b>\nВыберите направление:",
            reply_markup=kb_translate_lang(),
        )
    await c.answer()


@router.callback_query(F.data.startswith("trl:"))
async def cb_trl(c: CallbackQuery, state: FSMContext) -> None:
    _, frm, to = (c.data or "").split(":")
    await state.set_state(TranslateStates.translate_text)
    await state.update_data(frm=frm, to=to)
    if c.message:
        await c.message.edit_text(
            f"🌐 <b>{frm.upper()} → {to.upper()}</b>\nПришлите текст:",
            reply_markup=back_home("tr:text"),
        )
    await c.answer()


@router.message(TranslateStates.translate_text, F.text)
async def h_translate(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    frm, to = data.get("frm", "auto"), data.get("to", "ru")
    await state.clear()
    text = (m.text or "").strip()
    if not text:
        return
    try:
        from deep_translator import GoogleTranslator
        loop = asyncio.get_running_loop()
        result = await loop.run_in_executor(
            None, lambda: GoogleTranslator(source=frm, target=to).translate(text)
        )
    except Exception as e:
        await m.answer(f"❌ Ошибка перевода: {e}"); return
    await m.answer(f"🌐 <b>{frm.upper()} → {to.upper()}</b>\n\n{result}",
                   reply_markup=kb_translate())


# ================= СЛОВАРЬ (EN — dictionaryapi.dev, без ключа) =================
@router.callback_query(F.data == "tr:dict")
async def cb_dict(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(TranslateStates.dictionary_word)
    if c.message:
        await c.message.edit_text(
            "📖 <b>Английский словарь</b>\nПришлите слово (English):",
            reply_markup=back_home("cat:tr"),
        )
    await c.answer()


@router.message(TranslateStates.dictionary_word, F.text)
async def h_dict(m: Message, state: FSMContext) -> None:
    await state.clear()
    word = (m.text or "").strip().lower()
    from ..services.http import get_json
    try:
        data = await get_json(f"https://api.dictionaryapi.dev/api/v2/entries/en/{word}")
    except Exception:
        await m.answer(f"❌ Слово «{word}» не найдено."); return
    if not isinstance(data, list) or not data:
        await m.answer("Не найдено."); return
    entry = data[0]
    lines = [f"📖 <b>{entry.get('word', word)}</b>"]
    if entry.get("phonetic"):
        lines.append(f"[{entry['phonetic']}]")
    for meaning in entry.get("meanings", [])[:4]:
        pos = meaning.get("partOfSpeech", "")
        lines.append(f"\n<b>{pos}</b>:")
        for d in meaning.get("definitions", [])[:2]:
            defn = d.get("definition", "")
            ex = d.get("example", "")
            lines.append(f"• {defn}")
            if ex:
                lines.append(f"  <i>«{ex}»</i>")
    await m.answer("\n".join(lines), reply_markup=kb_translate())


# ================= ОПРЕДЕЛИТЬ ЯЗЫК =================
@router.callback_query(F.data == "tr:detect")
async def cb_detect(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(TranslateStates.detect_lang)
    if c.message:
        await c.message.edit_text("🔎 Пришлите текст — определю язык:",
                                  reply_markup=back_home("cat:tr"))
    await c.answer()


@router.message(TranslateStates.detect_lang, F.text)
async def h_detect(m: Message, state: FSMContext) -> None:
    await state.clear()
    text = (m.text or "").strip()
    try:
        from deep_translator import single_detection
        # используем свободный метод: сначала пробуем определить через translate('auto')
        from deep_translator import GoogleTranslator
        loop = asyncio.get_running_loop()
        # хак: получим source после перевода
        gt = GoogleTranslator(source="auto", target="en")
        _ = await loop.run_in_executor(None, gt.translate, text)
        src = gt.source or "?"
        await m.answer(f"🔎 Похоже, это язык: <b>{src}</b>", reply_markup=kb_translate())
    except Exception as e:
        await m.answer(f"❌ {e}")


# ================= TTS =================
@router.callback_query(F.data == "tr:tts")
async def cb_tts(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(TranslateStates.tts_text)
    if c.message:
        await c.message.edit_text(
            "🔊 <b>Текст → речь</b>\nПришлите текст на русском или английском:",
            reply_markup=back_home("cat:tr"),
        )
    await c.answer()


@router.message(TranslateStates.tts_text, F.text)
async def h_tts(m: Message, state: FSMContext) -> None:
    await state.clear()
    text = (m.text or "").strip()[:500]
    if not text:
        return
    try:
        # gTTS-alternative: Google translate TTS endpoint (unofficial, но публично работает)
        # определим язык — берём короткое эвристич.: кириллица → ru, иначе en
        lang = "ru" if any("а" <= ch.lower() <= "я" for ch in text) else "en"
        from ..services.http import get_bytes
        from urllib.parse import quote
        url = ("https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob"
               f"&q={quote(text)}&tl={lang}")
        mp3 = await get_bytes(url, headers={"User-Agent": "Mozilla/5.0"})
        await m.answer_voice(BufferedInputFile(mp3, "tts.mp3"),
                             caption=f"🔊 {lang.upper()}: <i>{text[:100]}</i>",
                             reply_markup=kb_translate())
    except Exception as e:
        await m.answer(f"❌ Не удалось: {e}")


# ================= STT (голосовое) =================
@router.callback_query(F.data == "tr:stt")
async def cb_stt(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "🎙 <b>Речь → текст</b>\nПришлите голосовое сообщение — расшифрую.",
            reply_markup=back_home("cat:tr"),
        )
    await c.answer()


# ================= РАЗГОВОРНИК =================
@router.callback_query(F.data == "tr:phrases")
async def cb_phrases(c: CallbackQuery) -> None:
    lines = ["💬 <b>Разговорник туриста</b>\n"]
    for lang, items in PHRASES.items():
        lines.append(f"\n<b>{lang}</b>")
        for ru, tr in items:
            lines.append(f"• <i>{ru}</i> → <b>{tr}</b>")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_translate())
    await c.answer()


# ================= ТРАНСЛИТ =================
@router.callback_query(F.data == "tr:translit")
async def cb_translit(c: CallbackQuery, state: FSMContext) -> None:
    from ..states import TextStates
    await state.set_state(TextStates.translit_text)
    if c.message:
        await c.message.edit_text(
            "🅰️ <b>Транслитерация RU ↔ EN</b>\nПришлите текст:",
            reply_markup=back_home("cat:tr"),
        )
    await c.answer()
