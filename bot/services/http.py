"""Единый asyncio-http клиент с общим ClientSession."""
from __future__ import annotations

import asyncio
from typing import Any, Optional

import aiohttp

_session: Optional[aiohttp.ClientSession] = None
_lock = asyncio.Lock()


async def get_session() -> aiohttp.ClientSession:
    global _session
    async with _lock:
        if _session is None or _session.closed:
            timeout = aiohttp.ClientTimeout(total=30, connect=10)
            _session = aiohttp.ClientSession(
                timeout=timeout,
                headers={"User-Agent": "TelegramAnythingBot/1.0"},
            )
        return _session


async def close_session() -> None:
    global _session
    if _session and not _session.closed:
        await _session.close()
    _session = None


async def get_json(url: str, **kwargs: Any) -> Any:
    s = await get_session()
    async with s.get(url, **kwargs) as r:
        r.raise_for_status()
        return await r.json(content_type=None)


async def get_text(url: str, **kwargs: Any) -> str:
    s = await get_session()
    async with s.get(url, **kwargs) as r:
        r.raise_for_status()
        return await r.text()


async def get_bytes(url: str, **kwargs: Any) -> bytes:
    s = await get_session()
    async with s.get(url, **kwargs) as r:
        r.raise_for_status()
        return await r.read()


async def post_json(url: str, **kwargs: Any) -> Any:
    s = await get_session()
    async with s.post(url, **kwargs) as r:
        r.raise_for_status()
        return await r.json(content_type=None)
