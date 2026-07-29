"""Утилиты: QR, штрих-код, пароли, калькулятор, хэши, base64, UUID, timestamp, ping, whois."""
from __future__ import annotations

import asyncio
import base64 as b64
import hashlib
import io
import random
import re
import secrets
import socket
import string
import time
import uuid
from datetime import datetime

import qrcode
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from ..keyboards import (back_home, kb_base64, kb_hash, kb_password_length,
                         kb_qr_types, kb_utils)
from ..states import UtilStates

router = Router(name="utilities")


# ================= QR-код =================
@router.callback_query(F.data == "u:qr_make")
async def cb_qr(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "📱 <b>QR-код</b>\nЧто зашифровать?",
            reply_markup=kb_qr_types(),
        )
    await c.answer()


@router.callback_query(F.data.startswith("qr:"))
async def cb_qr_type(c: CallbackQuery, state: FSMContext) -> None:
    kind = (c.data or "").split(":", 1)[1]
    await state.set_state(UtilStates.qr_text)
    await state.update_data(qr_kind=kind)
    prompts = {
        "text":  "📝 Пришлите текст или URL:",
        "email": "📧 Пришлите email (можно: <code>email@domain.com|Тема|Тело</code>):",
        "phone": "📞 Пришлите номер телефона (например <code>+79991234567</code>):",
        "wifi":  "📶 Формат: <code>SSID|password|WPA</code> (или WEP/nopass)",
    }
    if c.message:
        await c.message.edit_text(prompts[kind], reply_markup=back_home("u:qr_make"))
    await c.answer()


@router.message(UtilStates.qr_text, F.text)
async def h_qr(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    kind = data.get("qr_kind", "text")
    raw = (m.text or "").strip()
    payload = raw
    if kind == "email":
        parts = raw.split("|")
        addr = parts[0]
        subj = parts[1] if len(parts) > 1 else ""
        body = parts[2] if len(parts) > 2 else ""
        payload = f"mailto:{addr}?subject={subj}&body={body}"
    elif kind == "phone":
        payload = f"tel:{raw}"
    elif kind == "wifi":
        p = raw.split("|")
        if len(p) < 2:
            await m.answer("Формат: SSID|password|WPA"); return
        ssid, pwd = p[0], p[1]
        enc = p[2] if len(p) > 2 else "WPA"
        payload = f"WIFI:T:{enc};S:{ssid};P:{pwd};;"
    await state.clear()
    img = qrcode.make(payload)
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    await m.answer_photo(
        BufferedInputFile(buf.getvalue(), "qr.png"),
        caption=f"📱 QR-код готов ({kind})",
        reply_markup=kb_utils(),
    )


@router.callback_query(F.data == "u:qr_read")
async def cb_qr_read(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "📷 <b>Читаем QR</b>\nПришлите фото с QR-кодом (как фото, не документ).\n\n"
            "⚠️ Для чтения нужна библиотека <code>pyzbar</code> и системный <b>zbar</b>. "
            "Если у вас на сервере их нет — используйте онлайн-сканер.",
            reply_markup=back_home("cat:utils"),
        )
    await c.answer()


# ================= ШТРИХ-КОД =================
@router.callback_query(F.data == "u:barcode")
async def cb_barcode(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UtilStates.barcode_text)
    if c.message:
        await c.message.edit_text(
            "📊 <b>Штрих-код (Code128)</b>\nПришлите текст/цифры:",
            reply_markup=back_home("cat:utils"),
        )
    await c.answer()


@router.message(UtilStates.barcode_text, F.text)
async def h_barcode(m: Message, state: FSMContext) -> None:
    await state.clear()
    text = (m.text or "").strip()
    try:
        import barcode
        from barcode.writer import ImageWriter
        buf = io.BytesIO()
        code = barcode.get("code128", text, writer=ImageWriter())
        code.write(buf)
        buf.seek(0)
        await m.answer_photo(
            BufferedInputFile(buf.getvalue(), "barcode.png"),
            caption=f"📊 Штрих-код: <code>{text}</code>",
            reply_markup=kb_utils(),
        )
    except Exception as e:
        await m.answer(f"❌ Ошибка: {e}")


# ================= КОРОТКАЯ ССЫЛКА =================
@router.callback_query(F.data == "u:short")
async def cb_short(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UtilStates.shorten_url)
    if c.message:
        await c.message.edit_text(
            "🔗 <b>Сокращение ссылки</b>\nПришлите URL (через tinyurl / is.gd):",
            reply_markup=back_home("cat:utils"),
        )
    await c.answer()


@router.message(UtilStates.shorten_url, F.text)
async def h_short(m: Message, state: FSMContext) -> None:
    await state.clear()
    url = (m.text or "").strip()
    if not url.startswith(("http://", "https://")):
        await m.answer("Ссылка должна начинаться с http:// или https://")
        return
    try:
        import pyshorteners
        s = pyshorteners.Shortener(timeout=10)
        try:
            short = s.tinyurl.short(url)
        except Exception:
            short = s.isgd.short(url)
        await m.answer(f"🔗 <b>Короткая ссылка:</b>\n<code>{short}</code>", reply_markup=kb_utils())
    except Exception as e:
        await m.answer(f"❌ Не удалось: {e}", reply_markup=kb_utils())


# ================= ПАРОЛЬ =================
@router.callback_query(F.data == "u:password")
async def cb_pw(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text(
            "🔐 <b>Генератор паролей</b>\nВыберите длину:",
            reply_markup=kb_password_length(),
        )
    await c.answer()


@router.callback_query(F.data.startswith("pw:"))
async def cb_pw_gen(c: CallbackQuery) -> None:
    n = int((c.data or "pw:12").split(":")[1])
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{}"
    pw = "".join(secrets.choice(alphabet) for _ in range(n))
    if c.message:
        await c.message.answer(
            f"🔐 <b>Пароль ({n} симв.):</b>\n<code>{pw}</code>\n\n"
            f"Сила: {'💪 очень надёжный' if n>=16 else '👍 надёжный' if n>=12 else '⚠️ слабоват'}",
            reply_markup=kb_utils(),
        )
    await c.answer("Сгенерировано ✅")


# ================= СЛУЧАЙНОЕ ЧИСЛО =================
@router.callback_query(F.data == "u:random")
async def cb_rand(c: CallbackQuery) -> None:
    nums = [random.randint(1, 100) for _ in range(5)]
    text = (
        f"🎲 <b>Случайные числа:</b>\n\n"
        f"• От 1 до 10: <code>{random.randint(1,10)}</code>\n"
        f"• От 1 до 100: <code>{random.randint(1,100)}</code>\n"
        f"• От 1 до 1000: <code>{random.randint(1,1000)}</code>\n"
        f"• 5 чисел (1-100): <code>{nums}</code>\n"
        f"• UUID: <code>{uuid.uuid4()}</code>"
    )
    if c.message:
        await c.message.edit_text(text, reply_markup=kb_utils())
    await c.answer()


# ================= КАЛЬКУЛЯТОР =================
SAFE_CALC = re.compile(r"^[\d\s+\-*/().%,]+$")

@router.callback_query(F.data == "u:calc")
async def cb_calc(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UtilStates.calc_expr)
    if c.message:
        await c.message.edit_text(
            "🔢 <b>Калькулятор</b>\n\n"
            "Пришлите выражение: <code>2+2*10</code>, <code>(15+3)/6</code>, <code>100%15</code>\n"
            "Разрешено: <code>+ − * / ( ) . %</code>",
            reply_markup=back_home("cat:utils"),
        )
    await c.answer()


@router.message(UtilStates.calc_expr, F.text)
async def h_calc_or_ts(m: Message, state: FSMContext) -> None:
    """Единый хендлер: калькулятор ИЛИ конвертер timestamp — по data['mode']."""
    data = await state.get_data()
    text = (m.text or "").strip()
    mode = data.get("mode", "calc")
    if mode == "timestamp":
        await state.clear()
        try:
            if text.isdigit():
                ts = int(text)
                dt = datetime.utcfromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S UTC")
                await m.answer(f"⏱ <code>{ts}</code> → <b>{dt}</b>", reply_markup=kb_utils())
            else:
                fmts = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d",
                        "%d.%m.%Y %H:%M", "%d.%m.%Y"]
                dt = None
                for f in fmts:
                    try: dt = datetime.strptime(text, f); break
                    except ValueError: continue
                if not dt:
                    await m.answer("❌ Не понял формат. Пример: <code>2024-01-01 12:00</code>")
                    return
                ts = int(dt.timestamp())
                await m.answer(f"⏱ <b>{text}</b> → <code>{ts}</code>", reply_markup=kb_utils())
        except Exception as e:
            await m.answer(f"❌ {e}")
        return
    # калькулятор
    expr = text.replace(",", ".")
    if not SAFE_CALC.match(expr) or len(expr) > 200:
        await m.answer("❌ Недопустимые символы. Разрешено только: цифры и + − * / ( ) . %")
        return
    try:
        result = eval(expr, {"__builtins__": {}}, {})  # noqa: S307 — regex-фильтр выше
    except Exception as e:
        await m.answer(f"❌ Ошибка: {e}"); return
    await state.clear()
    await m.answer(f"🔢 <code>{expr}</code>\n\n= <b>{result}</b>", reply_markup=kb_utils())


# ================= КОНВЕРТЕР ЕДИНИЦ =================
CONVERT_HELP = (
    "🔄 <b>Конвертер единиц</b>\n\n"
    "Пример запроса: <code>100 km miles</code>, <code>5 kg lb</code>, <code>32 f c</code>\n\n"
    "Поддержка:\n"
    "• Длина: km, m, cm, mm, mile, yard, foot, inch\n"
    "• Вес: kg, g, mg, lb, oz\n"
    "• Температура: c, f, k\n"
    "• Объём: l, ml, gal"
)

LEN_TO_M = {"km":1000, "m":1, "cm":0.01, "mm":0.001, "mile":1609.344,
            "yard":0.9144, "foot":0.3048, "inch":0.0254, "miles":1609.344,
            "ft":0.3048, "in":0.0254}
WEIGHT_TO_KG = {"kg":1, "g":0.001, "mg":0.000001, "lb":0.45359237, "oz":0.02834952}
VOL_TO_L = {"l":1, "ml":0.001, "gal":3.78541}


@router.callback_query(F.data == "u:units")
async def cb_units(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UtilStates.unit_convert)
    if c.message:
        await c.message.edit_text(CONVERT_HELP, reply_markup=back_home("cat:utils"))
    await c.answer()


@router.message(UtilStates.unit_convert, F.text)
async def h_units(m: Message, state: FSMContext) -> None:
    parts = (m.text or "").lower().replace(",", ".").split()
    if len(parts) != 3:
        await m.answer("Формат: <code>число из в</code>. Пример: <code>100 km miles</code>")
        return
    try:
        value = float(parts[0])
    except ValueError:
        await m.answer("Первый параметр должен быть числом."); return
    frm, to = parts[1], parts[2]
    try:
        result: float | None = None
        # температура отдельная
        if frm in {"c","f","k"} and to in {"c","f","k"}:
            k = {"c": value+273.15, "f": (value-32)*5/9+273.15, "k": value}[frm]
            result = {"c": k-273.15, "f": (k-273.15)*9/5+32, "k": k}[to]
        elif frm in LEN_TO_M and to in LEN_TO_M:
            result = value * LEN_TO_M[frm] / LEN_TO_M[to]
        elif frm in WEIGHT_TO_KG and to in WEIGHT_TO_KG:
            result = value * WEIGHT_TO_KG[frm] / WEIGHT_TO_KG[to]
        elif frm in VOL_TO_L and to in VOL_TO_L:
            result = value * VOL_TO_L[frm] / VOL_TO_L[to]
        else:
            await m.answer("❌ Единицы разных категорий или не поддерживаются."); return
        await state.clear()
        await m.answer(f"🔄 <b>{value} {frm}</b> = <b>{result:.6g} {to}</b>",
                       reply_markup=kb_utils())
    except Exception as e:
        await m.answer(f"❌ {e}")


# ================= ЦВЕТ =================
@router.callback_query(F.data == "u:color")
async def cb_color(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UtilStates.color_hex)
    if c.message:
        await c.message.edit_text(
            "🎨 <b>Цвет</b>\nПришлите HEX (<code>#ff5733</code> или <code>ff5733</code>):",
            reply_markup=back_home("cat:utils"),
        )
    await c.answer()


@router.message(UtilStates.color_hex, F.text)
async def h_color(m: Message, state: FSMContext) -> None:
    from PIL import Image
    hx = (m.text or "").strip().lstrip("#")
    if not re.fullmatch(r"[0-9a-fA-F]{6}", hx):
        await m.answer("❌ Формат: 6 hex-символов, например <code>ff5733</code>"); return
    r, g, b = int(hx[:2],16), int(hx[2:4],16), int(hx[4:],16)
    # HSL
    r_,g_,b_ = r/255, g/255, b/255
    mx, mn = max(r_,g_,b_), min(r_,g_,b_)
    l = (mx+mn)/2
    if mx == mn:
        h_v = s = 0.0
    else:
        d = mx-mn
        s = d/(2-mx-mn) if l > 0.5 else d/(mx+mn)
        if mx == r_: h_v = (g_-b_)/d + (6 if g_<b_ else 0)
        elif mx == g_: h_v = (b_-r_)/d + 2
        else: h_v = (r_-g_)/d + 4
        h_v /= 6
    img = Image.new("RGB", (300, 300), (r, g, b))
    buf = io.BytesIO(); img.save(buf, format="PNG"); buf.seek(0)
    await state.clear()
    await m.answer_photo(
        BufferedInputFile(buf.getvalue(), "color.png"),
        caption=(f"🎨 <b>#{hx.upper()}</b>\n"
                 f"RGB: <code>{r}, {g}, {b}</code>\n"
                 f"HSL: <code>{int(h_v*360)}°, {int(s*100)}%, {int(l*100)}%</code>"),
        reply_markup=kb_utils(),
    )


# ================= HASH =================
@router.callback_query(F.data == "u:hash")
async def cb_hash(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text("#️⃣ <b>Хэш</b>\nВыберите алгоритм:", reply_markup=kb_hash())
    await c.answer()


@router.callback_query(F.data.startswith("hash:"))
async def cb_hash_pick(c: CallbackQuery, state: FSMContext) -> None:
    algo = (c.data or "").split(":")[1]
    await state.set_state(UtilStates.hash_text)
    await state.update_data(algo=algo)
    if c.message:
        await c.message.edit_text(
            f"#️⃣ <b>{algo.upper()}</b>\nПришлите текст:",
            reply_markup=back_home("u:hash"),
        )
    await c.answer()


@router.message(UtilStates.hash_text, F.text)
async def h_hash(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    algo = data.get("algo", "sha256")
    h = hashlib.new(algo, (m.text or "").encode())
    await state.clear()
    await m.answer(
        f"#️⃣ <b>{algo.upper()}</b>\n\n<code>{h.hexdigest()}</code>",
        reply_markup=kb_utils(),
    )


# ================= BASE64 =================
@router.callback_query(F.data == "u:base64")
async def cb_b64(c: CallbackQuery) -> None:
    if c.message:
        await c.message.edit_text("🔡 <b>Base64</b>", reply_markup=kb_base64())
    await c.answer()


@router.callback_query(F.data == "b64:enc")
async def cb_b64_enc(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UtilStates.base64_encode)
    if c.message:
        await c.message.edit_text("🔒 Пришлите текст для кодирования:",
                                  reply_markup=back_home("u:base64"))
    await c.answer()


@router.callback_query(F.data == "b64:dec")
async def cb_b64_dec(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(UtilStates.base64_decode)
    if c.message:
        await c.message.edit_text("🔓 Пришлите base64 для декодирования:",
                                  reply_markup=back_home("u:base64"))
    await c.answer()


@router.message(UtilStates.base64_encode, F.text)
async def h_b64_enc(m: Message, state: FSMContext) -> None:
    await state.clear()
    enc = b64.b64encode((m.text or "").encode()).decode()
    await m.answer(f"🔒 <code>{enc}</code>", reply_markup=kb_utils())


@router.message(UtilStates.base64_decode, F.text)
async def h_b64_dec(m: Message, state: FSMContext) -> None:
    await state.clear()
    try:
        dec = b64.b64decode((m.text or "").strip(), validate=True).decode("utf-8", errors="replace")
        await m.answer(f"🔓 <code>{dec}</code>", reply_markup=kb_utils())
    except Exception as e:
        await m.answer(f"❌ Неверный base64: {e}")


# ================= UUID =================
@router.callback_query(F.data == "u:uuid")
async def cb_uuid(c: CallbackQuery) -> None:
    ids = [str(uuid.uuid4()) for _ in range(5)]
    text = "🆔 <b>UUID v4:</b>\n\n" + "\n".join(f"<code>{i}</code>" for i in ids)
    if c.message:
        await c.message.edit_text(text, reply_markup=kb_utils())
    await c.answer()


# ================= TIMESTAMP =================
@router.callback_query(F.data == "u:timestamp")
async def cb_ts(c: CallbackQuery, state: FSMContext) -> None:
    now = int(time.time())
    dt = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    text = (
        f"⏱ <b>Сейчас</b>\n\n"
        f"Timestamp: <code>{now}</code>\n"
        f"UTC: <code>{dt}</code>\n\n"
        "Пришлите любой timestamp или дату <code>2024-01-01 12:00</code> — конвертирую."
    )
    await state.set_state(UtilStates.calc_expr)  # переиспользуем состояние (переопределим handler ниже)
    await state.update_data(mode="timestamp")
    if c.message:
        await c.message.edit_text(text, reply_markup=back_home("cat:utils"))
    await c.answer()


# ================= PING =================
@router.callback_query(F.data == "u:ping")
async def cb_ping(c: CallbackQuery, state: FSMContext) -> None:
    from ..states import InfoStates
    await state.set_state(InfoStates.domain_whois)
    await state.update_data(mode="ping")
    if c.message:
        await c.message.edit_text(
            "📏 <b>Доступность сайта</b>\nПришлите домен (без http://):",
            reply_markup=back_home("cat:utils"),
        )
    await c.answer()


# ================= WHOIS / DNS =================
@router.callback_query(F.data == "u:whois")
async def cb_whois(c: CallbackQuery, state: FSMContext) -> None:
    from ..states import InfoStates
    await state.set_state(InfoStates.domain_whois)
    await state.update_data(mode="dns")
    if c.message:
        await c.message.edit_text(
            "🌐 <b>Whois / DNS</b>\nПришлите домен:",
            reply_markup=back_home("cat:utils"),
        )
    await c.answer()


from ..states import InfoStates as _InfoStates


@router.message(_InfoStates.domain_whois, F.text)
async def _fallback_domain(m: Message, state: FSMContext) -> None:
    """Обрабатывает ping/dns из состояния InfoStates.domain_whois."""
    data = await state.get_data()
    mode = data.get("mode", "dns")
    domain = re.sub(r"^https?://", "", (m.text or "").strip()).rstrip("/")
    await state.clear()
    if not re.match(r"^[\w.\-]+\.[a-z]{2,}$", domain, re.IGNORECASE):
        await m.answer("❌ Не похоже на домен."); return
    if mode == "ping":
        try:
            start = time.time()
            loop = asyncio.get_running_loop()
            ip = await loop.run_in_executor(None, socket.gethostbyname, domain)
            # проба tcp 80/443
            reachable = False
            for port in (443, 80):
                try:
                    fut = asyncio.open_connection(ip, port)
                    _, w = await asyncio.wait_for(fut, timeout=5)
                    w.close(); await w.wait_closed()
                    reachable = True; break
                except Exception: continue
            ms = int((time.time()-start)*1000)
            await m.answer(
                f"📏 <b>{domain}</b>\n\n"
                f"IP: <code>{ip}</code>\n"
                f"Доступность: {'✅ онлайн' if reachable else '❌ не отвечает'}\n"
                f"Время: <code>{ms} мс</code>",
                reply_markup=kb_utils(),
            )
        except Exception as e:
            await m.answer(f"❌ {e}")
    else:  # dns
        try:
            loop = asyncio.get_running_loop()
            infos = await loop.run_in_executor(None, socket.getaddrinfo, domain, None)
            ips = sorted({info[4][0] for info in infos})
            await m.answer(
                f"🌐 <b>DNS для {domain}</b>\n\n" + "\n".join(f"• <code>{i}</code>" for i in ips),
                reply_markup=kb_utils(),
            )
        except Exception as e:
            await m.answer(f"❌ {e}")
