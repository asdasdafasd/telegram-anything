"""Обработка фото: ресайз, ч/б, сепия, размытие, инверсия, круглый аватар, пикселизация, сжатие, EXIF, стикер→PNG."""
from __future__ import annotations

import io

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message
from PIL import Image, ImageDraw, ImageFilter, ImageOps

from ..keyboards import back_home, kb_img
from ..states import ImgStates

router = Router(name="image_tools")


PROMPTS = {
    "im:resize":   ("📐 <b>Изменить размер</b>", ImgStates.waiting_photo_resize),
    "im:bw":       ("⚫ <b>Ч/Б фото</b>", ImgStates.waiting_photo_bw),
    "im:sepia":    ("🟤 <b>Сепия</b>", ImgStates.waiting_photo_sepia),
    "im:blur":     ("💫 <b>Размытие</b>", ImgStates.waiting_photo_blur),
    "im:invert":   ("🔃 <b>Инверсия</b>", ImgStates.waiting_photo_invert),
    "im:circle":   ("⚪ <b>Круглая аватарка</b>", ImgStates.waiting_photo_circle),
    "im:pixel":    ("🟨 <b>Пикселизация</b>", ImgStates.waiting_photo_pixelate),
    "im:compress": ("🗜 <b>Сжатие до &lt; 1 МБ</b>", ImgStates.waiting_photo_compress),
    "im:meta":     ("ℹ️ <b>EXIF / метаданные</b>", ImgStates.waiting_photo_meta),
    "im:sticker":  ("🖼 <b>Стикер → PNG</b>\nПришлите стикер:", ImgStates.waiting_photo_meta),
}


@router.callback_query(F.data.in_(list(PROMPTS.keys())))
async def cb_prompt(c: CallbackQuery, state: FSMContext) -> None:
    title, st = PROMPTS[c.data]  # type: ignore[index]
    await state.set_state(st)
    if c.message:
        await c.message.edit_text(
            f"{title}\nПришлите фото (как photo, не как файл).",
            reply_markup=back_home("cat:img"),
        )
    await c.answer()


async def _get_photo_bytes(m: Message) -> bytes | None:
    file_id = None
    if m.photo:
        file_id = m.photo[-1].file_id
    elif m.sticker and not m.sticker.is_animated and not m.sticker.is_video:
        file_id = m.sticker.file_id
    elif m.document and m.document.mime_type and m.document.mime_type.startswith("image/"):
        file_id = m.document.file_id
    if not file_id:
        return None
    buf = await m.bot.download(file_id)  # type: ignore[union-attr]
    return buf.read() if buf else None


def _send_photo(data: bytes) -> BufferedInputFile:
    return BufferedInputFile(data, filename="edited.jpg")


@router.message(ImgStates.waiting_photo_resize, F.photo | F.document)
async def h_resize(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = Image.open(io.BytesIO(data)).convert("RGB")
    img.thumbnail((1024, 1024))
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=88); buf.seek(0)
    await m.answer_photo(BufferedInputFile(buf.getvalue(), "resized.jpg"),
                         caption=f"📐 {img.size[0]}×{img.size[1]}", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_bw, F.photo | F.document)
async def h_bw(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = Image.open(io.BytesIO(data)).convert("L")
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=90); buf.seek(0)
    await m.answer_photo(BufferedInputFile(buf.getvalue(), "bw.jpg"),
                         caption="⚫ Ч/Б", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_sepia, F.photo | F.document)
async def h_sepia(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = Image.open(io.BytesIO(data)).convert("L")
    sepia = ImageOps.colorize(img, black="#3b2f1e", white="#e8d5a3")
    buf = io.BytesIO(); sepia.save(buf, "JPEG", quality=90); buf.seek(0)
    await m.answer_photo(BufferedInputFile(buf.getvalue(), "sepia.jpg"),
                         caption="🟤 Сепия", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_blur, F.photo | F.document)
async def h_blur(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = Image.open(io.BytesIO(data)).convert("RGB").filter(ImageFilter.GaussianBlur(6))
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=90); buf.seek(0)
    await m.answer_photo(BufferedInputFile(buf.getvalue(), "blur.jpg"),
                         caption="💫 Размыто", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_invert, F.photo | F.document)
async def h_invert(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = ImageOps.invert(Image.open(io.BytesIO(data)).convert("RGB"))
    buf = io.BytesIO(); img.save(buf, "JPEG", quality=90); buf.seek(0)
    await m.answer_photo(BufferedInputFile(buf.getvalue(), "inv.jpg"),
                         caption="🔃 Инверсия", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_circle, F.photo | F.document)
async def h_circle(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = Image.open(io.BytesIO(data)).convert("RGBA")
    size = min(img.size)
    img = img.crop(((img.width-size)//2, (img.height-size)//2,
                    (img.width+size)//2, (img.height+size)//2))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).ellipse((0,0,size,size), fill=255)
    out = Image.new("RGBA", (size, size), (0,0,0,0))
    out.paste(img, (0,0), mask)
    buf = io.BytesIO(); out.save(buf, "PNG"); buf.seek(0)
    await m.answer_document(BufferedInputFile(buf.getvalue(), "avatar.png"),
                            caption="⚪ Круглый аватар (PNG)", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_pixelate, F.photo | F.document)
async def h_pixel(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = Image.open(io.BytesIO(data)).convert("RGB")
    small = img.resize((max(16, img.width//16), max(16, img.height//16)), Image.NEAREST)
    px = small.resize(img.size, Image.NEAREST)
    buf = io.BytesIO(); px.save(buf, "JPEG", quality=88); buf.seek(0)
    await m.answer_photo(BufferedInputFile(buf.getvalue(), "pixel.jpg"),
                         caption="🟨 Пиксель-арт", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_compress, F.photo | F.document)
async def h_compress(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data: return
    img = Image.open(io.BytesIO(data)).convert("RGB")
    q = 90
    buf = io.BytesIO()
    while q >= 30:
        buf = io.BytesIO(); img.save(buf, "JPEG", quality=q, optimize=True)
        if buf.tell() < 1_000_000:
            break
        q -= 10
    buf.seek(0)
    kb = buf.getbuffer().nbytes / 1024
    await m.answer_photo(BufferedInputFile(buf.getvalue(), "compressed.jpg"),
                         caption=f"🗜 Сжато: {kb:.0f} КБ (Q={q})", reply_markup=kb_img())


@router.message(ImgStates.waiting_photo_meta, F.photo | F.document | F.sticker)
async def h_meta(m: Message, state: FSMContext) -> None:
    await state.clear()
    data = await _get_photo_bytes(m)
    if not data:
        await m.answer("Не удалось получить изображение."); return
    # если пришёл стикер — сохраним как PNG
    if m.sticker:
        try:
            img = Image.open(io.BytesIO(data)).convert("RGBA")
            buf = io.BytesIO(); img.save(buf, "PNG"); buf.seek(0)
            await m.answer_document(
                BufferedInputFile(buf.getvalue(), "sticker.png"),
                caption="🖼 Стикер → PNG", reply_markup=kb_img(),
            )
            return
        except Exception as e:
            await m.answer(f"❌ {e}"); return
    # иначе — метаданные
    img = Image.open(io.BytesIO(data))
    info = [f"ℹ️ <b>Метаданные</b>\n",
            f"Формат: <b>{img.format}</b>",
            f"Размер: <b>{img.size[0]}×{img.size[1]}</b>",
            f"Режим: <b>{img.mode}</b>",
            f"Размер файла: <b>{len(data)/1024:.1f} КБ</b>"]
    try:
        exif = img.getexif() or {}
        if exif:
            from PIL.ExifTags import TAGS
            info.append("\n<b>EXIF:</b>")
            for tag_id, value in list(exif.items())[:10]:
                tag = TAGS.get(tag_id, tag_id)
                info.append(f"• {tag}: <code>{str(value)[:60]}</code>")
        else:
            info.append("\n<i>EXIF отсутствует.</i>")
    except Exception:
        pass
    await m.answer("\n".join(info), reply_markup=kb_img())
