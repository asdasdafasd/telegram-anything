"""Инфо: погода, курсы, крипта, новости, фильмы, IP, whois, луна, время, акции, праздники."""
from __future__ import annotations

from datetime import datetime

import pytz
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..database import db
from ..keyboards import back_home, kb_info
from ..services import apis
from ..services.http import get_json
from ..states import InfoStates

router = Router(name="info")


# ================= ПОГОДА =================
@router.callback_query(F.data == "i:weather")
async def cb_weather(c: CallbackQuery, state: FSMContext) -> None:
    if not c.from_user:
        return
    user = await db.get_user(c.from_user.id)
    city = user["city"] if user and user["city"] else None
    if city:
        await _show_weather(c, city)
        return
    await state.set_state(InfoStates.weather_city)
    if c.message:
        await c.message.edit_text(
            "🌤 <b>Погода</b>\nВведите город (например: <code>Москва</code> или <code>Moscow</code>):",
            reply_markup=back_home("cat:info"),
        )
    await c.answer()


async def _show_weather(c: CallbackQuery, city: str) -> None:
    try:
        cur = await apis.weather_current(city)
        fc = await apis.weather_forecast(city)
    except Exception as e:
        if c.message:
            await c.message.edit_text(f"❌ {e}", reply_markup=kb_info())
        await c.answer(); return
    main = cur.get("main", {}); wind = cur.get("wind", {}); w0 = (cur.get("weather") or [{}])[0]
    lines = [
        f"🌤 <b>{cur.get('name','')}, {cur.get('sys',{}).get('country','')}</b>",
        f"{w0.get('description','').capitalize()}",
        f"🌡 <b>{main.get('temp')}°C</b> (ощущается {main.get('feels_like')}°C)",
        f"💧 Влажность: {main.get('humidity')}%",
        f"💨 Ветер: {wind.get('speed')} м/с",
        f"🌫 Давление: {main.get('pressure')} гПа",
        "",
        "<b>📅 Прогноз (сутки):</b>",
    ]
    for item in fc.get("list", [])[:5]:
        dt = datetime.fromtimestamp(item["dt"]).strftime("%H:%M")
        t = item["main"]["temp"]
        d = item["weather"][0]["description"]
        lines.append(f"• {dt}: {t}°C, {d}")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_info())
    await c.answer()


@router.message(InfoStates.weather_city, F.text)
async def h_weather(m: Message, state: FSMContext) -> None:
    await state.clear()
    city = (m.text or "").strip()
    try:
        cur = await apis.weather_current(city)
    except Exception as e:
        await m.answer(f"❌ {e}", reply_markup=kb_info()); return
    main = cur.get("main", {}); wind = cur.get("wind", {}); w0 = (cur.get("weather") or [{}])[0]
    txt = (
        f"🌤 <b>{cur.get('name','')}, {cur.get('sys',{}).get('country','')}</b>\n"
        f"{w0.get('description','').capitalize()}\n"
        f"🌡 <b>{main.get('temp')}°C</b> (ощущается {main.get('feels_like')}°C)\n"
        f"💧 Влажность: {main.get('humidity')}%\n"
        f"💨 Ветер: {wind.get('speed')} м/с\n"
        f"🌫 Давление: {main.get('pressure')} гПа"
    )
    await m.answer(txt, reply_markup=kb_info())


# ================= КУРСЫ =================
@router.callback_query(F.data == "i:exchange")
async def cb_exchange(c: CallbackQuery) -> None:
    try:
        rates = await apis.exchange_rates("USD")
    except Exception as e:
        if c.message:
            await c.message.edit_text(f"❌ {e}", reply_markup=kb_info())
        await c.answer(); return
    lines = ["💱 <b>Курсы к USD:</b>\n"]
    for cur in ["EUR", "GBP", "RUB", "CNY", "JPY", "KZT", "UAH", "BYN", "TRY", "INR"]:
        v = rates.get(cur)
        if v:
            lines.append(f"• 1 USD = <b>{v:.4f}</b> {cur}")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_info())
    await c.answer()


# ================= КРИПТА =================
@router.callback_query(F.data == "i:crypto")
async def cb_crypto(c: CallbackQuery, state: FSMContext) -> None:
    # покажем ТОП сразу
    try:
        text_lines = ["₿ <b>Крипта (топ):</b>\n"]
        for sym in ["btc", "eth", "sol", "ton", "bnb", "xrp", "doge"]:
            try:
                d = await apis.crypto_price(sym)
                usd = d.get("usd", 0)
                ch = d.get("usd_24h_change", 0.0) or 0.0
                arrow = "📈" if ch >= 0 else "📉"
                text_lines.append(f"• <b>{sym.upper()}</b>: ${usd:,.2f} {arrow} {ch:+.2f}%")
            except Exception:
                continue
        text_lines.append("\n💬 Пришлите тикер (btc/eth/…) для конкретной монеты:")
    except Exception as e:
        text_lines = [f"❌ {e}"]
    await state.set_state(InfoStates.crypto_symbol)
    if c.message:
        await c.message.edit_text("\n".join(text_lines), reply_markup=back_home("cat:info"))
    await c.answer()


@router.message(InfoStates.crypto_symbol, F.text)
async def h_crypto(m: Message, state: FSMContext) -> None:
    await state.clear()
    sym = (m.text or "").strip()
    try:
        d = await apis.crypto_price(sym)
    except Exception as e:
        await m.answer(f"❌ {e}"); return
    ch = d.get("usd_24h_change", 0.0) or 0.0
    arrow = "📈" if ch >= 0 else "📉"
    await m.answer(
        f"₿ <b>{d.get('id','?').title()}</b>\n\n"
        f"USD: <b>${d.get('usd',0):,.4f}</b> {arrow} {ch:+.2f}% (24ч)\n"
        f"EUR: €{d.get('eur',0):,.4f}\n"
        f"RUB: ₽{d.get('rub',0):,.2f}\n"
        f"Cap: ${d.get('usd_market_cap',0):,.0f}",
        reply_markup=kb_info(),
    )


# ================= НОВОСТИ =================
@router.callback_query(F.data == "i:news")
async def cb_news(c: CallbackQuery, state: FSMContext) -> None:
    try:
        items = await apis.news_top(country="ru")
    except Exception as e:
        if c.message:
            await c.message.edit_text(f"❌ {e}", reply_markup=kb_info())
        await c.answer(); return
    if not items:
        if c.message:
            await c.message.edit_text("Новостей нет.", reply_markup=kb_info())
        await c.answer(); return
    lines = ["📰 <b>Топ новостей:</b>\n"]
    for i, a in enumerate(items[:10], 1):
        title = a.get("title", "")[:100]
        url = a.get("url", "")
        lines.append(f"{i}. <a href=\"{url}\">{title}</a>")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_info(),
                                  disable_web_page_preview=True)
    await c.answer()


# ================= ФИЛЬМЫ =================
@router.callback_query(F.data == "i:movie")
async def cb_movie(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(InfoStates.movie_query)
    await state.update_data(mode="movie")
    if c.message:
        await c.message.edit_text(
            "🎬 <b>Поиск фильма/сериала</b>\nВведите название:",
            reply_markup=back_home("cat:info"),
        )
    await c.answer()


# ================= КНИГИ (OpenLibrary — без ключа) =================
@router.callback_query(F.data == "i:book")
async def cb_book(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(InfoStates.movie_query)
    await state.update_data(mode="book")
    if c.message:
        await c.message.edit_text(
            "📚 <b>Поиск книги</b>\nВведите название или автора:",
            reply_markup=back_home("cat:info"),
        )
    await c.answer()


@router.message(InfoStates.movie_query, F.text)
async def h_movie_or_book(m: Message, state: FSMContext) -> None:
    data = await state.get_data()
    mode = data.get("mode", "movie")
    await state.clear()
    q = (m.text or "").strip()
    if not q:
        return
    if mode == "book":
        try:
            d = await get_json("https://openlibrary.org/search.json",
                               params={"q": q, "limit": 8})
        except Exception as e:
            await m.answer(f"❌ {e}"); return
        docs = d.get("docs", [])
        if not docs:
            await m.answer("Ничего не найдено.", reply_markup=kb_info()); return
        lines = [f"📚 <b>Результаты по «{q}»:</b>\n"]
        for b in docs[:8]:
            title = b.get("title", "?")
            authors = ", ".join(b.get("author_name", [])[:2]) or "—"
            year = b.get("first_publish_year", "—")
            lines.append(f"📕 <b>{title}</b>\n👤 {authors} • 📅 {year}\n")
        await m.answer("\n".join(lines), reply_markup=kb_info())
        return
    # фильм
    try:
        results = await apis.tmdb_search(q)
    except Exception as e:
        await m.answer(f"❌ {e}"); return
    if not results:
        await m.answer("Ничего не найдено.", reply_markup=kb_info()); return
    lines = [f"🎬 <b>Результаты по «{q}»:</b>\n"]
    for r in results[:8]:
        title = r.get("title") or r.get("name") or "?"
        year = (r.get("release_date") or r.get("first_air_date") or "----")[:4]
        rating = r.get("vote_average") or 0
        overview = (r.get("overview") or "")[:180]
        lines.append(f"🎬 <b>{title}</b> ({year}) ⭐ {rating:.1f}\n<i>{overview}</i>\n")
    await m.answer("\n".join(lines), reply_markup=kb_info())


# ================= IP =================
@router.callback_query(F.data == "i:ip")
async def cb_ip(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(InfoStates.ip_query)
    if c.message:
        await c.message.edit_text(
            "🌐 <b>Данные по IP</b>\nПришлите IP (или «my» — для собственного /внешнего IP):",
            reply_markup=back_home("cat:info"),
        )
    await c.answer()


@router.message(InfoStates.ip_query, F.text)
async def h_ip(m: Message, state: FSMContext) -> None:
    await state.clear()
    ip = (m.text or "").strip()
    if ip.lower() == "my":
        ip = ""
    try:
        d = await apis.ip_info(ip)
    except Exception as e:
        await m.answer(f"❌ {e}"); return
    # унифицируем поля (ipinfo vs ip-api)
    q = d.get("ip") or d.get("query") or "?"
    country = d.get("country") or d.get("countryCode") or "—"
    city = d.get("city") or "—"
    org = d.get("org") or d.get("isp") or d.get("as") or "—"
    loc = d.get("loc") or f"{d.get('lat','?')},{d.get('lon','?')}"
    tz = d.get("timezone") or "—"
    await m.answer(
        f"🌐 <b>{q}</b>\n\n"
        f"🌍 Страна: {country}\n"
        f"🏙 Город: {city}\n"
        f"🏢 Организация: {org}\n"
        f"📍 Координаты: <code>{loc}</code>\n"
        f"🕐 TZ: {tz}",
        reply_markup=kb_info(),
    )


# ================= DOMAIN =================
@router.callback_query(F.data == "i:domain")
async def cb_domain(c: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(InfoStates.domain_whois)
    await state.update_data(mode="dns")
    if c.message:
        await c.message.edit_text(
            "🕵️ <b>DNS / whois</b>\nПришлите домен:",
            reply_markup=back_home("cat:info"),
        )
    await c.answer()


# ================= ФАЗА ЛУНЫ =================
@router.callback_query(F.data == "i:moon")
async def cb_moon(c: CallbackQuery) -> None:
    try:
        d = await apis.moon_phase()
    except Exception as e:
        if c.message:
            await c.message.edit_text(f"❌ {e}", reply_markup=kb_info())
        await c.answer(); return
    phase = d.get("Phase", "—")
    illum = d.get("Illumination", 0)
    age = d.get("Age", 0)
    emoji_map = {
        "New Moon": "🌑", "Waxing Crescent": "🌒", "First Quarter": "🌓",
        "Waxing Gibbous": "🌔", "Full Moon": "🌕", "Waning Gibbous": "🌖",
        "Last Quarter": "🌗", "Waning Crescent": "🌘",
    }
    em = emoji_map.get(phase, "🌙")
    if c.message:
        await c.message.edit_text(
            f"{em} <b>Фаза Луны</b>\n\n"
            f"Название: <b>{phase}</b>\n"
            f"Освещённость: <b>{illum*100:.0f}%</b>\n"
            f"Возраст: <b>{age:.1f} дней</b>",
            reply_markup=kb_info(),
        )
    await c.answer()


# ================= ВРЕМЯ В ГОРОДЕ =================
@router.callback_query(F.data == "i:time")
async def cb_time(c: CallbackQuery) -> None:
    zones = [
        ("🇷🇺 Москва", "Europe/Moscow"), ("🇬🇧 Лондон", "Europe/London"),
        ("🇺🇸 Нью-Йорк", "America/New_York"), ("🇺🇸 Лос-Анджелес", "America/Los_Angeles"),
        ("🇯🇵 Токио", "Asia/Tokyo"), ("🇨🇳 Пекин", "Asia/Shanghai"),
        ("🇦🇪 Дубай", "Asia/Dubai"), ("🇦🇺 Сидней", "Australia/Sydney"),
        ("🇹🇷 Стамбул", "Europe/Istanbul"), ("🇩🇪 Берлин", "Europe/Berlin"),
    ]
    lines = ["🕐 <b>Мировое время:</b>\n"]
    for name, tz in zones:
        now = datetime.now(pytz.timezone(tz))
        lines.append(f"{name}: <code>{now.strftime('%H:%M')}</code> ({now.strftime('%d.%m')})")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_info())
    await c.answer()


# ================= АКЦИИ (упрощённо — через Stooq CSV) =================
@router.callback_query(F.data == "i:stocks")
async def cb_stocks(c: CallbackQuery, state: FSMContext) -> None:
    from ..services.http import get_text
    tickers = ["AAPL", "MSFT", "GOOGL", "TSLA", "NVDA", "META", "AMZN"]
    lines = ["📈 <b>Акции (по Stooq):</b>\n"]
    for t in tickers:
        try:
            txt = await get_text(f"https://stooq.com/q/l/?s={t.lower()}.us&f=sd2t2ohlcv&h&e=csv")
            row = txt.strip().split("\n")[1].split(",")
            close, chg = row[6], row[7] if len(row) > 7 else ""
            lines.append(f"• <b>{t}</b>: ${close}")
        except Exception:
            lines.append(f"• {t}: —")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_info())
    await c.answer()


# ================= ПРАЗДНИКИ =================
@router.callback_query(F.data == "i:holidays")
async def cb_holidays(c: CallbackQuery) -> None:
    try:
        hs_ru = await apis.holidays_today("RU")
        hs_us = await apis.holidays_today("US")
    except Exception as e:
        if c.message:
            await c.message.edit_text(f"❌ {e}", reply_markup=kb_info())
        await c.answer(); return
    lines = ["📅 <b>Праздники сегодня:</b>\n"]
    if hs_ru:
        lines.append("🇷🇺 <b>Россия:</b>")
        for h in hs_ru:
            lines.append(f"• {h.get('localName')} ({h.get('name')})")
    else:
        lines.append("🇷🇺 Россия: официальных нет.")
    if hs_us:
        lines.append("\n🇺🇸 <b>США:</b>")
        for h in hs_us:
            lines.append(f"• {h.get('localName')}")
    if c.message:
        await c.message.edit_text("\n".join(lines), reply_markup=kb_info())
    await c.answer()
