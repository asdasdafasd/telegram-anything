"""Регистрация всех роутеров."""
from aiogram import Router

from . import (
    start,
    ai,
    media,
    utilities,
    info,
    translate,
    entertainment,
    productivity,
    image_tools,
    text_tools,
    social,
    settings,
    favorites,
)


def build_router() -> Router:
    root = Router(name="root")
    # порядок важен: специфичные раньше общего "start"
    for mod in (
        ai,
        media,
        utilities,
        info,
        translate,
        entertainment,
        productivity,
        image_tools,
        text_tools,
        social,
        settings,
        favorites,
        start,  # общий (главное меню, /start, /help)
    ):
        root.include_router(mod.router)
    return root
