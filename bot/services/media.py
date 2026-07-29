"""Загрузка медиа через yt-dlp (в отдельном executor)."""
from __future__ import annotations

import asyncio
import shutil
import uuid
from pathlib import Path

from ..config import config

MAX_FILE_MB = 45  # Telegram bot limit ~50MB на загрузку


class MediaError(RuntimeError):
    pass


def _ytdlp_opts(out_path: Path, audio_only: bool) -> dict:
    opts = {
        "outtmpl": str(out_path),
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "max_filesize": MAX_FILE_MB * 1024 * 1024,
        "retries": 2,
        "socket_timeout": 20,
    }
    if audio_only:
        opts.update(
            {
                "format": "bestaudio[filesize<45M]/bestaudio",
                "postprocessors": [
                    {"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}
                ],
            }
        )
    else:
        opts.update(
            {
                "format": "best[filesize<45M][ext=mp4]/best[filesize<45M]/best",
                "merge_output_format": "mp4",
            }
        )
    return opts


def _download_sync(url: str, out_dir: Path, audio_only: bool) -> tuple[Path, dict]:
    import yt_dlp
    file_id = uuid.uuid4().hex[:12]
    template = out_dir / f"{file_id}.%(ext)s"
    opts = _ytdlp_opts(template, audio_only)
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        # найдём получившийся файл
        for p in out_dir.glob(f"{file_id}.*"):
            return p, info
    raise MediaError("Не удалось скачать: файл не создан.")


async def download(url: str, audio_only: bool = False) -> tuple[Path, dict]:
    if not config:
        raise MediaError("Конфиг не инициализирован.")
    loop = asyncio.get_running_loop()
    try:
        return await loop.run_in_executor(None, _download_sync, url, config.tmp_dir, audio_only)
    except Exception as e:
        msg = str(e)
        if "max_filesize" in msg.lower() or "File is larger" in msg:
            raise MediaError(f"Файл больше {MAX_FILE_MB} МБ, Telegram не позволит его отправить.")
        raise MediaError(f"Ошибка загрузки: {msg[:200]}")


def _search_sync(query: str, n: int = 5) -> list[dict]:
    import yt_dlp
    opts = {"quiet": True, "no_warnings": True, "extract_flat": True, "skip_download": True}
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(f"ytsearch{n}:{query}", download=False) or {}
    entries = info.get("entries", []) or []
    return [
        {
            "title": e.get("title", ""),
            "url": e.get("url") or f"https://www.youtube.com/watch?v={e.get('id')}",
            "duration": e.get("duration"),
            "uploader": e.get("uploader") or e.get("channel"),
        }
        for e in entries
    ]


async def search_youtube(query: str, n: int = 5) -> list[dict]:
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, _search_sync, query, n)


def cleanup(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except Exception:
        pass


def check_ffmpeg() -> bool:
    return shutil.which("ffmpeg") is not None
