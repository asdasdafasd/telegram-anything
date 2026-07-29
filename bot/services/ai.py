"""Обёртка над Groq (бесплатный, быстрый LLM) и Hugging Face (генерация изображений)."""
from __future__ import annotations

from typing import Optional

from ..config import config
from .http import get_session, get_bytes

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"
HF_IMG_URL = "https://api-inference.huggingface.co/models/black-forest-labs/FLUX.1-schnell"


class AIError(RuntimeError):
    pass


async def chat_completion(
    messages: list[dict], system: Optional[str] = None, temperature: float = 0.7
) -> str:
    if not config or not config.groq_api_key:
        raise AIError(
            "AI не настроен. Добавьте GROQ_API_KEY в .env "
            "(бесплатно: https://console.groq.com/keys)"
        )
    msgs = []
    if system:
        msgs.append({"role": "system", "content": system})
    msgs.extend(messages)

    payload = {
        "model": GROQ_MODEL,
        "messages": msgs,
        "temperature": temperature,
        "max_tokens": 1500,
    }
    s = await get_session()
    async with s.post(
        GROQ_URL,
        json=payload,
        headers={"Authorization": f"Bearer {config.groq_api_key}"},
    ) as r:
        if r.status != 200:
            text = await r.text()
            raise AIError(f"Groq API error {r.status}: {text[:200]}")
        data = await r.json()
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError) as e:
        raise AIError(f"Некорректный ответ AI: {e}") from e


async def one_shot(prompt: str, system: str = "", temperature: float = 0.7) -> str:
    return await chat_completion([{"role": "user", "content": prompt}], system, temperature)


async def generate_image(prompt: str) -> bytes:
    """FLUX.1-schnell на HuggingFace Inference API — бесплатно (с rate-limit)."""
    if not config or not config.hf_api_key:
        raise AIError(
            "Генерация картинок не настроена. Добавьте HF_API_KEY в .env "
            "(бесплатно: https://huggingface.co/settings/tokens)"
        )
    s = await get_session()
    async with s.post(
        HF_IMG_URL,
        json={"inputs": prompt},
        headers={"Authorization": f"Bearer {config.hf_api_key}"},
    ) as r:
        if r.status == 503:
            raise AIError("Модель загружается на HF, попробуйте через 20-30 сек.")
        if r.status != 200:
            text = await r.text()
            raise AIError(f"HF API error {r.status}: {text[:200]}")
        return await r.read()


async def transcribe_audio(audio_bytes: bytes, filename: str = "audio.ogg") -> str:
    """Транскрипция голосового через Groq Whisper (бесплатно)."""
    if not config or not config.groq_api_key:
        raise AIError("Транскрипция требует GROQ_API_KEY.")
    s = await get_session()
    import aiohttp as _ah
    form = _ah.FormData()
    form.add_field("file", audio_bytes, filename=filename, content_type="audio/ogg")
    form.add_field("model", "whisper-large-v3-turbo")
    async with s.post(
        "https://api.groq.com/openai/v1/audio/transcriptions",
        data=form,
        headers={"Authorization": f"Bearer {config.groq_api_key}"},
    ) as r:
        if r.status != 200:
            text = await r.text()
            raise AIError(f"Whisper error {r.status}: {text[:200]}")
        data = await r.json()
    return data.get("text", "").strip()
