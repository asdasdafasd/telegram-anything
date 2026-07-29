"""Соц: GitHub, Steam (базово), мой Telegram ID, инфо о чате, аватар, генератор ников/bio."""
from __future__ import annotations

import io
import random

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from ..keyboards import back_home, kb_social
from ..services import apis
from ..states import SocialStates

router = Router(name="social")


# ================= GITHUB =================
@router.callback_query(F.data == "s:github")
async def cb_github(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SocialStates.github_user)
    if c.message:
        await c.message.edit_text(
            "🐙 <b>GitHub</b>\nПришлите username:",
            reply_markup=back_home("cat:social"),
        )
    await c.answer()


@router.message(SocialStates.github_user, F.text)
async def h_github(m: Message, state: FSMContext) -> None:
    await state.clear()
    u = (m.text or "").strip().lstrip("@")
    try:
        d = await apis.github_user(u)
    except Exception as e:
        await m.answer(f"❌ {e}"); return
    avatar = d.get("avatar_url")
    caption = (
        f"🐙 <b>{d.get('name') or d.get('login')}</b> (@{d['login']})\n"
        f"{d.get('bio') or ''}\n\n"
        f"👥 Followers: <b>{d.get('followers',0)}</b> • "
        f"Following: <b>{d.get('following',0)}</b>\n"
        f"📦 Repos: <b>{d.get('public_repos',0)}</b>\n"
        f"🏢 Компания: {d.get('company') or '—'}\n"
        f"📍 Локация: {d.get('location') or '—'}\n"
        f"🔗 {d.get('html_url')}"
    )
    if avatar:
        await m.answer_photo(avatar, caption=caption, reply_markup=kb_social())
    else:
        await m.answer(caption, reply_markup=kb_social())


# ================= Steam (публично, без ключа - vanity resolve неудобен, просто ссылка) =================
@router.callback_query(F.data == "s:steam")
async def cb_steam(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(SocialStates.steam_user)
    if c.message:
        await c.message.edit_text(
            "🎮 <b>Steam</b>\nПришлите SteamID или vanity URL:",
            reply_markup=back_home("cat:social"),
        )
    await c.answer()


@router.message(SocialStates.steam_user, F.text)
async def h_steam(m: Message, state: FSMContext) -> None:
    await state.clear()
    u = (m.text or "").strip()
    # без API-ключа отдадим просто ссылки на публичный профиль
    url_vanity = f"https://steamcommunity.com/id/{u}"
    url_id = f"https://steamcommunity.com/profiles/{u}"
    await m.answer(
        f"🎮 <b>Steam</b>\n\n"
        f"🔗 Vanity: <a href=\"{url_vanity}\">{url_vanity}</a>\n"
        f"🔗 By ID: <a href=\"{url_id}\">{url_id}</a>\n\n"
        f"<i>Подробное API требует Steam Web API Key (steamcommunity.com/dev/apikey), "
        f"мы не активируем его по умолчанию.</i>",
        reply_markup=kb_social(),
        disable_web_page_preview=True,
    )


# ================= МОЙ ID =================
@router.callback_query(F.data == "s:myid")
async def cb_myid(c: CallbackQuery) -> None:
    u = c.from_user
    if not u:
        return
    text = (
        f"💬 <b>Ваш профиль в Telegram</b>\n\n"
        f"🆔 ID: <code>{u.id}</code>\n"
        f"👤 Имя: <b>{u.full_name}</b>\n"
        f"🔗 Username: @{u.username or '—'}\n"
        f"🌐 Язык: <code>{u.language_code or '—'}</code>\n"
        f"🤖 Бот: {'да' if u.is_bot else 'нет'}\n"
        f"⭐ Premium: {'да' if u.is_premium else 'нет'}"
    )
    if c.message:
        await c.message.edit_text(text, reply_markup=kb_social())
    await c.answer()


# ================= ИНФО О ЧАТЕ =================
@router.callback_query(F.data == "s:chatinfo")
async def cb_chat(c: CallbackQuery) -> None:
    if not c.message: return
    ch = c.message.chat
    text = (
        f"👤 <b>Инфо о чате</b>\n\n"
        f"🆔 ID: <code>{ch.id}</code>\n"
        f"📛 Тип: <b>{ch.type}</b>\n"
        f"📝 Название: <b>{ch.title or ch.full_name or '—'}</b>\n"
        f"🔗 Username: @{ch.username or '—'}"
    )
    await c.message.edit_text(text, reply_markup=kb_social())
    await c.answer()


# ================= АВАТАР TG =================
@router.callback_query(F.data == "s:avatar")
async def cb_avatar(c: CallbackQuery) -> None:
    if not c.from_user or not c.message: return
    try:
        photos = await c.message.bot.get_user_profile_photos(c.from_user.id, limit=1)  # type: ignore[union-attr]
    except Exception as e:
        await c.answer(f"❌ {e}", show_alert=True); return
    if not photos.total_count:
        await c.answer("У вас нет аватара 🙁", show_alert=True); return
    file_id = photos.photos[0][-1].file_id
    await c.message.answer_photo(file_id, caption="🖼 Ваш текущий аватар", reply_markup=kb_social())
    await c.answer()


# ================= АВАТАР-ГЕНЕРАТОР (по инициалам) =================
@router.callback_query(F.data == "s:avagen")
async def cb_avagen(c: CallbackQuery) -> None:
    from PIL import Image, ImageDraw, ImageFont
    if not c.from_user: return
    name = c.from_user.full_name or "?"
    initials = "".join([p[0].upper() for p in name.split()[:2]]) or "?"
    colors = [(231,76,60),(52,152,219),(46,204,113),(155,89,182),(241,196,15),
              (26,188,156),(230,126,34),(52,73,94)]
    bg = random.choice(colors)
    img = Image.new("RGB", (512, 512), bg)
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 220)
    except OSError:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0,0), initials, font=font)
    w, h = bbox[2]-bbox[0], bbox[3]-bbox[1]
    draw.text(((512-w)/2 - bbox[0], (512-h)/2 - bbox[1]), initials, fill="white", font=font)
    buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
    if c.message:
        await c.message.answer_photo(
            BufferedInputFile(buf.getvalue(), "avatar.png"),
            caption=f"🎨 Ваш аватар с инициалами «{initials}»",
            reply_markup=kb_social(),
        )
    await c.answer()


# ================= НИК =================
NICK_ADJ = ["Neon","Silent","Crazy","Epic","Mystic","Dark","Golden","Frozen","Cyber","Wild","Cosmic","Turbo"]
NICK_NOUN = ["Wolf","Dragon","Phoenix","Panther","Ninja","Samurai","Ghost","Storm","Falcon","Viper","Titan","Hunter"]


@router.callback_query(F.data == "s:nick")
async def cb_nick(c: CallbackQuery) -> None:
    picks = []
    for _ in range(8):
        picks.append(f"• <code>{random.choice(NICK_ADJ)}{random.choice(NICK_NOUN)}{random.randint(1,99)}</code>")
    if c.message:
        await c.message.edit_text("🏷 <b>Идеи ников:</b>\n\n" + "\n".join(picks),
                                  reply_markup=kb_social())
    await c.answer()


# ================= BIO =================
BIOS = [
    "✨ Создаю магию каждый день.",
    "🚀 Мечтаю. Делаю. Побеждаю.",
    "☕ Кофе + код = счастье.",
    "🌍 Путешествую по жизни налегке.",
    "🎯 Цель без плана — просто желание.",
    "📚 Всегда учусь чему-то новому.",
    "🎨 Художник в мире цифр.",
    "🔥 Живу здесь и сейчас.",
    "💡 Идеи — моё топливо.",
    "🌌 Между звёзд и строк кода.",
]


@router.callback_query(F.data == "s:bio")
async def cb_bio(c: CallbackQuery) -> None:
    picks = random.sample(BIOS, k=5)
    text = "📛 <b>Идеи для bio:</b>\n\n" + "\n".join(f"• {b}" for b in picks)
    if c.message:
        await c.message.edit_text(text, reply_markup=kb_social())
    await c.answer()
