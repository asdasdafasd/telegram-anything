"""FSM-состояния для многошаговых сценариев."""
from aiogram.fsm.state import State, StatesGroup


class AIStates(StatesGroup):
    chatting = State()
    image_prompt = State()


class UtilStates(StatesGroup):
    qr_text = State()
    shorten_url = State()
    hash_text = State()
    base64_encode = State()
    base64_decode = State()
    password_length = State()
    calc_expr = State()
    color_hex = State()
    unit_convert = State()
    barcode_text = State()


class InfoStates(StatesGroup):
    weather_city = State()
    exchange_amount = State()
    crypto_symbol = State()
    ip_query = State()
    news_topic = State()
    domain_whois = State()
    movie_query = State()


class TranslateStates(StatesGroup):
    translate_text = State()
    dictionary_word = State()
    tts_text = State()
    detect_lang = State()


class MediaStates(StatesGroup):
    video_url = State()
    audio_url = State()
    tiktok_url = State()
    instagram_url = State()
    youtube_search = State()


class TextStates(StatesGroup):
    format_text = State()
    translit_text = State()
    stats_text = State()
    reverse_text = State()
    case_text = State()
    lorem_count = State()
    slug_text = State()
    zalgo_text = State()
    emoji_text = State()


class ProdStates(StatesGroup):
    note_body = State()
    note_view = State()
    task_text = State()
    reminder_text = State()
    reminder_time = State()


class EntStates(StatesGroup):
    horoscope_sign = State()
    dice_sides = State()
    choose_options = State()
    trivia_answer = State()
    word_game = State()


class ImgStates(StatesGroup):
    waiting_photo_resize = State()
    waiting_photo_bw = State()
    waiting_photo_blur = State()
    waiting_photo_invert = State()
    waiting_photo_meta = State()
    waiting_photo_circle = State()
    waiting_photo_sepia = State()
    waiting_photo_pixelate = State()
    waiting_photo_compress = State()


class SocialStates(StatesGroup):
    github_user = State()
    telegram_id = State()
    steam_user = State()


class SettingsStates(StatesGroup):
    set_city = State()
    set_tz = State()
