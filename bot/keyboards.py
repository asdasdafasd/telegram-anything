"""Все инлайн-клавиатуры бота. Аккуратная сетка, единый стиль, breadcrumbs."""
from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

BACK = "◀️ Назад"
HOME = "🏠 Главное меню"


def _row_pairs(items: list[tuple[str, str]], per_row: int = 2) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    for text, data in items:
        b.button(text=text, callback_data=data)
    b.adjust(per_row)
    return b.as_markup()


def main_menu() -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    items = [
        ("🤖 AI-помощник", "cat:ai"),
        ("🎬 Медиа & Загрузки", "cat:media"),
        ("🛠 Утилиты", "cat:utils"),
        ("🌍 Инфо & Мир", "cat:info"),
        ("🌐 Переводчик", "cat:tr"),
        ("🎮 Развлечения", "cat:ent"),
        ("📝 Продуктивность", "cat:prod"),
        ("🖼 Работа с фото", "cat:img"),
        ("✍️ Текстовые инструменты", "cat:text"),
        ("👤 Соц. & Профили", "cat:social"),
        ("⭐ Избранное", "cat:fav"),
        ("⚙️ Настройки", "cat:settings"),
        ("❓ Помощь", "cat:help"),
        ("ℹ️ О боте", "cat:about"),
    ]
    for text, data in items:
        b.button(text=text, callback_data=data)
    b.adjust(2, 2, 2, 2, 2, 2, 2)
    return b.as_markup()


def back_home(back_to: str = "home") -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    if back_to != "home":
        b.button(text=BACK, callback_data=back_to)
    b.button(text=HOME, callback_data="home")
    b.adjust(2 if back_to != "home" else 1)
    return b.as_markup()


# ================= AI =================
def kb_ai() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("💬 Чат с AI", "ai:chat"),
            ("🧹 Очистить историю", "ai:clear"),
            ("📝 Написать текст", "ai:write"),
            ("🌟 Идеи / брейншторм", "ai:ideas"),
            ("📚 Пересказ / TL;DR", "ai:summarize"),
            ("🔤 Исправить грамматику", "ai:grammar"),
            ("💻 Помощь с кодом", "ai:code"),
            ("📧 Написать письмо", "ai:email"),
            ("📊 Объяснить простыми словами", "ai:eli5"),
            ("🎭 Ролевой диалог", "ai:roleplay"),
            ("🖼 Сгенерировать картинку", "ai:image"),
            ("🎤 Распознать речь (голос)", "ai:stt"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


# ================= MEDIA =================
def kb_media() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("📹 YouTube → видео", "md:yt_video"),
            ("🎵 YouTube → аудио (mp3)", "md:yt_audio"),
            ("🔍 Поиск YouTube", "md:yt_search"),
            ("🎶 TikTok без вотермарки", "md:tiktok"),
            ("📸 Instagram Reels/Post", "md:instagram"),
            ("🐦 Twitter/X видео", "md:twitter"),
            ("👥 VK видео", "md:vk"),
            ("🎬 Универсальный загрузчик", "md:universal"),
            ("🎧 Извлечь аудио из видео", "md:extract_audio"),
            ("🖼 Скриншот из видео", "md:screenshot"),
            ("🔊 Голосовое → текст", "md:voice2text"),
            ("📝 Текст → голосовое", "md:text2voice"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


# ================= UTILS =================
def kb_utils() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("📱 QR-код (создать)", "u:qr_make"),
            ("📷 QR-код (прочитать)", "u:qr_read"),
            ("📊 Штрих-код", "u:barcode"),
            ("🔗 Сократить ссылку", "u:short"),
            ("🔐 Генератор паролей", "u:password"),
            ("🎲 Случайное число", "u:random"),
            ("🔢 Калькулятор", "u:calc"),
            ("🔄 Конвертер единиц", "u:units"),
            ("🎨 Цвет по HEX", "u:color"),
            ("#️⃣ Хэши (MD5/SHA)", "u:hash"),
            ("🔡 Base64", "u:base64"),
            ("🆔 UUID / GUID", "u:uuid"),
            ("⏱ Timestamp ↔ дата", "u:timestamp"),
            ("📏 Ping / доступность сайта", "u:ping"),
            ("🌐 Whois / DNS", "u:whois"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


def kb_password_length() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("8 символов", "pw:8"),
            ("12 символов", "pw:12"),
            ("16 символов", "pw:16"),
            ("24 символа", "pw:24"),
            ("32 символа", "pw:32"),
            ("64 символа", "pw:64"),
            (BACK, "cat:utils"),
        ],
        per_row=3,
    )


def kb_qr_types() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("📝 Текст / ссылка", "qr:text"),
            ("📧 Email", "qr:email"),
            ("📞 Телефон", "qr:phone"),
            ("📶 Wi-Fi", "qr:wifi"),
            (BACK, "cat:utils"),
        ]
    )


def kb_base64() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("🔒 Закодировать", "b64:enc"),
            ("🔓 Раскодировать", "b64:dec"),
            (BACK, "cat:utils"),
        ]
    )


def kb_hash() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("MD5", "hash:md5"),
            ("SHA-1", "hash:sha1"),
            ("SHA-256", "hash:sha256"),
            ("SHA-512", "hash:sha512"),
            (BACK, "cat:utils"),
        ],
        per_row=2,
    )


# ================= INFO =================
def kb_info() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("🌤 Погода", "i:weather"),
            ("💱 Курсы валют", "i:exchange"),
            ("₿ Крипта (курсы)", "i:crypto"),
            ("📰 Новости", "i:news"),
            ("🎬 Фильм / сериал", "i:movie"),
            ("📚 Книга (поиск)", "i:book"),
            ("🌐 Данные по IP", "i:ip"),
            ("🕵️ Whois домена", "i:domain"),
            ("🌙 Фазы Луны", "i:moon"),
            ("🕐 Время в городе", "i:time"),
            ("📈 Акции (тикер)", "i:stocks"),
            ("📅 Праздники сегодня", "i:holidays"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


# ================= TRANSLATE =================
def kb_translate() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("🌐 Перевести текст", "tr:text"),
            ("📖 Толковый словарь (EN)", "tr:dict"),
            ("🔎 Определить язык", "tr:detect"),
            ("🔊 Текст → речь (TTS)", "tr:tts"),
            ("🎙 Речь → текст", "tr:stt"),
            ("💬 Разговорник", "tr:phrases"),
            ("🅰️ Транслитерация", "tr:translit"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


def kb_translate_lang() -> InlineKeyboardMarkup:
    langs = [
        ("🇷🇺 → 🇬🇧", "trl:ru:en"),
        ("🇬🇧 → 🇷🇺", "trl:en:ru"),
        ("🇷🇺 → 🇩🇪", "trl:ru:de"),
        ("🇷🇺 → 🇫🇷", "trl:ru:fr"),
        ("🇷🇺 → 🇪🇸", "trl:ru:es"),
        ("🇷🇺 → 🇨🇳", "trl:ru:zh-CN"),
        ("🇷🇺 → 🇯🇵", "trl:ru:ja"),
        ("🇷🇺 → 🇰🇷", "trl:ru:ko"),
        ("🇷🇺 → 🇹🇷", "trl:ru:tr"),
        ("🔄 Авто → RU", "trl:auto:ru"),
        (BACK, "cat:tr"),
    ]
    return _row_pairs(langs, per_row=2)


# ================= ENTERTAINMENT =================
def kb_ent() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("😂 Анекдот", "e:joke"),
            ("🧠 Случайный факт", "e:fact"),
            ("💬 Цитата дня", "e:quote"),
            ("🐱 Случайный кот", "e:cat"),
            ("🐶 Случайная собака", "e:dog"),
            ("🦊 Случайная лиса", "e:fox"),
            ("🖼 Мем", "e:meme"),
            ("🔮 Гороскоп", "e:horoscope"),
            ("🎱 Магический шар", "e:8ball"),
            ("🎲 Кинуть кубик", "e:dice"),
            ("🪙 Подбросить монету", "e:coin"),
            ("🎯 Выбрать из вариантов", "e:choose"),
            ("🧩 Викторина", "e:trivia"),
            ("📖 Числовой факт", "e:numfact"),
            ("🎬 Что посмотреть?", "e:whatwatch"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


def kb_horoscope() -> InlineKeyboardMarkup:
    signs = [
        ("♈ Овен", "h:aries"),
        ("♉ Телец", "h:taurus"),
        ("♊ Близнецы", "h:gemini"),
        ("♋ Рак", "h:cancer"),
        ("♌ Лев", "h:leo"),
        ("♍ Дева", "h:virgo"),
        ("♎ Весы", "h:libra"),
        ("♏ Скорпион", "h:scorpio"),
        ("♐ Стрелец", "h:sagittarius"),
        ("♑ Козерог", "h:capricorn"),
        ("♒ Водолей", "h:aquarius"),
        ("♓ Рыбы", "h:pisces"),
        (BACK, "cat:ent"),
    ]
    return _row_pairs(signs, per_row=3)


# ================= PRODUCTIVITY =================
def kb_prod() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("📝 Заметки", "p:notes"),
            ("✅ Задачи (todo)", "p:tasks"),
            ("⏰ Напоминания", "p:rem"),
            ("🍅 Таймер Pomodoro", "p:pomo"),
            ("📅 Сегодня (день)", "p:today"),
            ("📊 Мировое время", "p:worldtime"),
            ("🎂 Возраст по дате", "p:age"),
            ("📆 Дней до даты", "p:until"),
            ("🧮 Считалка калорий", "p:calories"),
            ("💰 Чаевые / раздел счёта", "p:split"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


def kb_notes_menu() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("➕ Новая заметка", "note:new"),
            ("📄 Мои заметки", "note:list"),
            (BACK, "cat:prod"),
        ]
    )


def kb_tasks_menu() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("➕ Новая задача", "task:new"),
            ("📋 Список задач", "task:list"),
            ("🧹 Очистить выполненные", "task:clear"),
            (BACK, "cat:prod"),
        ]
    )


def kb_rem_menu() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("➕ Новое напоминание", "rem:new"),
            ("📋 Мои напоминания", "rem:list"),
            (BACK, "cat:prod"),
        ]
    )


def kb_pomodoro() -> InlineKeyboardMarkup:
    return _row_pairs(
        [
            ("▶️ 25 мин работа", "pomo:25"),
            ("▶️ 50 мин работа", "pomo:50"),
            ("☕ 5 мин перерыв", "pomo:5"),
            ("☕ 15 мин перерыв", "pomo:15"),
            (BACK, "cat:prod"),
        ]
    )


# ================= IMAGE TOOLS =================
def kb_img() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("📐 Изменить размер", "im:resize"),
            ("⚫ Ч/Б фото", "im:bw"),
            ("🟤 Сепия", "im:sepia"),
            ("💫 Размытие", "im:blur"),
            ("🔃 Инверсия цветов", "im:invert"),
            ("⚪ Круглая аватарка", "im:circle"),
            ("🟨 Пикселизация", "im:pixel"),
            ("🗜 Сжать до <1 МБ", "im:compress"),
            ("ℹ️ EXIF / метаданные", "im:meta"),
            ("🖼 Стикер → PNG", "im:sticker"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


# ================= TEXT TOOLS =================
def kb_text() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("📊 Статистика текста", "t:stats"),
            ("🔄 Перевернуть текст", "t:reverse"),
            ("🅰️ Верхний регистр", "t:upper"),
            ("🅰️ Нижний регистр", "t:lower"),
            ("🅰️ Каждое Слово", "t:title"),
            ("🅰️ Как в предложении", "t:sentence"),
            ("🔡 Транслит RU↔EN", "t:translit"),
            ("🔗 Slug (URL-safe)", "t:slug"),
            ("👽 Zalgo-текст", "t:zalgo"),
            ("😀 Emoji-конвертер", "t:emoji"),
            ("📝 Lorem ipsum", "t:lorem"),
            ("🔢 Слов / символов", "t:count"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


# ================= SOCIAL =================
def kb_social() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("🐙 GitHub профиль", "s:github"),
            ("🎮 Steam профиль", "s:steam"),
            ("💬 Мой Telegram ID", "s:myid"),
            ("👤 Инфо о чате", "s:chatinfo"),
            ("🖼 Скачать аватар TG", "s:avatar"),
            ("🎨 Аватар-генератор", "s:avagen"),
            ("🏷 Красивое имя", "s:nick"),
            ("📛 Bio-генератор", "s:bio"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


# ================= SETTINGS =================
def kb_settings() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("🏙 Мой город (погода)", "set:city"),
            ("🕐 Часовой пояс", "set:tz"),
            ("🧹 Очистить историю AI", "set:clearai"),
            ("📊 Моя статистика", "set:stats"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb


def kb_fav() -> InlineKeyboardMarkup:
    kb = _row_pairs(
        [
            ("📝 Заметки", "fav:notes"),
            ("💬 Цитаты", "fav:quotes"),
            ("😂 Шутки", "fav:jokes"),
            ("🌤 Города погоды", "fav:cities"),
        ]
    )
    kb.inline_keyboard.append([InlineKeyboardButton(text=HOME, callback_data="home")])
    return kb
