"""Конфигурация бота: загрузка переменных окружения."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Config:
    bot_token: str
    openweather_api_key: str
    news_api_key: str
    exchange_api_key: str
    groq_api_key: str
    hf_api_key: str
    tmdb_api_key: str
    github_token: str
    ipinfo_token: str
    default_tz: str
    admin_id: int | None
    db_path: Path
    tmp_dir: Path

    @classmethod
    def load(cls) -> "Config":
        token = os.getenv("BOT_TOKEN", "").strip()
        if not token:
            raise RuntimeError(
                "BOT_TOKEN не задан! Скопируйте .env.example → .env и укажите токен от @BotFather."
            )
        data_dir = BASE_DIR / "data"
        tmp_dir = data_dir / "tmp"
        data_dir.mkdir(exist_ok=True)
        tmp_dir.mkdir(exist_ok=True)
        admin_raw = os.getenv("ADMIN_ID", "").strip()
        return cls(
            bot_token=token,
            openweather_api_key=os.getenv("OPENWEATHER_API_KEY", "").strip(),
            news_api_key=os.getenv("NEWS_API_KEY", "").strip(),
            exchange_api_key=os.getenv("EXCHANGE_API_KEY", "").strip(),
            groq_api_key=os.getenv("GROQ_API_KEY", "").strip(),
            hf_api_key=os.getenv("HF_API_KEY", "").strip(),
            tmdb_api_key=os.getenv("TMDB_API_KEY", "").strip(),
            github_token=os.getenv("GITHUB_TOKEN", "").strip(),
            ipinfo_token=os.getenv("IPINFO_TOKEN", "").strip(),
            default_tz=os.getenv("DEFAULT_TZ", "Europe/Moscow").strip(),
            admin_id=int(admin_raw) if admin_raw.isdigit() else None,
            db_path=data_dir / "bot.db",
            tmp_dir=tmp_dir,
        )

    # ---- удобные проверки наличия ключей ----
    def has(self, name: str) -> bool:
        return bool(getattr(self, name, ""))


config = Config.load() if os.getenv("BOT_TOKEN") else None  # type: ignore[assignment]
