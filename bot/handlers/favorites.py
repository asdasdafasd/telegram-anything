"""Избранное (упрощённая версия)."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from ..database import db
from ..keyboards import back_home, kb_fav

router = Router(name="favorites")


@router.callback_query(F.data.startswith("fav:"))
async def cb_fav_kind(c: CallbackQuery) -> None:
    if not c.from_user: return
    kind = (c.data or "").split(":")[1]
    kind_map = {"notes":"note","quotes":"quote","jokes":"joke","cities":"city"}
    real = kind_map.get(kind, kind)
    if real == "note":
        items = await db.list_notes(c.from_user.id, limit=20)
        if not items:
            if c.message:
                await c.message.edit_text("📭 Пусто. В разделе «Продуктивность → Заметки» создайте что-нибудь.",
                                          reply_markup=kb_fav())
            await c.answer(); return
        lines = ["⭐ <b>Заметки:</b>\n"]
        for n in items[:20]:
            lines.append(f"• {n['title'] or n['body'][:40]}")
        if c.message:
            await c.message.edit_text("\n".join(lines), reply_markup=kb_fav())
        await c.answer(); return
    favs = await db.list_favorites(c.from_user.id, kind=real)
    if not favs:
        if c.message:
            await c.message.edit_text(
                "📭 Здесь пока пусто.\n\n"
                "Совет: рядом с шутками/цитатами появится кнопка «⭐ В избранное».",
                reply_markup=kb_fav(),
            )
        await c.answer(); return
    lines = [f"⭐ <b>{kind}:</b>\n"]
    for f in favs[:20]:
        p = f["payload"]
        text = p.get("text") or p.get("q") or str(p)
        lines.append(f"• {text[:100]}")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_fav())
    await c.answer()


@router.callback_query(F.data.startswith("fav_add:"))
async def cb_fav_add(c: CallbackQuery) -> None:
    if not c.from_user: return
    parts = (c.data or "").split(":", 2)
    if len(parts) < 3:
        await c.answer("Ошибка", show_alert=True); return
    _, kind, text = parts
    await db.add_favorite(c.from_user.id, kind, {"text": text})
    await c.answer(f"⭐ Добавлено в избранное ({kind})", show_alert=False)
