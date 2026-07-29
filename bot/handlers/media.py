"""Медиа: загрузка YouTube/TikTok/Instagram/Twitter/VK, поиск, TTS."""
from __future__ import annotations

import asyncio
import re
import uuid
from pathlib import Path

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, FSInputFile, Message

from ..config import config
from ..keyboards import back_home, kb_media
from ..services.ai import AIError, transcribe_audio
from ..services.media import MediaError, check_ffmpeg, cleanup, download, search_youtube
from ..states import MediaStates

router = Router(name="media")

URL_RE = re.compile(r"https?://\S+")


def _prompt(text: str) -> str:
    return f"{text}\n\n💡 Пришлите ссылку. /cancel — отмена."


PROMPTS = {
    "md:yt_video":   ("📹 <b>YouTube → видео</b>",   MediaStates.video_url,     False),
    "md:yt_audio":   ("🎵 <b>YouTube → аудио (mp3)</b>", MediaStates.audio_url, True),
    "md:tiktok":     ("🎶 <b>TikTok без вотермарки</b>", MediaStates.tiktok_url, False),
    "md:instagram":  ("📸 <b>Instagram Reels/Post</b>", MediaStates.instagram_url, False),
    "md:twitter":    ("🐦 <b>Twitter/X видео</b>",   MediaStates.video_url,     False),
    "md:vk":         ("👥 <b>VK видео</b>",         MediaStates.video_url,     False),
    "md:universal":  ("🎬 <b>Универсальный загрузчик</b>\nПоддерживает 1000+ сайтов.",
                      MediaStates.video_url, False),
    "md:extract_audio": ("🎧 <b>Извлечь аудио</b>\nПришлите ссылку на видео — верну mp3.",
                         MediaStates.audio_url, True),
}


@router.callback_query(F.data.in_(list(PROMPTS.keys())))
async def cb_prompt(c: CallbackQuery, state: FSMContext) -> None:
    title, st, audio = PROMPTS[c.data]  # type: ignore[index]
    await state.set_state(st)
    await state.update_data(audio_only=audio)
    if c.message:
        await c.message.edit_text(_prompt(title), reply_markup=back_home("cat:media"))
    await c.answer()


async def _do_download(m: Message, url: str, audio_only: bool) -> None:
    if not URL_RE.search(url):
        await m.answer("❌ Это не похоже на ссылку. Пришлите корректный URL.")
        return
    thinking = await m.answer("⏬ Скачиваю… (может занять до минуты)")
    path: Path | None = None
    try:
        path, info = await download(url, audio_only=audio_only)
        title = (info.get("title") or "media")[:80]
        caption = f"🎬 <b>{title}</b>"
        uploader = info.get("uploader")
        if uploader:
            caption += f"\n👤 {uploader}"
        await thinking.delete()
        if audio_only:
            await m.answer_audio(
                FSInputFile(str(path), filename=f"{title}.mp3"),
                caption=caption, reply_markup=kb_media(),
            )
        else:
            await m.answer_video(
                FSInputFile(str(path)),
                caption=caption, reply_markup=kb_media(),
            )
    except MediaError as e:
        await thinking.edit_text(f"❌ {e}")
    except Exception as e:
        await thinking.edit_text(f"❌ Ошибка загрузки: {str(e)[:300]}")
    finally:
        if path:
            cleanup(path)


@router.message(MediaStates.video_url, F.text)
async def h_video(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    await _do_download(m, (m.text or "").strip(), audio_only=data.get("audio_only", False))


@router.message(MediaStates.audio_url, F.text)
async def h_audio(m: Message, state: FSMContext) -> None:
    await state.clear()
    if not check_ffmpeg():
        await m.answer("⚠️ Для конвертации в mp3 нужен <b>ffmpeg</b> на сервере. "
                       "Скачаю оригинал аудио.")
    await _do_download(m, (m.text or "").strip(), audio_only=True)


@router.message(MediaStates.tiktok_url, F.text)
@router.message(MediaStates.instagram_url, F.text)
async def h_social_media(m: Message, state: FSMContext) -> None:
    await state.clear()
    await _do_download(m, (m.text or "").strip(), audio_only=False)


# ---------- ПОИСК YOUTUBE ----------
@router.callback_query(F.data == "md:yt_search")
async def cb_search(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(MediaStates.youtube_search)
    if c.message:
        await c.message.edit_text(
            "🔍 <b>Поиск YouTube</b>\nВведите запрос:",
            reply_markup=back_home("cat:media"),
        )
    await c.answer()


@router.message(MediaStates.youtube_search, F.text)
async def h_search(m: Message, state: FSMContext) -> None:
    await state.clear()
    query = (m.text or "").strip()
    if not query:
        return
    thinking = await m.answer("🔎 Ищу…")
    try:
        results = await search_youtube(query, n=8)
        if not results:
            await thinking.edit_text("Ничего не найдено.")
            return
        lines = [f"🔍 <b>Результаты по «{query}»:</b>\n"]
        for i, r in enumerate(results, 1):
            dur = r.get("duration")
            dur_s = f" [{int(dur)//60}:{int(dur)%60:02d}]" if dur else ""
            lines.append(f"{i}. <a href=\"{r['url']}\">{r['title'][:80]}</a>{dur_s}")
        await thinking.edit_text("\n".join(lines), disable_web_page_preview=True,
                                 reply_markup=kb_media())
    except Exception as e:
        await thinking.edit_text(f"❌ {str(e)[:200]}")


# ---------- СКРИНШОТ ИЗ ВИДЕО ----------
@router.callback_query(F.data == "md:screenshot")
async def cb_screenshot(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "🖼 <b>Скриншот из видео</b>\n\n"
            "Пришлите короткое видеофайлом (не документом) — верну кадр из середины.",
            reply_markup=back_home("cat:media"),
        )
    await c.answer()


@router.message(F.video)
async def on_video(m: Message) -> None:
    if not check_ffmpeg():
        await m.answer("⚠️ Для этой функции нужен <b>ffmpeg</b> на сервере.")
        return
    assert config
    if not m.video:
        return
    if m.video.file_size and m.video.file_size > 20 * 1024 * 1024:
        await m.answer("⚠️ Видео >20 МБ, пропускаю (лимит бота на скачивание).")
        return
    thinking = await m.answer("📸 Делаю скриншот…")
    src = config.tmp_dir / f"{uuid.uuid4().hex}.mp4"
    dst = config.tmp_dir / f"{uuid.uuid4().hex}.jpg"
    try:
        await m.bot.download(m.video.file_id, destination=src)  # type: ignore[union-attr]
        # середина клипа
        ts = max(1, (m.video.duration or 2) // 2)
        proc = await asyncio.create_subprocess_exec(
            "ffmpeg", "-y", "-ss", str(ts), "-i", str(src),
            "-frames:v", "1", "-q:v", "3", str(dst),
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
        )
        await proc.wait()
        if dst.exists() and dst.stat().st_size > 0:
            await thinking.delete()
            await m.answer_photo(FSInputFile(str(dst)), caption="📸 Кадр из середины видео")
        else:
            await thinking.edit_text("❌ Не удалось извлечь кадр.")
    finally:
        cleanup(src); cleanup(dst)


# ---------- ГОЛОСОВОЕ → ТЕКСТ ----------
@router.callback_query(F.data == "md:voice2text")
async def cb_v2t(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "🔊 <b>Голосовое → текст</b>\n\n"
            "Пришлите голосовое сообщение или аудиофайл.",
            reply_markup=back_home("cat:media"),
        )
    await c.answer()


# ---------- ТЕКСТ → ГОЛОСОВОЕ ----------
@router.callback_query(F.data == "md:text2voice")
async def cb_t2v(c: CallbackQuery, state: FSMContext) -> None:
    from ..states import TranslateStates
    await state.set_state(TranslateStates.tts_text)
    if c.message:
        await c.message.edit_text(
            "📝 <b>Текст → голосовое</b>\nПришлите текст (до 500 симв.):",
            reply_markup=back_home("cat:media"),
        )
    await c.answer()
