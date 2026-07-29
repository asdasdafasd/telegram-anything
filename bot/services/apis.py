"""Обёртки над внешними бесплатными API + fallbacks на публичные без ключей."""
from __future__ import annotations

import html
import random
from typing import Any

from ..config import config
from .http import get_json, get_text


# ================= ПОГОДА =================
async def weather_current(city: str, lang: str = "ru") -> dict:
    """OpenWeatherMap current weather. Требует OPENWEATHER_API_KEY."""
    if not config or not config.openweather_api_key:
        raise RuntimeError(
            "Погода требует OPENWEATHER_API_KEY в .env "
            "(бесплатно: https://openweathermap.org/api)"
        )
    url = "https://api.openweathermap.org/data/2.5/weather"
    return await get_json(
        url,
        params={
            "q": city,
            "appid": config.openweather_api_key,
            "units": "metric",
            "lang": lang,
        },
    )


async def weather_forecast(city: str, lang: str = "ru") -> dict:
    if not config or not config.openweather_api_key:
        raise RuntimeError("OPENWEATHER_API_KEY не задан.")
    url = "https://api.openweathermap.org/data/2.5/forecast"
    return await get_json(
        url,
        params={
            "q": city,
            "appid": config.openweather_api_key,
            "units": "metric",
            "lang": lang,
            "cnt": 8,
        },
    )


# ================= КУРСЫ =================
async def exchange_rates(base: str = "USD") -> dict:
    """ExchangeRate-API v6 (free) или fallback на open.er-api.com (без ключа)."""
    if config and config.exchange_api_key:
        url = f"https://v6.exchangerate-api.com/v6/{config.exchange_api_key}/latest/{base.upper()}"
        data = await get_json(url)
        return data.get("conversion_rates", {})
    # fallback: полностью бесплатный публичный
    url = f"https://open.er-api.com/v6/latest/{base.upper()}"
    data = await get_json(url)
    return data.get("rates", {})


# ================= КРИПТА (без ключей) =================
async def crypto_price(symbol: str) -> dict:
    """CoinGecko simple price — бесплатно, без ключа."""
    # symbol → CoinGecko id (маленький словарь популярных)
    mapping = {
        "btc": "bitcoin", "eth": "ethereum", "sol": "solana",
        "usdt": "tether", "usdc": "usd-coin", "bnb": "binancecoin",
        "xrp": "ripple", "ada": "cardano", "doge": "dogecoin",
        "ton": "the-open-network", "trx": "tron", "dot": "polkadot",
        "matic": "matic-network", "shib": "shiba-inu", "avax": "avalanche-2",
        "ltc": "litecoin", "link": "chainlink", "atom": "cosmos",
        "near": "near", "op": "optimism",
    }
    coin_id = mapping.get(symbol.lower(), symbol.lower())
    url = "https://api.coingecko.com/api/v3/simple/price"
    data = await get_json(
        url,
        params={
            "ids": coin_id,
            "vs_currencies": "usd,eur,rub",
            "include_24hr_change": "true",
            "include_market_cap": "true",
        },
    )
    if not data:
        raise RuntimeError(f"Криптовалюта «{symbol}» не найдена.")
    return {"id": coin_id, **next(iter(data.values()))}


# ================= НОВОСТИ =================
async def news_top(topic: str = "", country: str = "ru") -> list[dict]:
    if not config or not config.news_api_key:
        raise RuntimeError(
            "Новости требуют NEWS_API_KEY в .env (бесплатно: https://newsapi.org/register)"
        )
    url = "https://newsapi.org/v2/top-headlines"
    params: dict[str, Any] = {"apiKey": config.news_api_key, "pageSize": 10}
    if topic:
        params["q"] = topic
    else:
        params["country"] = country
    data = await get_json(url, params=params)
    return data.get("articles", []) or []


# ================= ФИЛЬМЫ (TMDb) =================
async def tmdb_search(query: str) -> list[dict]:
    if not config or not config.tmdb_api_key:
        raise RuntimeError(
            "Фильмы требуют TMDB_API_KEY (бесплатно: https://www.themoviedb.org/settings/api)"
        )
    url = "https://api.themoviedb.org/3/search/multi"
    data = await get_json(
        url,
        params={
            "api_key": config.tmdb_api_key,
            "query": query,
            "language": "ru-RU",
            "include_adult": "false",
        },
    )
    return data.get("results", [])[:10]


# ================= IP =================
async def ip_info(ip: str = "") -> dict:
    """ipinfo.io (с/без токена) или ip-api.com (полностью free)."""
    if config and config.ipinfo_token:
        url = f"https://ipinfo.io/{ip}/json" if ip else "https://ipinfo.io/json"
        return await get_json(url, params={"token": config.ipinfo_token})
    # fallback без ключа
    url = f"http://ip-api.com/json/{ip}?lang=ru" if ip else "http://ip-api.com/json/?lang=ru"
    return await get_json(url)


# ================= ШУТКИ / ФАКТЫ / ЦИТАТЫ =================
async def joke_ru() -> str:
    """rzhunemogu.ru — русские анекдоты, без ключа."""
    try:
        text = await get_text("http://rzhunemogu.ru/RandJSON.aspx?CType=1")
        # Формат: {"content":"..."}
        import re
        m = re.search(r'"content"\s*:\s*"(.+?)"\s*\}', text, re.DOTALL)
        if m:
            return m.group(1).replace("\\r\\n", "\n").replace('\\"', '"').strip()
    except Exception:
        pass
    # fallback (английские)
    data = await get_json("https://official-joke-api.appspot.com/random_joke")
    return f"{data['setup']}\n\n— {data['punchline']}"


async def joke_en() -> str:
    data = await get_json(
        "https://v2.jokeapi.dev/joke/Any",
        params={"safe-mode": "true", "type": "single,twopart"},
    )
    if data.get("type") == "single":
        return data.get("joke", "")
    return f"{data.get('setup','')}\n\n— {data.get('delivery','')}"


async def useless_fact() -> str:
    data = await get_json(
        "https://uselessfacts.jsph.pl/api/v2/facts/random?language=en"
    )
    return data.get("text", "")


async def cat_fact() -> str:
    data = await get_json("https://catfact.ninja/fact")
    return data.get("fact", "")


async def number_fact(n: int) -> str:
    return await get_text(f"http://numbersapi.com/{n}/trivia?json=false")


async def quote_random() -> tuple[str, str]:
    """ZenQuotes — бесплатно."""
    try:
        data = await get_json("https://zenquotes.io/api/random")
        if isinstance(data, list) and data:
            return data[0].get("q", ""), data[0].get("a", "")
    except Exception:
        pass
    data = await get_json("https://api.quotable.io/random")
    return data.get("content", ""), data.get("author", "")


# ================= ЖИВОТНЫЕ (картинки) =================
async def random_cat_image() -> str:
    data = await get_json("https://api.thecatapi.com/v1/images/search")
    return data[0]["url"] if data else ""


async def random_dog_image() -> str:
    data = await get_json("https://dog.ceo/api/breeds/image/random")
    return data.get("message", "")


async def random_fox_image() -> str:
    data = await get_json("https://randomfox.ca/floof/")
    return data.get("image", "")


# ================= МЕМ =================
async def random_meme() -> dict:
    data = await get_json("https://meme-api.com/gimme")
    return {"url": data.get("url"), "title": data.get("title"), "src": data.get("subreddit")}


# ================= ГОРОСКОП =================
async def horoscope(sign: str, day: str = "TODAY") -> str:
    """aztro-alternative (Vercel free)."""
    try:
        data = await get_json(
            "https://horoscope-app-api.vercel.app/api/v1/get-horoscope/daily",
            params={"sign": sign, "day": day},
        )
        return data.get("data", {}).get("horoscope_data", "") or "Нет данных."
    except Exception as e:
        raise RuntimeError(f"Не удалось получить гороскоп: {e}")


# ================= ФАЗЫ ЛУНЫ =================
async def moon_phase() -> dict:
    import time as _t
    ts = int(_t.time())
    url = f"https://api.farmsense.net/v1/moonphases/?d={ts}"
    data = await get_json(url)
    if isinstance(data, list) and data:
        return data[0]
    return {}


# ================= GITHUB =================
async def github_user(username: str) -> dict:
    from .http import get_session
    s = await get_session()
    headers = {}
    if config and config.github_token:
        headers["Authorization"] = f"token {config.github_token}"
    async with s.get(f"https://api.github.com/users/{username}", headers=headers) as r:
        if r.status == 404:
            raise RuntimeError(f"Пользователь @{username} не найден на GitHub.")
        r.raise_for_status()
        return await r.json()


# ================= ПРАЗДНИКИ =================
async def holidays_today(country: str = "RU") -> list[dict]:
    from datetime import date
    today = date.today()
    url = f"https://date.nager.at/api/v3/PublicHolidays/{today.year}/{country}"
    data = await get_json(url)
    result = []
    for h in data:
        if h.get("date") == today.isoformat():
            result.append(h)
    return result


# ================= ВИКТОРИНА =================
async def trivia_question() -> dict:
    data = await get_json(
        "https://opentdb.com/api.php",
        params={"amount": 1, "type": "multiple"},
    )
    q = (data.get("results") or [{}])[0]
    if not q:
        return {}
    correct = html.unescape(q["correct_answer"])
    options = [html.unescape(a) for a in q["incorrect_answers"]] + [correct]
    random.shuffle(options)
    return {
        "question": html.unescape(q["question"]),
        "options": options,
        "correct": correct,
        "category": html.unescape(q["category"]),
        "difficulty": q["difficulty"],
    }
