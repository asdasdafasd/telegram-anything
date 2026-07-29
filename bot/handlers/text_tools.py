"""Текстовые инструменты: статистика, реверс, регистры, транслит, slug, Zalgo, emoji, lorem, счёт."""
from __future__ import annotations

import random
import re

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..keyboards import back_home, kb_text
from ..states import TextStates

router = Router(name="text_tools")


# ================= Транслитерация =================
TRANSLIT_RU_EN = {
    'а':'a','б':'b','в':'v','г':'g','д':'d','е':'e','ё':'yo','ж':'zh','з':'z',
    'и':'i','й':'y','к':'k','л':'l','м':'m','н':'n','о':'o','п':'p','р':'r',
    'с':'s','т':'t','у':'u','ф':'f','х':'kh','ц':'ts','ч':'ch','ш':'sh',
    'щ':'shch','ъ':'','ы':'y','ь':'','э':'e','ю':'yu','я':'ya',
}
TRANSLIT_EN_RU = {
    'shch':'щ','yo':'ё','zh':'ж','kh':'х','ts':'ц','ch':'ч','sh':'ш','yu':'ю','ya':'я',
    'a':'а','b':'б','v':'в','g':'г','d':'д','e':'е','z':'з','i':'и','y':'й',
    'k':'к','l':'л','m':'м','n':'н','o':'о','p':'п','r':'р','s':'с','t':'т',
    'u':'у','f':'ф',
}


def translit(text: str) -> str:
    """RU→EN если преобладает кириллица, иначе EN→RU."""
    cyr = sum(1 for c in text if 'а' <= c.lower() <= 'я')
    if cyr > len(text) / 3:
        out = []
        for ch in text:
            lower = ch.lower()
            if lower in TRANSLIT_RU_EN:
                r = TRANSLIT_RU_EN[lower]
                out.append(r.upper() if ch.isupper() else r)
            else:
                out.append(ch)
        return "".join(out)
    # EN → RU (жадный по длинным ключам)
    text_l = text.lower()
    out = []; i = 0
    while i < len(text_l):
        for k in ("shch","yo","zh","kh","ts","ch","sh","yu","ya"):
            if text_l[i:i+len(k)] == k:
                out.append(TRANSLIT_EN_RU[k]); i += len(k); break
        else:
            out.append(TRANSLIT_EN_RU.get(text_l[i], text[i]))
            i += 1
    return "".join(out)


PROMPTS = {
    "t:stats":    ("📊 <b>Статистика</b>\nПришлите текст:", TextStates.stats_text),
    "t:reverse":  ("🔄 <b>Перевернуть</b>\nПришлите текст:", TextStates.reverse_text),
    "t:upper":    ("🅰️ <b>ВЕРХНИЙ РЕГИСТР</b>\nПришлите текст:", TextStates.case_text),
    "t:lower":    ("🅰️ <b>нижний регистр</b>\nПришлите текст:", TextStates.case_text),
    "t:title":    ("🅰️ <b>Каждое Слово</b>\nПришлите текст:", TextStates.case_text),
    "t:sentence": ("🅰️ <b>Как в предложении</b>\nПришлите текст:", TextStates.case_text),
    "t:translit": ("🔡 <b>Транслит</b>\nПришлите текст:", TextStates.translit_text),
    "t:slug":     ("🔗 <b>Slug (URL-safe)</b>\nПришлите текст:", TextStates.slug_text),
    "t:zalgo":    ("👽 <b>Zalgo</b>\nПришлите текст:", TextStates.zalgo_text),
    "t:emoji":    ("😀 <b>Emoji-конвертер</b>\nПришлите текст (:smile: → 😊):", TextStates.emoji_text),
    "t:lorem":    ("📝 <b>Lorem ipsum</b>\nСколько абзацев (1-10)?", TextStates.lorem_count),
    "t:count":    ("🔢 <b>Счёт слов/символов</b>\nПришлите текст:", TextStates.stats_text),
}


@router.callback_query(F.data.in_(list(PROMPTS.keys())))
async def cb_prompt(c: CallbackQuery, state: FSMContext) -> None:
    key = c.data or ""
    title, st = PROMPTS[key]
    await state.set_state(st)
    await state.update_data(op=key)
    if c.message:
        await c.message.edit_text(title, reply_markup=back_home("cat:text"))
    await c.answer()


@router.message(TextStates.stats_text, F.text)
async def h_stats(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    op = data.get("op", "t:stats")
    await state.clear()
    t = m.text or ""
    words = len(t.split())
    chars = len(t); chars_ns = len(re.sub(r"\s", "", t))
    lines = t.count("\n") + 1
    read = max(1, words // 200)
    if op == "t:count":
        await m.answer(
            f"🔢 Символов: <b>{chars}</b>\n"
            f"🔢 Символов (без пробелов): <b>{chars_ns}</b>\n"
            f"🔢 Слов: <b>{words}</b>",
            reply_markup=kb_text(),
        )
    else:
        await m.answer(
            f"📊 <b>Статистика:</b>\n\n"
            f"• Символов: <b>{chars}</b> (без пробелов: {chars_ns})\n"
            f"• Слов: <b>{words}</b>\n"
            f"• Строк: <b>{lines}</b>\n"
            f"• Время чтения: ~<b>{read}</b> мин",
            reply_markup=kb_text(),
        )


@router.message(TextStates.reverse_text, F.text)
async def h_reverse(m: Message, state: FSMContext) -> None:
    await state.clear()
    await m.answer(f"🔄 {(m.text or '')[::-1]}", reply_markup=kb_text())


@router.message(TextStates.case_text, F.text)
async def h_case(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    op = data.get("op", "t:upper")
    t = m.text or ""
    if   op == "t:upper":    r = t.upper()
    elif op == "t:lower":    r = t.lower()
    elif op == "t:title":    r = t.title()
    elif op == "t:sentence":
        r = ". ".join(s.strip().capitalize() for s in re.split(r"\.\s*", t) if s.strip())
    else:                    r = t
    await m.answer(r, reply_markup=kb_text())


@router.message(TextStates.translit_text, F.text)
async def h_translit(m: Message, state: FSMContext) -> None:
    await state.clear()
    await m.answer(f"🔡 <code>{translit(m.text or '')}</code>", reply_markup=kb_text())


@router.message(TextStates.slug_text, F.text)
async def h_slug(m: Message, state: FSMContext) -> None:
    await state.clear()
    try:
        from slugify import slugify
        s = slugify(m.text or "", lowercase=True)
    except Exception:
        s = re.sub(r"[^\w]+", "-", (m.text or "").lower()).strip("-")
    await m.answer(f"🔗 <code>{s}</code>", reply_markup=kb_text())


@router.message(TextStates.zalgo_text, F.text)
async def h_zalgo(m: Message, state: FSMContext) -> None:
    await state.clear()
    zalgo_up = ["\u030d","\u030e","\u0304","\u0305","\u033f","\u0311","\u0306","\u0310","\u0352","\u0357","\u0351"]
    zalgo_dn = ["\u0316","\u0317","\u0318","\u0319","\u031c","\u031d","\u031e","\u031f","\u0320","\u0324","\u0325"]
    zalgo_md = ["\u0334","\u0335","\u0336","\u0337","\u0338"]
    out = []
    for ch in (m.text or ""):
        out.append(ch)
        for _ in range(random.randint(1,3)):
            out.append(random.choice(zalgo_up + zalgo_dn + zalgo_md))
    await m.answer("👽 " + "".join(out), reply_markup=kb_text())


@router.message(TextStates.emoji_text, F.text)
async def h_emoji(m: Message, state: FSMContext) -> None:
    await state.clear()
    # мини-словарь популярных
    mp = {
        ":smile:":"😊", ":laugh:":"😂", ":love:":"❤️", ":fire:":"🔥",
        ":ok:":"👌", ":thumb:":"👍", ":cry:":"😢", ":cool:":"😎",
        ":sun:":"☀️", ":rain:":"🌧", ":cat:":"🐱", ":dog:":"🐶",
        ":party:":"🎉", ":100:":"💯", ":check:":"✅", ":x:":"❌",
        ":star:":"⭐", ":rocket:":"🚀", ":pizza:":"🍕", ":coffee:":"☕",
    }
    t = m.text or ""
    for k, v in mp.items():
        t = t.replace(k, v)
    await m.answer(t, reply_markup=kb_text())


@router.message(TextStates.lorem_count, F.text)
async def h_lorem(m: Message, state: FSMContext) -> None:
    await state.clear()
    try:
        n = max(1, min(10, int((m.text or "1").strip())))
    except ValueError:
        n = 1
    para = ("Lorem ipsum dolor sit amet, consectetur adipiscing elit. "
            "Sed do eiusmod tempor incididunt ut labore et dolore magna aliqua. "
            "Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris nisi ut "
            "aliquip ex ea commodo consequat. Duis aute irure dolor in reprehenderit in "
            "voluptate velit esse cillum dolore eu fugiat nulla pariatur.")
    await m.answer("\n\n".join([para] * n)[:3900], reply_markup=kb_text())
