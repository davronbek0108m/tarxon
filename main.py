import os
import re
import json
import gzip
import asyncio
import time
import threading
import math
import random
import hashlib
import hmac
from urllib.parse import parse_qsl
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode, quote
import aiohttp
import firebase_admin
from firebase_admin import credentials, db
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiohttp import web

from tests import TEST_BOOKS

BOT_TOKEN = os.environ.get("BOT_TOKEN")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://tarxon.onrender.com")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "1070302014"))
FIREBASE_URL = os.environ.get("FIREBASE_URL", "").rstrip("/")
FIREBASE_CONFIG = os.environ.get("FIREBASE_CONFIG", "").strip()
CHANNEL_USERNAME = "@tarixonuz"

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN belgilanmagan.")

GUIDES_BASE_URL = "https://raw.githubusercontent.com/davronbek0108m/tarxon/main/guides"

guidePdfs = {
    "6-Qadimgi dunyo tarixi 2022": "6-Qadimgi dunyo tarixi-2022.pdf",
    "7-Jahon tarixi 2022": "7-Jahon tarixi-2022.pdf",
    "7-O'zbekiston tarixi 2022": "7-O'zbekiston tarixi-2022.pdf",
    "8-Jahon tarixi 2024": "8-Jahon tarixi-2024.pdf",
    "8-O'zbekiston tarixi 2023": "8-O'zbekiston tarixi-2023.pdf",
    "9-Jahon tarixi 2024": "9-Jahon tarixi-2024.pdf",
    "9-O'zbekiston tarixi 2024": "9-O‘zbekiston tarixi-2024.pdf",
    "10-Jahon tarixi 2022": "10-Jahon tarixi-2022.pdf",
    "10-O'zbekiston tarixi 2022": "10-O'zbekiston tarixi-2022.pdf",
    "11-Jahon tarixi 2025": "11-Jahon tarixi-2025.pdf",
    "11-O'zbekiston tarixi 2025": "11-O'zbekiston tarixi-2025.pdf",
}

LAST_PAGES_FILE = "last_pages.json"
LAST_BOOKS_FILE = "last_books.json"
USER_STATUS_FILE = "user_status.json"
USERS_FILE = "users.json"
ATTEMPTS_FILE = "attempts.json"
BOOKMARKS_FILE = "bookmarks.json"
WRONG_ANSWERS_FILE = "wrong_answers.json"
DAILY_ANSWERS_FILE = "daily_answers.json"

last_pages = {}
last_books = {}
user_status = {}
users = {}
attempts = {}
bookmarks = {}
wrong_answers = {}
daily_answers = {}  # user_id -> {day_number: {answer, correct, answered_at}}

SUB_DAYS = 365
FREE_BOOK = "6-Qadimgi dunyo tarixi 2022"
UZB_TZ = timezone(timedelta(hours=5))
SRS_INTERVALS = [1, 3, 7, 14, 30, 60]

HISTORY_DATES = {
    "01-14": [{"year": 1992, "text": "O'zbekiston Respublikasida Vatan himoyachilari kuni."}],
    "01-18": [{"year": 1992, "text": "O'zbekiston Respublikasi Birlashgan Millatlar Tashkilotiga a'zo bo'ldi."}],
    "03-08": [{"year": None, "text": "Xalqaro xotin-qizlar kuni."}],
    "03-21": [{"year": None, "text": "Navro'z — bahor va yangilanish bayrami."}],
    "04-09": [{"year": 1336, "text": "Sohibqiron Amir Temur taxminan shu sanada tavallud topgan."}],
    "04-26": [{"year": 1966, "text": "Toshkentda kuchli zilzila sodir bo'ldi."}],
    "05-09": [{"year": 1945, "text": "Ikkinchi jahon urushi yakunlandi."}],
    "06-20": [{"year": 1990, "text": "O'zbekiston SSR o'z suvereniteti to'g'risida deklaratsiya qabul qildi."}],
    "07-02": [{"year": 1992, "text": "O'zbekiston Respublikasi Davlat gerbi tasdiqlandi."}],
    "08-31": [{"year": 1991, "text": "O'zbekiston Respublikasi mustaqilligi e'lon qilindi."}],
    "09-01": [{"year": 1991, "text": "Mustaqillik kuni — O'zbekistonning asosiy milliy bayrami."}],
    "10-01": [{"year": None, "text": "O'qituvchi va murabbiylar kuni."}],
    "11-18": [{"year": 1991, "text": "O'zbekiston Respublikasi Davlat bayrog'i tasdiqlandi."}],
    "12-08": [{"year": 1992, "text": "O'zbekiston Respublikasi Konstitutsiyasi qabul qilindi."}],
    "12-21": [{"year": 1991, "text": "Sovet Ittifoqi tugatildi."}],
    "05-29": [{"year": 1453, "text": "Konstantinopol fath etildi — Usmonlilar imperiyasi davri boshlandi."}],
}

HISTORY_FACTS = [
    "Buyuk Ipak yo'li — qadimgi davrda Yevropa va Osiyoni bog'lagan savdo yo'li.",
    "Samarqand va Buxoro — 2500 yildan ortiq tarixga ega qadimiy shaharlar.",
    "Amir Temur saltanati 1370-1405-yillarda mavjud bo'lgan.",
    "Al-Xorazmiy — algebra fanining asoschilaridan biri.",
    "Ibn Sino (Avitsenna) — mashhur tabib va faylasuf.",
    "Mirzo Ulug'bek — astronom va davlat arbobi.",
    "Registon maydoni — Samarqanddagi mashhur me'moriy ansambl.",
    "Buxoro tarixiy markazi 1993-yilda YuNESKO Jahon merosi ro'yxatiga kiritilgan.",
    "Xiva — Ichan-Qal'a bilan mashhur qadimiy shahar.",
    "Somoniylar davlati 819-999-yillarda hukm surgan.",
    "Qadimgi Baqtriya va So'g'diyona — O'zbekiston hududidagi ilk davlatlar.",
    "Ahmad Farg'oniy — mashhur astronom va matematik.",
    "Abu Rayhon Beruniy — qomusiy olim.",
    "O'zbekiston — Markaziy Osiyodagi eng qadimiy davlatlardan biri.",
    "Temuriylar davri — O'zbekiston tarixining eng yorqin sahifalaridan biri.",
]

HISTORY_QUOTES = [
    "Tarixni bilmagan — kelajakni qura olmaydi.",
    "O'tmishni o'rganish — kelajakni yaratishdir.",
    "Tarix — bu avlodlar xotirasi.",
    "Buyuk xalqning tarixi — buyuk saboqlar to'plami.",
    "Tarixni unutgan xalq — qayta yoziladi.",
    "O'tmish — bugunning kaliti, kelajak — bugunning mevasi.",
]

TIMELINE_DATA = [
    {
        "id": "baqtriya", "period": "Mil.avv. 3000-327", "title": "Baqtriya va So'g'diyona",
        "desc": "O'rta Osiyoning ilk davlatlari. Zardushtiylik vatani. Baqtriya poytaxti — Balx, So'g'diyona — Samarqand.",
        "color": "#8B5CF6", "center": [66.5, 39.5], "scale": 780,
        "countries": ["Uzbekistan", "Tajikistan", "Afghanistan", "Turkmenistan"],
        "markers": [{"name": "Samarqand", "coords": [66.96, 39.65]}, {"name": "Balx", "coords": [66.90, 36.75]}],
    },
    {
        "id": "ahamoniylar", "period": "Mil.avv. 550-330", "title": "Ahamoniylar imperiyasi",
        "desc": "Buyuk Kir tomonidan asos solingan ulkan imperiya. O'rta Osiyo uning tarkibiga kirgan.",
        "color": "#F59E0B", "center": [55.0, 32.0], "scale": 520,
        "countries": ["Iran", "Iraq", "Turkey", "Syria", "Jordan", "Lebanon", "Israel", "Egypt", "Afghanistan", "Pakistan", "Uzbekistan", "Tajikistan", "Turkmenistan", "Armenia", "Azerbaijan", "Georgia"],
        "markers": [{"name": "Persepolis", "coords": [52.89, 29.93]}, {"name": "Samarqand", "coords": [66.96, 39.65]}],
    },
    {
        "id": "iskandar", "period": "Mil.avv. 330-150", "title": "Iskandar Zulqarnayn davri",
        "desc": "Makedoniyalik Iskandar O'rta Osiyoni egalladi. Yunon-Baqtriya davlati tashkil topdi.",
        "color": "#3B82F6", "center": [48.0, 35.0], "scale": 480,
        "countries": ["Greece", "Bulgaria", "Turkey", "Egypt", "Iraq", "Iran", "Afghanistan", "Pakistan", "Uzbekistan", "Tajikistan", "Turkmenistan"],
        "markers": [{"name": "Afina", "coords": [23.72, 37.98]}, {"name": "Maroqanda", "coords": [66.96, 39.65]}],
    },
    {
        "id": "kushon", "period": "I-III asrlar", "title": "Kushon podsholigi",
        "desc": "Buyuk ipak yo'li gullagan davr. Budda dini Markaziy Osiyoga tarqaldi. Poytaxt — Qanishka shahri.",
        "color": "#10B981", "center": [71.0, 33.0], "scale": 620,
        "countries": ["Uzbekistan", "Tajikistan", "Afghanistan", "Pakistan", "India"],
        "markers": [{"name": "Termiz", "coords": [67.28, 37.22]}, {"name": "Peshovar", "coords": [71.52, 34.01]}],
    },
    {
        "id": "turk", "period": "VI-VIII asrlar", "title": "Turk xoqonligi",
        "desc": "G'arbiy Turk xoqonligi davrida savdo va madaniyat rivojlandi. So'g'd savdogarlari mashhur edi.",
        "color": "#EC4899", "center": [82.0, 44.0], "scale": 430,
        "countries": ["Mongolia", "Kazakhstan", "Kyrgyzstan", "Uzbekistan", "Tajikistan", "Turkmenistan", "China"],
        "markers": [{"name": "O'rxun", "coords": [102.8, 47.0]}, {"name": "Suyob", "coords": [75.2, 42.8]}],
    },
    {
        "id": "somoniylar", "period": "819-999", "title": "Somoniylar davlati",
        "desc": "O'rta Osiyo va Eronni birlashtirgan buyuk davlat. Buxoro — ilmiy va madaniy markaz. Al-Xorazmiy, Ibn Sino, Beruniy yashagan.",
        "color": "#E5B84B", "center": [62.0, 35.0], "scale": 580,
        "countries": ["Uzbekistan", "Tajikistan", "Iran", "Afghanistan", "Turkmenistan", "Kyrgyzstan"],
        "markers": [{"name": "Buxoro", "coords": [64.42, 39.77]}, {"name": "Samarqand", "coords": [66.96, 39.65]}],
    },
    {
        "id": "qoraxoniylar", "period": "XI-XII asrlar", "title": "Qoraxoniylar va Saljuqiylar",
        "desc": "Turkiy sulolalar hukm surdi. O'rta Osiyo islom madaniyati markaziga aylandi.",
        "color": "#F97316", "center": [60.0, 37.0], "scale": 520,
        "countries": ["Uzbekistan", "Kyrgyzstan", "Kazakhstan", "Tajikistan", "Turkmenistan", "Iran", "Iraq", "Turkey"],
        "markers": [{"name": "Bolosog'un", "coords": [75.25, 42.75]}, {"name": "Marv", "coords": [62.18, 37.66]}],
    },
    {
        "id": "mongol", "period": "XIII asr", "title": "Mo'g'ul bosqini",
        "desc": "Chingizxon qo'shinlari O'rta Osiyoni egalladi. Shaharlar vayron qilindi. Keyinchalik Chig'atoy ulusi tashkil topdi.",
        "color": "#EF4444", "center": [85.0, 45.0], "scale": 340,
        "countries": ["Mongolia", "China", "Russia", "Kazakhstan", "Uzbekistan", "Kyrgyzstan", "Tajikistan", "Turkmenistan", "Iran", "Iraq", "Afghanistan"],
        "markers": [{"name": "Qoraqurum", "coords": [102.85, 47.20]}, {"name": "Buxoro", "coords": [64.42, 39.77]}],
    },
    {
        "id": "temur", "period": "1370-1405", "title": "Amir Temur saltanati",
        "desc": "Buyuk Sohibqiron imperiyasi — Hindiston, Eron, Kichik Osiyodan Xitoy chegaralarigacha cho'zilgan. Poytaxt — Samarqand.",
        "color": "#E5B84B", "center": [63.0, 34.0], "scale": 470,
        "countries": ["Uzbekistan", "Tajikistan", "Turkmenistan", "Kyrgyzstan", "Kazakhstan", "Afghanistan", "Iran", "Iraq", "Syria", "Turkey", "Azerbaijan", "Armenia", "Georgia", "India", "Pakistan"],
        "markers": [{"name": "Samarqand", "coords": [66.96, 39.65]}, {"name": "Shahrisabz", "coords": [66.83, 39.06]}],
    },
    {
        "id": "temuriylar", "period": "1405-1507", "title": "Temuriylar davri",
        "desc": "Mirzo Ulug'bek — astronom, Husayn Boyqaro — madaniyat homiysi. Hirot va Samarqand — ilm markazlari.",
        "color": "#6366F1", "center": [65.0, 36.5], "scale": 620,
        "countries": ["Uzbekistan", "Tajikistan", "Turkmenistan", "Afghanistan", "Iran"],
        "markers": [{"name": "Samarqand", "coords": [66.96, 39.65]}, {"name": "Hirot", "coords": [62.20, 34.35]}],
    },
    {
        "id": "xonliklar", "period": "1500-1920", "title": "Xiva, Buxoro, Qo'qon xonliklari",
        "desc": "Uch buyuk xonlik mavjud bo'ldi. XIX asrda Rossiya imperiyasi tomonidan bosib olindi.",
        "color": "#22C55E", "center": [65.0, 40.5], "scale": 760,
        "countries": ["Uzbekistan", "Turkmenistan", "Tajikistan", "Kyrgyzstan", "Kazakhstan"],
        "markers": [{"name": "Xiva", "coords": [60.36, 41.38]}, {"name": "Buxoro", "coords": [64.42, 39.77]}, {"name": "Qo'qon", "coords": [70.94, 40.53]}],
    },
    {
        "id": "ssr", "period": "1924-1991", "title": "O'zbekiston SSR",
        "desc": "Sovet davri. 1924-yilda tashkil topdi. 1991-yil mustaqillik e'lon qilindi.",
        "color": "#64748B", "center": [64.5, 41.3], "scale": 880,
        "countries": ["Uzbekistan"],
        "markers": [{"name": "Toshkent", "coords": [69.24, 41.31]}],
    },
    {
        "id": "mustaqil", "period": "1991-hozir", "title": "Mustaqil O'zbekiston",
        "desc": "1991-yil 31-avgust — Mustaqillik e'loni. O'zbekiston BMT, SHHT, MDH a'zosi.",
        "color": "#22C55E", "center": [64.5, 41.3], "scale": 920,
        "countries": ["Uzbekistan"],
        "markers": [{"name": "Toshkent", "coords": [69.24, 41.31]}, {"name": "Samarqand", "coords": [66.96, 39.65]}],
    },
]

if FIREBASE_CONFIG and FIREBASE_URL:
    try:
        cred_dict = json.loads(FIREBASE_CONFIG)
        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_URL})
    except Exception as e:
        print("Firebase init xatosi:", e)

# --- Debounced disk & Firebase writer ---
_dirty_files = {}
_dirty_fb = {}
_flush_lock = threading.Lock()
_flush_timer = None
_http_session: aiohttp.ClientSession | None = None
_pdf_cache = {}          # filename -> (expires_at, bytes)
_sub_cache = {}          # user_id -> (expires_at, bool)

def _flush_worker():
    global _flush_timer
    with _flush_lock:
        _flush_timer = None
        files_to_write = dict(_dirty_files)
        _dirty_files.clear()
        fb_to_write = dict(_dirty_fb)
        _dirty_fb.clear()

    for fn, data in files_to_write.items():
        try:
            tmp = fn + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, fn)
        except Exception:
            pass

    if firebase_admin._apps and fb_to_write:
        for path, data in fb_to_write.items():
            try:
                db.reference(path).set(data)
            except Exception:
                pass

def _schedule_flush(delay=1.2):
    global _flush_timer
    with _flush_lock:
        if _flush_timer is None:
            _flush_timer = threading.Timer(delay, _flush_worker)
            _flush_timer.daemon = True
            _flush_timer.start()

def save_json(fn, data):
    with _flush_lock:
        _dirty_files[fn] = data
    _schedule_flush()

def fb_save(path, data):
    if not firebase_admin._apps:
        return
    try:
        db.reference(path).set(data)
    except Exception:
        pass

def fb_save_async(path, data):
    if not firebase_admin._apps:
        return
    with _flush_lock:
        _dirty_fb[path] = data
    _schedule_flush()

def fb_load(path, default=None):
    if not firebase_admin._apps:
        return default
    try:
        val = db.reference(path).get()
        return val if val is not None else default
    except Exception:
        return default

def save_pages():
    save_json(LAST_PAGES_FILE, last_pages)
    fb_save_async("pages", last_pages)

def save_books():
    save_json(LAST_BOOKS_FILE, last_books)
    fb_save_async("books", last_books)

def save_status():
    save_json(USER_STATUS_FILE, user_status)
    fb_save_async("status", user_status)

def save_users():
    save_json(USERS_FILE, users)
    fb_save_async("users", users)

def save_attempts():
    save_json(ATTEMPTS_FILE, attempts)

def save_user_attempts(uid):
    save_json(ATTEMPTS_FILE, attempts)
    fb_save_async(f"attempts/{uid}", attempts.get(str(uid), {}))
    _leaderboard_cache.clear()

def save_bookmarks():
    save_json(BOOKMARKS_FILE, bookmarks)
    fb_save_async("bookmarks", bookmarks)

def save_wrong():
    save_json(WRONG_ANSWERS_FILE, wrong_answers)
    fb_save_async("wrong_answers", wrong_answers)

def save_daily_answers():
    save_json(DAILY_ANSWERS_FILE, daily_answers)
    fb_save_async("daily_answers", daily_answers)

def _read_state_file(filename):
    try:
        if not os.path.exists(filename):
            return None
        with open(filename, "r", encoding="utf-8") as f:
            return json.load(f) or {}
    except Exception:
        return None

async def load_all_state(load_firebase=True):
    """Load local state first; Firebase loading can be deferred until HTTP is ready."""
    global last_pages, last_books, user_status, users, attempts, bookmarks, wrong_answers, daily_answers
    files = [
        (LAST_PAGES_FILE, "pages"), (LAST_BOOKS_FILE, "books"),
        (USER_STATUS_FILE, "status"), (USERS_FILE, "users"),
        (ATTEMPTS_FILE, "attempts"), (BOOKMARKS_FILE, "bookmarks"),
        (WRONG_ANSWERS_FILE, "wrong_answers"), (DAILY_ANSWERS_FILE, "daily_answers"),
    ]
    targets = {"pages": "last_pages", "books": "last_books", "status": "user_status", "users": "users", "attempts": "attempts", "bookmarks": "bookmarks", "wrong_answers": "wrong_answers", "daily_answers": "daily_answers"}
    local_values = await asyncio.gather(*(asyncio.to_thread(_read_state_file, fn) for fn, _ in files))
    for (_, key), value in zip(files, local_values):
        if isinstance(value, dict):
            globals()[targets[key]] = value
    if load_firebase:
        await load_firebase_state(targets)


async def load_firebase_state(targets=None):
    """Load Firebase data off the event loop so HTTP health checks remain responsive."""
    if not firebase_admin._apps:
        return
    if targets is None:
        targets = {"pages": "last_pages", "books": "last_books", "status": "user_status", "users": "users", "attempts": "attempts", "bookmarks": "bookmarks", "wrong_answers": "wrong_answers", "daily_answers": "daily_answers"}
    keys = ("pages", "books", "status", "users", "attempts", "bookmarks", "wrong_answers", "daily_answers")
    results = await asyncio.gather(*(asyncio.to_thread(fb_load, key, None) for key in keys))
    for key, value in zip(keys, results):
        if isinstance(value, dict) and value:
            globals()[targets[key]] = value

def get_user_status_data(user_id):
    key = str(user_id)
    data = user_status.get(key, {})
    if not isinstance(data, dict): data = {}
    st = data.get("status", "FREE")
    exp = data.get("expires", 0)
    if st == "GOLD":
        now = int(time.time())
        if exp and now >= exp:
            user_status[key] = {"status": "FREE", "expires": 0}
            save_status()
            return {"status": "FREE", "expires": 0, "days_left": 0}
        return {"status": "GOLD", "expires": exp, "days_left": max(0, int((exp - now) / 86400)) if exp else 0}
    return {"status": "FREE", "expires": 0, "days_left": 0}

def set_user_gold(user_id):
    user_status[str(user_id)] = {"status": "GOLD", "expires": int(time.time()) + SUB_DAYS * 86400}
    save_status()

def set_user_free(user_id):
    user_status[str(user_id)] = {"status": "FREE", "expires": 0}
    save_status()

def save_one_user(uid):
    key = str(uid)
    save_json(USERS_FILE, users)
    if firebase_admin._apps:
        user_data = users.get(key)
        if isinstance(user_data, dict):
            fb_save_async(f"users/{key}", user_data)
    _leaderboard_cache.clear()

def register_user(user_id, name, username=None):
    key = str(user_id)
    u = users.get(key, {})
    if not isinstance(u, dict): u = {}
    u["name"] = name or u.get("name", "Foydalanuvchi")
    if username is not None:
        u["username"] = username
    now_ts = int(time.time())
    if "joined" not in u:
        u["joined"] = now_ts
    u["last_seen"] = now_ts

    uzb_now = datetime.now(UZB_TZ)
    today_str = uzb_now.strftime("%Y-%m-%d")
    yesterday_str = (uzb_now - timedelta(days=1)).strftime("%Y-%m-%d")
    last_active = u.get("last_active_date", "")
    streak = int(u.get("streak", 0))
    best = int(u.get("best_streak", 0))

    if last_active == today_str:
        pass
    elif last_active == yesterday_str:
        streak += 1
    else:
        streak = 1
    u["last_active_date"] = today_str
    if streak > best:
        best = streak
    u["streak"] = streak
    u["best_streak"] = best

    users[key] = u
    save_one_user(key)

def is_blocked(user_id):
    u = users.get(str(user_id), {})
    return bool(isinstance(u, dict) and u.get("blocked"))

def set_blocked(user_id, value):
    key = str(user_id)
    u = users.get(key, {})
    if not isinstance(u, dict): u = {}
    u["blocked"] = bool(value)
    users[key] = u
    save_one_user(key)

def attempt_ts(a):
    if not isinstance(a, dict): return 0
    ts = a.get("ts", 0)
    if not isinstance(ts, (int, float)): return 0
    if ts > 10**11: return ts / 1000
    return ts

def user_attempts_count(uid):
    u_att = attempts.get(str(uid), {})
    if not isinstance(u_att, dict): return 0
    total = 0
    for key, lst in u_att.items():
        if isinstance(lst, list): total += len(lst)
    return total

def q_hash(book, topic_idx, q_idx, q_text):
    s = f"{book}|{topic_idx}|{q_idx}|{q_text}"
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:16]

def verify_telegram_webapp_init_data(init_data: str, max_age: int = 86400):
    """Telegram WebApp initData HMAC tekshiruvi; token hech qachon klientga berilmaydi."""
    if not init_data or not BOT_TOKEN:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = pairs.pop("hash", "")
        if not received_hash:
            return None
        check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        expected = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, received_hash):
            return None
        auth_date = int(pairs.get("auth_date", "0"))
        if not auth_date or abs(int(time.time()) - auth_date) > max_age:
            return None
        user = json.loads(pairs.get("user", "{}"))
        return str(user.get("id")) if user.get("id") else None
    except Exception:
        return None


@web.middleware
async def telegram_auth_middleware(request, handler):
    verified_uid = None
    if request.path in ("/", "/health", "/geojson/countries-110m.json") or request.path.startswith("/pdf/"):
        return await handler(request)
    if os.environ.get("REQUIRE_TG_AUTH", "1").lower() not in ("0", "false", "no"):
        verified_uid = verify_telegram_webapp_init_data(request.headers.get("X-Telegram-Init-Data", ""))
        if not verified_uid:
            return web.json_response({"ok": False, "error": "Telegram sessiyasi tasdiqlanmadi. Bot ichidan qayta oching."}, status=401)
        requested_uid = request.query.get("user_id")
        if request.can_read_body and request.content_type == "application/json":
            try:
                payload = await request.json()
                requested_uid = payload.get("user_id", requested_uid) if isinstance(payload, dict) else requested_uid
            except Exception:
                pass
        if requested_uid and str(requested_uid) not in ("0", verified_uid):
            return web.json_response({"ok": False, "error": "Foydalanuvchi identifikatori mos emas."}, status=403)
        request["verified_telegram_uid"] = verified_uid
    return await handler(request)

HTML_PAGE_TEMPLATE = r'''<!DOCTYPE html>
<html lang="uz"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no">
<title>TARIXON</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script defer src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
<script>window.addEventListener('DOMContentLoaded',function(){if(window.pdfjsLib){pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';}});</script>
<script defer src="https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js"></script>
<script defer src="https://cdn.jsdelivr.net/npm/topojson-client@3/dist/topojson-client.min.js"></script>
<style>
:root{--bg-dark:#0B0F19;--bg-card:#131A2A;--bg-card-light:#1B2338;--gold:#E5B84B;--text-white:#fff;--text-gray:#8A94A6;--history-gradient:linear-gradient(135deg,#1A2332 0%,#2A3448 100%);--green:#22C55E;--red:#EF4444;--purple:#6366F1;}
*{margin:0;padding:0;box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;-webkit-tap-highlight-color:transparent;user-select:none;-webkit-touch-callout:none;}
body{background:var(--bg-dark);color:var(--text-white);padding:20px 18px 100px;min-height:100vh;}
.page{display:none}.page.active{display:block}
.header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:20px}
.header-left .brand{color:var(--gold);font-size:13px;font-weight:600;margin-bottom:8px}
.header-left h1{font-size:26px;line-height:1.2}
.avatar{width:50px;height:50px;border-radius:50%;border:2px solid var(--gold);background:#1B2338;display:flex;align-items:center;justify-content:center;font-size:22px}
.section-title{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}.section-title h2{font-size:20px}
.active-course-card{background:var(--history-gradient);border-radius:24px;padding:20px;margin-bottom:25px;border:1px solid rgba(229,184,75,.15)}
.history-visual{height:150px;display:flex;align-items:center;justify-content:center;margin-bottom:8px;border-radius:16px;overflow:hidden;background:#0E1320}
.history-visual svg{width:220px;height:140px}
.course-info h3{font-size:20px;margin-bottom:4px}.course-info p{color:var(--text-gray);font-size:13px}
.btn-continue{background:var(--gold);color:#0B0F19;border:none;padding:12px 20px;border-radius:14px;font-weight:700;margin-top:10px;cursor:pointer}
.profile-hero{background:var(--history-gradient);border-radius:24px;padding:25px;text-align:center;margin-bottom:20px}
.avatar-big{width:80px;height:80px;border-radius:50%;background:var(--bg-card-light);margin:0 auto 12px;display:flex;align-items:center;justify-content:center;font-size:36px;border:3px solid var(--gold)}
.profile-hero p{color:var(--text-gray);font-size:13px;margin-top:4px}
.bottom-nav{position:fixed;bottom:0;left:0;right:0;background:#0E1320;display:flex;justify-content:space-around;padding:8px 6px 18px;border-top:1px solid #1B2338;z-index:100}
.nav-item{display:flex;flex-direction:column;align-items:center;gap:4px;color:var(--text-gray);font-size:10px;cursor:pointer;padding:6px 12px;border-radius:12px;flex:1}
.nav-item.active{color:var(--gold);background:#1B2338}.nav-icon{font-size:20px}
.folder-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:15px}
.folder-card{background:#102A1A;border:1px solid #1F4A2D;border-radius:12px;padding:14px 12px;color:#D6F5DF;display:flex;align-items:center;gap:8px;cursor:pointer;position:relative}
.f-icon{font-size:20px}.f-name{font-size:13px;font-weight:600;line-height:1.3}
#tests-grid{grid-template-columns:1fr 1fr;gap:10px}
#tests-grid .folder-card{padding:12px 10px;gap:8px;align-items:center}
#tests-grid .f-name{white-space:normal;overflow:hidden;text-overflow:ellipsis;flex:1;min-width:0;font-size:12px;line-height:1.25;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow-wrap:anywhere;}
.folder-card.locked{background:#1A1A1A;border:1px solid #2A2A2A;color:#666;opacity:.75}
.folder-card.locked .f-name{color:#888}
.folder-card.locked .lock-ic{position:absolute;right:8px;top:8px;font-size:14px}
.topic-item{background:var(--bg-card);border-radius:14px;padding:14px;margin-bottom:10px;cursor:pointer;border:1px solid #1B2338;display:flex;flex-direction:column}
.topic-top{display:flex;align-items:center;gap:12px}
.topic-icon{font-size:20px}.topic-name{font-size:14px;font-weight:600}.topic-count{font-size:11px;color:var(--text-gray)}
.back-btn{background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35);padding:8px 16px;border-radius:12px;font-size:13px;font-weight:700;cursor:pointer;display:inline-block}
.test-topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}
.test-finish{background:var(--green);color:#fff;border:none;padding:8px 16px;border-radius:12px;font-weight:700;cursor:pointer}
.test-progress-bar{height:4px;background:#1B2338;border-radius:4px;margin-bottom:18px;overflow:hidden}
.test-progress-fill{height:100%;background:var(--gold);width:0%;transition:.3s}
.test-question-meta{display:flex;justify-content:space-between;margin-bottom:14px;font-size:13px;color:var(--text-gray)}
.test-question-text{font-size:17px;line-height:1.5;margin-bottom:20px}
.opt-btn{display:flex;align-items:center;gap:14px;width:100%;background:#131A2A;border:1px solid #2A3448;border-radius:16px;padding:14px;margin-bottom:12px;cursor:pointer;text-align:left;color:#fff}
.opt-btn.selected{border-color:var(--gold);background:#1E2A1E}
.opt-letter{width:34px;height:34px;border-radius:10px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--text-gray)}
.opt-btn.selected .opt-letter{background:var(--gold);color:#0B0F19}
.test-nav-row{display:flex;gap:10px;margin-top:20px}
.btn-nav{flex:1;padding:14px;border-radius:14px;border:none;font-weight:700;cursor:pointer}
.btn-prev{background:#1B2338;color:#fff}.btn-next{background:var(--purple);color:#fff}
.test-intro{background:var(--bg-card);border-radius:20px;padding:24px;text-align:center}
.test-intro h2{font-size:20px;margin-bottom:8px}.meta{color:var(--text-gray);font-size:13px;margin-bottom:16px}
.action-row{display:flex;gap:10px}
.btn-outline,.btn-start{flex:1;padding:14px;border-radius:14px;font-weight:700;cursor:pointer}
.btn-outline{background:transparent;border:1px solid #2A3448;color:#fff}.btn-start{background:var(--gold);color:#0B0F19;border:none}
.result-wrap{display:flex;flex-direction:column;align-items:center;padding:20px 0}
.result-circle{position:relative;width:160px;height:160px;margin-bottom:18px}
.result-circle svg{transform:rotate(-90deg)}
.result-circle .bg{fill:none;stroke:#1B2338;stroke-width:12}.result-circle .fill{fill:none;stroke:var(--gold);stroke-width:12;stroke-linecap:round}
.result-pct{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:34px;font-weight:800}
.result-title{font-size:22px;margin-bottom:6px;text-align:center}.result-sub{color:var(--text-gray);font-size:14px;margin-bottom:20px;text-align:center}
.result-stats{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;width:100%;margin-bottom:20px}
.res-box{background:var(--bg-card);border-radius:14px;padding:14px;text-align:center}.res-box .num{font-size:22px;font-weight:800}.res-box .lbl{font-size:12px;color:var(--text-gray);margin-top:4px}
.btn-retry{width:100%;background:var(--gold);color:#0B0F19;border:none;padding:15px;border-radius:16px;font-weight:700;cursor:pointer}
.attempt-item,.review-card{background:var(--bg-card);border-radius:16px;padding:16px;margin-bottom:12px;border:1px solid #1B2338}
.attempt-top{display:flex;justify-content:space-between;margin-bottom:8px}
.attempt-badge{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700}
.attempt-badge.low{color:var(--red)}.attempt-badge.mid{color:var(--gold)}.attempt-badge.high{color:var(--green)}
.attempt-name{font-size:15px;font-weight:700}.attempt-meta{color:var(--text-gray);font-size:12px;margin-top:4px}
.review-q-num{display:flex;justify-content:space-between;margin-bottom:10px;font-size:13px;color:var(--text-gray)}
.review-status{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700}
.review-status.wrong{color:var(--red)}.review-status.correct{color:var(--green)}.review-status.unanswered{color:var(--gold)}
.review-q-text{font-size:15px;line-height:1.5;margin-bottom:14px}
.review-opt{display:flex;align-items:center;gap:12px;padding:12px;border-radius:12px;border:1px solid #2A3448;margin-bottom:10px;font-size:14px}
.review-opt.correct{border-color:var(--green);background:rgba(34,197,94,.12)}
.review-opt.wrong{border-color:var(--red);background:rgba(239,68,68,.12)}
.letter{width:28px;height:28px;border-radius:8px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700}
.review-explain{background:#1B2338;border-radius:12px;padding:12px;font-size:13px;color:var(--text-gray);line-height:1.5;margin-top:10px}.review-explain b{color:var(--gold)}
.average-box{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:14px;margin-bottom:16px}
.average-left{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px}
.average-label{font-size:13px;color:var(--text-gray);font-weight:600}.average-value{font-size:20px;font-weight:800;color:var(--gold)}
.average-bar{height:8px;background:#1B2338;border-radius:999px;overflow:hidden}
.average-bar-fill{height:100%;width:0%;background:var(--gold);border-radius:999px;transition:width .4s ease}
.f-ring{position:relative;width:44px;height:44px;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.f-ring-txt{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:10px;font-weight:800;color:#fff}
.topic-progress{margin-top:10px;display:flex;flex-direction:column;gap:5px}
.topic-progress-top{display:flex;justify-content:space-between;align-items:center}
.topic-progress-pct{font-size:11px;font-weight:800;color:var(--gold)}
.topic-progress-bar{width:100%;height:6px;background:#1B2338;border-radius:999px;overflow:hidden}
.topic-progress-fill{height:100%;width:0%;background:var(--gold);border-radius:999px}
#page-pdf.active{padding:0}
#pdf-container{position:relative;touch-action:pan-x pan-y;-webkit-overflow-scrolling:touch;overflow:auto;background:#131A2A}
#pdf-pages-wrap{display:flex;flex-direction:column;align-items:center;width:max-content;min-width:100%;padding:10px 0;margin:0 auto}
.pdf-canvas-el{display:block;margin:0 auto 12px;background:#fff;transform-origin:top left}
body.pdf-fullscreen{padding:0!important;overflow:hidden}
body.pdf-fullscreen .bottom-nav{transform:translateY(120%);opacity:0;pointer-events:none}
body.pdf-fullscreen #pdf-container{position:fixed;top:0;left:0;right:0;bottom:0;height:100vh!important;border-radius:0!important;padding:0!important;z-index:10}
.zoom-info{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:rgba(11,15,25,.85);color:var(--gold);padding:6px 14px;border-radius:12px;font-size:13px;z-index:30;display:none}
#pdf-topbar .topbar-right{display:flex;align-items:center;gap:6px}
.mode-btn{background:var(--bg-card-light);color:var(--text-white);border:1px solid #2A3448;width:36px;height:36px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:17px;cursor:pointer}
.mode-btn.active{background:var(--gold);color:#0B0F19;border-color:var(--gold)}
body.pdf-night .pdf-canvas-el{filter:invert(1) hue-rotate(180deg) contrast(.95);background:#111}
body.pdf-night #pdf-container,body.pdf-night #pdf-pages-wrap{background:#000}
.confirm-overlay{position:fixed;top:0;left:0;right:0;bottom:0;background:rgba(0,0,0,.65);display:none;align-items:center;justify-content:center;z-index:200;padding:20px}
.confirm-overlay.show{display:flex}
.confirm-box{background:#131A2A;border:1px solid #1F2A3D;border-radius:20px;padding:24px 20px;width:100%;max-width:340px;text-align:center}
.confirm-title{font-size:18px;font-weight:800;margin-bottom:8px}.confirm-sub{font-size:13px;color:var(--text-gray);margin-bottom:20px}
.confirm-actions{display:flex;gap:12px}
.confirm-no{flex:1;background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.4);border-radius:14px;padding:14px;font-weight:700;cursor:pointer}
.confirm-yes{flex:1;background:var(--green);color:#fff;border:none;border-radius:14px;padding:14px;font-weight:700;cursor:pointer}
.status-pill{display:inline-flex;align-items:center;gap:8px;padding:10px 18px;border-radius:999px;font-size:14px;font-weight:800;margin:6px auto 0}
.status-pill.gold{background:rgba(229,184,75,.18);color:var(--gold);border:1px solid rgba(229,184,75,.45)}
.status-pill.free{background:rgba(138,148,166,.15);color:var(--text-gray);border:1px solid rgba(138,148,166,.35)}
.sub-info{margin-top:10px;font-size:13px;font-weight:700;display:inline-flex;align-items:center;gap:6px;padding:6px 14px;border-radius:999px}
.sub-info.green{background:rgba(34,197,94,.15);color:#22C55E;border:1px solid rgba(34,197,94,.35)}
.sub-info.gold{background:rgba(229,184,75,.15);color:#E5B84B;border:1px solid rgba(229,184,75,.35)}
.sub-info.red{background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35)}
.expire-banner{display:none;background:rgba(239,68,68,.15);border:1px solid rgba(239,68,68,.45);color:#EF4444;border-radius:16px;padding:14px 16px;margin-bottom:16px;font-size:13px;font-weight:700;align-items:center;gap:10px}
.expire-banner.show{display:flex}
.buy-card{background:linear-gradient(180deg,#1A2332 0%,#131A2A 100%);border:1px solid #1F2A3D;border-radius:22px;padding:20px;margin-bottom:18px}
.buy-title{font-size:15px;color:var(--text-gray);font-weight:600;margin-bottom:14px}
.bank-card{background:linear-gradient(135deg,#0E2A47 0%,#0A1F36 100%);border-radius:18px;padding:20px;position:relative;overflow:hidden;border:1px solid rgba(255,255,255,.08)}
.bank-chip{width:42px;height:32px;border-radius:8px;background:linear-gradient(135deg,#F5D061,#C99B2E);margin-bottom:18px}
.bank-number{font-size:18px;font-weight:800;letter-spacing:1px;color:#fff;margin-bottom:10px;display:flex;align-items:center;gap:8px;white-space:nowrap}
.bank-owner{font-size:14px;color:rgba(255,255,255,.75);font-weight:600}
.copy-btn{background:rgba(255,255,255,.12);border:none;color:#fff;width:30px;height:30px;border-radius:8px;display:inline-flex;align-items:center;justify-content:center;font-size:14px;cursor:pointer;flex-shrink:0}
.receipt-card{background:#fff;border-radius:20px;padding:20px;color:#1F2937;margin-bottom:18px}
.receipt-row{display:flex;align-items:center;gap:12px;margin-bottom:14px}
.receipt-icon{width:44px;height:44px;border-radius:12px;background:#E8F0FE;display:flex;align-items:center;justify-content:center;font-size:20px;color:#1A73E8;flex-shrink:0}
.receipt-text{font-size:14px;line-height:1.45;color:#374151}.receipt-text a{color:#1A73E8;font-weight:700;text-decoration:underline}
.btn-receipt{width:100%;background:#1FA463;color:#fff;border:none;border-radius:14px;padding:14px;font-size:15px;font-weight:700;display:flex;align-items:center;justify-content:center;gap:8px;cursor:pointer}
.profile-menu-card{background:#131A2A;border:1px solid #1F2A3D;border-radius:18px;padding:16px;display:flex;align-items:center;gap:14px;margin-bottom:12px;cursor:pointer}
.profile-menu-icon{width:50px;height:50px;border-radius:14px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-size:22px;flex-shrink:0}
.profile-menu-text h4{font-size:16px;font-weight:700;margin-bottom:3px}.profile-menu-text p{font-size:12px;color:var(--text-gray)}
.price-card{background:linear-gradient(135deg,#2A2208 0%,#1A1405 100%);border:1px solid rgba(229,184,75,.45);border-radius:22px;padding:22px 20px;margin-bottom:18px;text-align:center}
.price-label{font-size:13px;color:var(--gold);font-weight:700;letter-spacing:1px;text-transform:uppercase;margin-bottom:8px}
.price-value{font-size:38px;font-weight:900;color:var(--gold);letter-spacing:-1px;line-height:1.1;margin-bottom:6px}
.price-value small{font-size:16px;font-weight:700}.price-desc{font-size:12px;color:var(--text-gray)}
.copy-toast{position:fixed;top:25px;left:50%;transform:translateX(-50%) translateY(-20px);background:rgba(34,197,94,.95);color:#fff;padding:10px 20px;border-radius:999px;font-size:14px;font-weight:700;box-shadow:0 6px 20px rgba(0,0,0,.35);opacity:0;pointer-events:none;transition:all .25s ease;z-index:9999;white-space:nowrap;text-align:center;max-width:90vw;}
.copy-toast.show{opacity:1;transform:translateX(-50%) translateY(0)}
.tip-item{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:16px;margin-bottom:12px;display:flex;gap:14px;align-items:flex-start}
.tip-icon{font-size:26px;flex-shrink:0;line-height:1}
.tip-text h4{font-size:15px;font-weight:700;margin-bottom:5px;color:#fff}
.tip-text p{font-size:13px;color:var(--text-gray);line-height:1.45}
.history-date-card{background:linear-gradient(135deg,#1E2A3D 0%,#131A2A 100%);border:1px solid rgba(229,184,75,.25);border-radius:20px;padding:16px 18px;margin-bottom:20px}
.history-date-head{display:flex;align-items:center;gap:8px;margin-bottom:10px}
.hdc-icon{font-size:18px}
.hdc-title{font-size:12px;font-weight:800;color:var(--gold);text-transform:uppercase;letter-spacing:.5px}
.hdc-date{margin-left:auto;font-size:11px;color:var(--text-gray);font-weight:700}
.hdc-event{display:flex;gap:10px;margin-bottom:8px;font-size:13px;line-height:1.45;color:#fff}
.hdc-event:last-child{margin-bottom:0}
.hdc-event .year{color:var(--gold);font-weight:800;min-width:42px;flex-shrink:0}
.hdc-quote{font-size:13px;color:var(--text-gray);font-style:italic;line-height:1.5;margin-top:6px}
.hdc-fact{font-size:13px;color:#D6F5DF;line-height:1.5;margin-bottom:6px}
.streak-pill{display:inline-flex;align-items:center;gap:6px;padding:8px 16px;border-radius:999px;background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35);font-size:13px;font-weight:800;margin-top:8px}
.leaderboard-card{background:linear-gradient(135deg,#2A2208 0%,#1A1405 100%);border:1px solid rgba(229,184,75,.45);border-radius:20px;padding:16px 18px;display:flex;align-items:center;gap:14px;cursor:pointer;margin-bottom:20px}
.lb-icon{font-size:28px}.lb-text{flex:1}.lb-text h4{font-size:16px;font-weight:800;color:var(--gold);margin-bottom:2px}.lb-text p{font-size:12px;color:var(--text-gray)}.lb-arrow{font-size:20px;color:var(--gold)}
.lb-item{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:14px 16px;display:flex;align-items:center;gap:14px;margin-bottom:10px}
.lb-item.me{background:linear-gradient(135deg,#2A2208 0%,#1A1405 100%);border-color:rgba(229,184,75,.5)}
.lb-rank{font-size:20px;font-weight:800;min-width:32px;text-align:center;color:var(--gold)}
.lb-info{flex:1;min-width:0}.lb-name{font-size:15px;font-weight:700;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lb-you{font-size:11px;color:var(--gold);font-weight:600}.lb-stats{font-size:11px;color:var(--text-gray);margin-top:2px}.lb-avg{font-size:18px;font-weight:800;color:var(--gold)}
.search-bar{display:flex;align-items:center;background:#131A2A;border:1px solid #1F2A3D;border-radius:16px;padding:4px 4px 4px 14px;margin-bottom:20px;gap:8px}
.search-bar input{flex:1;background:transparent;border:none;color:#fff;font-size:15px;padding:10px 0;outline:none}
.search-bar input::placeholder{color:#5A6478}
.search-icon{font-size:16px;color:var(--text-gray)}
.search-clear{background:rgba(239,68,68,.15);color:#EF4444;border:none;width:36px;height:36px;border-radius:10px;font-size:14px;cursor:pointer;display:none}
.search-clear.show{display:flex;align-items:center;justify-content:center}
.search-section-title{font-size:13px;color:var(--gold);font-weight:800;text-transform:uppercase;letter-spacing:.5px;margin:18px 0 10px}
.search-item{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:14px;padding:14px;margin-bottom:10px;cursor:pointer;display:flex;gap:12px;align-items:center}
.search-item:hover{border-color:rgba(229,184,75,.4)}
.search-item-icon{font-size:22px;flex-shrink:0}
.search-item-info{flex:1;min-width:0}
.search-item-title{font-size:14px;font-weight:700;color:#fff;margin-bottom:3px;overflow:hidden;text-overflow:ellipsis}
.search-item-sub{font-size:12px;color:var(--text-gray)}
.search-empty{text-align:center;padding:40px 20px;color:var(--text-gray);font-size:14px}
.bm-btn{background:transparent;border:none;color:var(--text-gray);font-size:20px;cursor:pointer;padding:4px;flex-shrink:0;transition:transform .15s}
.bm-btn.saved{color:#EF4444}
.bm-btn:active{transform:scale(1.2)}
.topic-top .bm-btn{margin-left:auto}
.stats-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:18px}
.stat-box{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:18px;text-align:center}
.stat-box .val{font-size:26px;font-weight:900;color:var(--gold);line-height:1}
.stat-box .lbl{font-size:12px;color:var(--text-gray);margin-top:6px;font-weight:600}
.stat-box.green .val{color:#22C55E}
.stat-box.red .val{color:#EF4444}
.chart-wrap{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:16px;margin-bottom:18px}
.chart-title{font-size:13px;font-weight:700;color:var(--text-gray);margin-bottom:14px;text-transform:uppercase;letter-spacing:.5px}
.chart-svg{width:100%;height:140px}
.book-stat-row{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:14px;padding:14px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center}
.book-stat-name{font-size:14px;font-weight:700;flex:1;margin-right:10px}
.book-stat-pct{font-size:18px;font-weight:800;color:var(--gold)}
.strong-weak{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:18px}
.sw-box{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:14px;padding:14px;text-align:center}
.sw-box.strong{border-color:rgba(34,197,94,.4)}
.sw-box.weak{border-color:rgba(239,68,68,.4)}
.sw-icon{font-size:24px;margin-bottom:6px}
.sw-label{font-size:11px;color:var(--text-gray);font-weight:700;text-transform:uppercase;letter-spacing:.5px;margin-bottom:6px}
.sw-name{font-size:13px;font-weight:700;color:#fff;line-height:1.3;margin-bottom:4px}
.sw-pct{font-size:15px;font-weight:800;color:var(--gold)}
.wrong-card{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:14px;padding:16px;margin-bottom:12px}
.wrong-card.due{border-color:rgba(229,184,75,.5);background:linear-gradient(135deg,#1E2A3D 0%,#131A2A 100%)}
.wrong-top{display:flex;justify-content:space-between;margin-bottom:8px;align-items:center}
.wrong-status{padding:4px 10px;border-radius:8px;font-size:11px;font-weight:700}
.wrong-status.due{background:rgba(229,184,75,.2);color:var(--gold)}
.wrong-status.wait{background:rgba(138,148,166,.15);color:var(--text-gray)}
.wrong-q{font-size:14px;font-weight:600;color:#fff;line-height:1.45;margin-bottom:6px}
.wrong-meta{font-size:12px;color:var(--text-gray)}
.wrong-btn{width:100%;background:var(--gold);color:#0B0F19;border:none;padding:15px;border-radius:14px;font-weight:700;font-size:15px;cursor:pointer;margin-bottom:16px}
.wrong-btn:disabled{background:#2A3448;color:#5A6478;cursor:not-allowed}
.timeline-wrap{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:20px;padding:16px;margin-bottom:18px}
.timeline-map-wrap{position:relative;background:#091120;border:1px solid #1E2C44;border-radius:16px;margin-bottom:14px;overflow:hidden;height:300px}
.timeline-svg{width:100%;height:100%;display:block;touch-action:none}
.map-controls{position:absolute;top:10px;right:10px;display:flex;flex-direction:column;gap:6px;z-index:5}
.map-btn{width:34px;height:34px;border-radius:10px;background:rgba(19,26,42,.92);color:#fff;border:1px solid #2C3B56;font-size:16px;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center}
.map-status{position:absolute;left:10px;bottom:10px;background:rgba(11,15,25,.85);border:1px solid rgba(229,184,75,.3);color:#D6F5DF;padding:5px 10px;border-radius:10px;font-size:11px;z-index:5;max-width:78%}
.map-country{fill:#192438;stroke:#334563;stroke-width:.6;transition:fill .35s ease;cursor:pointer}
.map-country.active-territory{stroke:#fff;stroke-width:.9}
.map-graticule{fill:none;stroke:rgba(138,148,166,.12);stroke-width:.5}
.map-marker-dot{stroke:#0B0F19;stroke-width:1.4}
.map-marker-lbl{fill:#fff;font-size:10px;font-weight:700;paint-order:stroke;stroke:#0B0F19;stroke-width:3px}
.map-country-lbl{fill:rgba(255,255,255,.88);font-size:7.5px;font-weight:600;text-anchor:middle;pointer-events:none;paint-order:stroke;stroke:#091120;stroke-width:2.2px}
.timeline-slider-wrap{margin-bottom:16px}
.timeline-slider{-webkit-appearance:none;appearance:none;width:100%;height:8px;border-radius:8px;background:#1B2338;outline:none}
.timeline-slider::-webkit-slider-thumb{-webkit-appearance:none;appearance:none;width:24px;height:24px;border-radius:50%;background:var(--gold);cursor:pointer;box-shadow:0 2px 8px rgba(229,184,75,.5)}
.timeline-slider::-moz-range-thumb{width:24px;height:24px;border-radius:50%;background:var(--gold);cursor:pointer;border:none}
.timeline-info{background:linear-gradient(135deg,#1E2A3D 0%,#131A2A 100%);border:1px solid rgba(229,184,75,.25);border-radius:16px;padding:18px}
.tl-period{font-size:12px;font-weight:800;color:var(--gold);text-transform:uppercase;letter-spacing:.5px;margin-bottom:6px}
.tl-title{font-size:19px;font-weight:800;color:#fff;margin-bottom:10px;line-height:1.25}
.tl-desc{font-size:14px;color:var(--text-gray);line-height:1.55}
.tl-countries{margin-top:10px;font-size:12px;color:#D6F5DF}
.timeline-dots{display:flex;justify-content:space-between;margin-top:14px;padding:0 4px}
.tl-dot{width:8px;height:8px;border-radius:50%;background:#2A3448;transition:all .2s;cursor:pointer}
.tl-dot.active{background:var(--gold);transform:scale(1.4)}
.home-shortcuts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:0 0 20px}
.home-shortcut{min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:14px 4px;border:1px solid rgba(229,184,75,.22);border-radius:16px;background:var(--bg-card);color:var(--text-white);font-size:11px;font-weight:700;line-height:1.3;text-align:center;cursor:pointer}
.home-shortcut span:first-child{font-size:25px}.home-shortcut span:last-child{overflow-wrap:anywhere}
.map-status:empty{display:none}
.daily-plan-task{display:flex;align-items:flex-start;gap:9px;padding:8px 0;border-bottom:1px solid rgba(138,148,166,.14);font-size:13px;line-height:1.4}.daily-plan-task:last-child{border-bottom:0}.plan-tag{font-size:10px;font-weight:800;color:#E5B84B;background:rgba(229,184,75,.12);padding:3px 7px;border-radius:8px;white-space:nowrap}.collection-head{margin:16px 0 8px;color:#E5B84B;font-size:12px;font-weight:800;text-transform:uppercase;letter-spacing:.4px}.admin-metric{background:#131A2A;border:1px solid #26334A;border-radius:14px;padding:14px;margin:7px 0}.admin-metric b{color:#E5B84B;font-size:20px}.premium-card{border:1px solid rgba(229,184,75,.28);box-shadow:0 8px 28px rgba(0,0,0,.16);transition:transform .18s,border-color .18s}.premium-card:active{transform:scale(.985)}
</style></head><body>

<div id="page-home" class="page active">
<div class="header"><div class="header-left"><div class="brand">TARIXON · Buyuk o‘tmish, yorqin kelajak!</div><h1>Xush kelibsiz,<br><span id="username">Foydalanuvchi</span></h1></div><div class="avatar">🏛️</div></div>

<div class="search-bar">
<span class="search-icon">🔍</span>
<input type="text" id="home-search-input" placeholder="Mavzu, savol yoki kalit so'z..." autocomplete="off">
<button class="search-clear" id="home-search-clear" onclick="clearSearch()">✕</button>
</div>

<div id="expire-banner" class="expire-banner"><span>⚠️</span><span id="expire-banner-text"></span></div>
<div id="home-history-card" class="history-date-card" style="display:none">
<div class="history-date-head"><span class="hdc-icon">📅</span><span class="hdc-title">Bugun tarixda</span><span class="hdc-date" id="hdc-date"></span></div>
<div id="hdc-events"></div>
</div>
<div id="daily-plan-card" class="history-date-card" style="display:none"><div class="history-date-head"><span class="hdc-icon">🎯</span><span class="hdc-title">Bugungi shaxsiy reja</span></div><div id="daily-plan-content"></div></div>
<div class="section-title"><h2>Faol kurs</h2></div>
<div class="active-course-card">
<div class="history-visual"><svg viewBox="0 0 220 140" fill="none"><circle cx="110" cy="70" r="62" stroke="#E5B84B" stroke-opacity=".18" stroke-width="2"/><rect x="40" y="118" width="140" height="12" rx="4" fill="#0E1320"/><path d="M86 96 Q110 42 134 96 Z" fill="#E5B84B"/><path d="M98 96 Q110 62 122 96 Z" fill="#C99B2E"/><rect x="92" y="96" width="36" height="22" fill="#E5B84B"/><path d="M102 118 L102 100 Q110 90 118 100 L118 118 Z" fill="#0B0F19" stroke="#E5B84B" stroke-width="1.5"/><rect x="58" y="62" width="12" height="56" rx="2" fill="#E5B84B"/><path d="M58 62 Q64 46 70 62 Z" fill="#F5D061"/><rect x="60" y="74" width="8" height="6" rx="1" fill="#0B0F19"/><rect x="60" y="88" width="8" height="6" rx="1" fill="#0B0F19"/><rect x="150" y="62" width="12" height="56" rx="2" fill="#E5B84B"/><path d="M150 62 Q156 46 162 62 Z" fill="#F5D061"/><rect x="152" y="74" width="8" height="6" rx="1" fill="#0B0F19"/><rect x="152" y="88" width="8" height="6" rx="1" fill="#0B0F19"/><circle cx="110" cy="30" r="4" fill="#F5D061"/></svg></div>
<div class="course-info"><h3 id="home-active-guide-title">6-Qadimgi dunyo tarixi 2022</h3><p>So‘nggi ochilgan qo‘llanma</p></div>
<button class="btn-continue" onclick="continueLastPdf()">Davom ettirish ›</button>
</div>
<div class="home-shortcuts">
<button type="button" class="home-shortcut" onclick="openBookmarks()"><span>🔖</span><span>Saqlanganlar</span></button>
<button type="button" class="home-shortcut" onclick="openWrongAnswers()"><span>📝</span><span>Xato savollar</span></button>
<button type="button" class="home-shortcut" onclick="openTimeline()"><span>🗺️</span><span>Interaktiv xarita</span></button>
</div>
</div>

<div id="page-search" class="page">
<div class="search-bar">
<span class="search-icon">🔍</span>
<input type="text" id="search-input" placeholder="Mavzu, savol yoki kalit so'z..." autocomplete="off">
<button class="search-clear" id="search-clear" onclick="clearSearch()">✕</button>
</div>
<div id="search-results"></div>
</div>

<div id="page-guides" class="page"><div class="section-title"><h2>Qo'llanmalar</h2></div><div class="folder-grid" id="guides-grid"></div></div>
<div id="page-pdf" class="page"><div class="test-topbar" id="pdf-topbar"><button class="back-btn" onclick="closePdf()">← Orqaga</button><div class="topbar-right"><span id="pdf-title" style="font-size:12px;color:var(--text-gray);margin-right:4px"></span><button class="mode-btn" id="btn-download" onclick="downloadPdf()" title="Yuklab olish">⬇️</button><button class="mode-btn" id="btn-day" onclick="setPdfMode('day')">☀️</button><button class="mode-btn" id="btn-night" onclick="setPdfMode('night')">🌙</button></div></div><div id="pdf-container" style="height:75vh"><div id="pdf-pages-wrap"></div></div><div id="zoom-info" class="zoom-info">100%</div></div>
<div id="page-tests" class="page"><div class="section-title"><h2>Testlar</h2></div><div class="folder-grid" id="tests-grid"></div></div>
<div id="page-topics" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToTests()">← Orqaga</button><div class="section-title"><h2 id="topics-title">Mavzular</h2><span id="topics-count"></span></div><div id="topics-list"></div></div>
<div id="page-test-intro" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToTopics()">← Orqaga</button><div class="test-intro"><h2 id="intro-title">Test nomi</h2><div class="meta" id="intro-meta"></div><div class="action-row"><button class="btn-outline" onclick="openResultsList()">⏱ Natijalarim</button><button class="btn-start" id="start-btn" onclick="startTopic()">▷ Boshlash</button></div></div></div>
<div id="page-test-run" class="page"><div class="test-topbar"><button class="back-btn" onclick="goBackToIntro()">← Orqaga</button><button class="test-finish" onclick="askFinishTest()">✓ Tugatish</button></div><div class="test-progress-bar"><div class="test-progress-fill" id="test-progress-fill"></div></div><div class="test-question-meta"><span id="test-progress"></span><span id="test-marked"></span></div><div class="test-question-text" id="test-question"></div><div id="test-options"></div><div class="test-nav-row"><button class="btn-nav btn-prev" onclick="prevQuestion()">‹ Oldingi</button><button class="btn-nav btn-next" id="btn-next-q" onclick="nextQuestion()">Keyingi ›</button></div></div>
<div id="page-result" class="page"><div style="margin-bottom:14px"><button class="back-btn" onclick="goBackToIntro()">← Orqaga</button></div><div class="result-wrap"><div class="result-circle"><svg width="160" height="160"><circle class="bg" cx="80" cy="80" r="68"/><circle class="fill" id="result-fill" cx="80" cy="80" r="68"/></svg><div class="result-pct" id="result-pct">0%</div></div><div class="result-title" id="result-title"></div><div class="result-sub" id="result-sub"></div><div class="result-stats"><div class="res-box"><div class="num" style="color:var(--green)" id="res-correct">0</div><div class="lbl">To'g'ri</div></div><div class="res-box"><div class="num" style="color:var(--red)" id="res-wrong">0</div><div class="lbl">Xato</div></div><div class="res-box"><div class="num" id="res-unanswered">0</div><div class="lbl">Javobsiz</div></div></div><button class="btn-retry" onclick="retryTest()">↻ Qayta ishlash</button><button class="btn-nav btn-next" style="margin-top:12px;width:100%" onclick="openReview()">📋 Test tahlili</button></div></div>
<div id="page-attempts" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToIntro()">← Orqaga</button><div class="section-title"><h2>Natijalarim</h2></div><div id="attempts-list"></div></div>
<div id="page-review" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToResult()">← Orqaga</button><div class="section-title"><h2>Test tahlili</h2></div><div id="review-list"></div></div>
<div id="page-leaderboard" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('profile', document.querySelectorAll('.nav-item')[3])">← Orqaga</button>
<div class="section-title"><h2>🏆 Reyting</h2><span id="lb-count"></span></div>
<div id="leaderboard-list"></div>
</div>

<div id="page-profile" class="page">
<div class="profile-hero"><div class="avatar-big">🏛️</div><h3 id="profile-name">Foydalanuvchi</h3><p>ID: <span id="profile-id">0</span></p><div id="profile-status-pill" class="status-pill free">STATUS: 🔓 FREE</div><div id="profile-sub-info" class="sub-info green" style="display:none"></div><div id="profile-streak" class="streak-pill" style="display:none">🔥 <span id="streak-count">0</span> kun ketma-ket</div></div>
<div class="profile-menu-card" onclick="openUserStats()"><div class="profile-menu-icon">📊</div><div class="profile-menu-text"><h4>Statistika</h4><p>Batafsil natijalar va grafik</p></div></div>
<div class="profile-menu-card" onclick="openLeaderboard()"><div class="profile-menu-icon">🏆</div><div class="profile-menu-text"><h4>Reyting</h4><p>Eng faol o‘quvchilar</p></div></div>
<div class="profile-menu-card" onclick="showPage('buy',document.querySelectorAll('.nav-item')[3])"><div class="profile-menu-icon">💎</div><div class="profile-menu-text"><h4>Status harid qilish</h4><p>GOLD statusga ega bo‘ling</p></div></div>
<div class="profile-menu-card" onclick="showRecommendations()"><div class="profile-menu-icon">💡</div><div class="profile-menu-text"><h4>Tavsiyalar</h4><p>Foydali maslahatlar</p></div></div>
<div class="profile-menu-card" onclick="openSupport()"><div class="profile-menu-icon">💬</div><div class="profile-menu-text"><h4>Qo‘llab quvvatlash</h4><p>Savollaringizga javob oling</p></div></div>
<div class="profile-menu-card" onclick="shareApp()"><div class="profile-menu-icon">🔗</div><div class="profile-menu-text"><h4>Ilovani ulashish</h4><p>Botni do‘stlaringizga yuboring</p></div></div>
<div class="profile-menu-card" id="admin-panel-shortcut" style="display:none" onclick="openAdminPanel()"><div class="profile-menu-icon">🛠️</div><div class="profile-menu-text"><h4>Admin boshqaruv paneli</h4><p>Bot faolligi va tizim holati</p></div></div>
</div>

<div id="page-buy" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('profile',document.querySelectorAll('.nav-item')[3])">← Orqaga</button>
<div class="section-title"><h2>Status harid qilish</h2></div>
<div class="price-card"><div class="price-label">👑 GOLD status</div><div class="price-value">100 000 <small>so‘m</small></div><div class="price-desc">365 kunlik to‘liq foydalanish huquqi</div></div>
<div class="buy-card"><div class="buy-title">Karta orqali to‘lov qilish:</div><div class="bank-card"><div class="bank-chip"></div><div class="bank-number"><span id="bank-card-number">4073420083937080</span><button class="copy-btn" onclick="copyCardNumber()">⧉</button></div><div class="bank-owner">DAVRONBEK MADRAXIMOV</div></div></div>
<div class="receipt-card"><div class="receipt-row"><div class="receipt-icon">✈️</div><div class="receipt-text">Chekni <a href="https://t.me/TARIXON_BEK" target="_blank" onclick="event.preventDefault();openReceiptUpload();">@TARIXON_BEK</a> ga yuboring.</div></div><button class="btn-receipt" onclick="openReceiptUpload()">🧾 Chek yuklash</button></div>
</div>

<div id="page-recommendations" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('profile',document.querySelectorAll('.nav-item')[3])">← Orqaga</button>
<div class="section-title"><h2>💡 Tavsiyalar</h2></div>
<div class="tips-list">
<div class="tip-item"><div class="tip-icon">📖</div><div class="tip-text"><h4>Har bir mavzuni to‘liq o‘qing</h4><p>Qo‘llanmalar bo‘limidan mavzuni boshidan oxirigacha diqqat bilan o‘qing — bu test savollarini tushunishga yordam beradi.</p></div></div>
<div class="tip-item"><div class="tip-icon">✍️</div><div class="tip-text"><h4>Mavzudan keyin darhol test ishlang</h4><p>Har bir mavzuni o‘rganib bo‘lgach, o‘sha mavzuga oid testni yechib, bilimingizni mustahkamlang.</p></div></div>
<div class="tip-item"><div class="tip-icon">🎯</div><div class="tip-text"><h4>70% va undan yuqori natijaga intiling</h4><p>Testdan 70% yuqori ball olish — mavzuni yaxshi o‘zlashtirganingizni bildiradi. Pastroq natija bo‘lsa, mavzuni qayta o‘qing.</p></div></div>
<div class="tip-item"><div class="tip-icon">🔄</div><div class="tip-text"><h4>Xatolaringizni tahlil qiling</h4><p>Test yakunlangach, "Test tahlili" bo‘limini ochib, xato qilgan savollaringizni va izohlarni ko‘rib chiqing.</p></div></div>
<div class="tip-item"><div class="tip-icon">📅</div><div class="tip-text"><h4>Muntazam shug‘ullaning</h4><p>Har kuni 20-30 daqiqa vaqt ajratsangiz, tarixni tez va samarali o‘rganishingiz mumkin.</p></div></div>
<div class="tip-item"><div class="tip-icon">📝</div><div class="tip-text"><h4>Xato savollarni takrorlang</h4><p>"Xato savollar" bo'limi xato qilgan savollaringizni ilmiy jihatdan eng samarali usul — spaced repetition orqali qayta so'raydi.</p></div></div>
<div class="tip-item"><div class="tip-icon">🗺️</div><div class="tip-text"><h4>Interaktiv xaritadan foydalaning</h4><p>Tarixiy davrlarni vizual ko'rish — o'rganishni qiziqarli va eslab qolishni osonlashtiradi.</p></div></div>
<div class="tip-item"><div class="tip-icon">🏆</div><div class="tip-text"><h4>GOLD statusga ega bo‘ling</h4><p>Barcha sinf qo‘llanmalari va testlariga cheklovsiz kirish uchun GOLD status oling.</p></div></div>
</div>
</div>

<div id="page-user-stats" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('profile',document.querySelectorAll('.nav-item')[3])">← Orqaga</button>
<div class="section-title"><h2>📊 Statistika</h2></div>
<div id="user-stats-content"><div style="text-align:center;padding:30px;color:var(--text-gray)">Yuklanmoqda...</div></div>
</div>

<div id="page-bookmarks" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('home',document.querySelectorAll('.nav-item')[0])">← Orqaga</button>
<div class="section-title"><h2>🔖 Saqlanganlar</h2></div>
<div id="bookmarks-list"></div>
</div>

<div id="page-wrong-answers" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('home',document.querySelectorAll('.nav-item')[0])">← Orqaga</button>
<div class="section-title"><h2>📝 Xato savollar</h2></div>
<div id="wrong-info" style="color:var(--text-gray);font-size:13px;margin-bottom:14px"></div>
<div id="wrong-list"></div>
</div>

<div id="page-wrong-review" class="page">
<div class="test-topbar"><button class="back-btn" onclick="exitWrongReview()">← Orqaga</button><button class="test-finish" onclick="exitWrongReview()">✓ Tugatish</button></div>
<div class="test-progress-bar"><div class="test-progress-fill" id="wr-progress-fill"></div></div>
<div class="test-question-meta"><span id="wr-progress"></span><span id="wr-info"></span></div>
<div class="test-question-text" id="wr-question"></div>
<div id="wr-options"></div>
<div class="test-nav-row"><button class="btn-nav btn-prev" onclick="wrPrev()">‹ Oldingi</button><button class="btn-nav btn-next" id="wr-next-btn" onclick="wrNext()">Keyingi ›</button></div>
</div>

<div id="page-timeline" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('home',document.querySelectorAll('.nav-item')[0])">← Orqaga</button>
<div class="section-title"><h2>🗺️ Interaktiv xarita</h2></div>
<div class="timeline-wrap">
<div class="timeline-map-wrap">
<svg id="tl-geo-svg" class="timeline-svg" viewBox="0 0 420 300"></svg>
<div class="map-controls">
<button class="map-btn" onclick="zoomGeoMap(1.35)" title="Yaqinlashtirish">+</button>
<button class="map-btn" onclick="zoomGeoMap(0.74)" title="Uzoqlashtirish">−</button>
<button class="map-btn" onclick="resetGeoMap()" title="Markazlash">⌖</button>
</div>
<div id="tl-map-status" class="map-status"></div>
</div>
<div class="timeline-slider-wrap">
<input type="range" id="tl-slider" class="timeline-slider" min="0" max="12" value="0" oninput="selectTimelinePeriod(this.value)">
<div class="timeline-dots" id="tl-dots"></div>
</div>
<div class="timeline-info" id="tl-info"></div>
</div>
</div>

<div id="copy-toast" class="copy-toast">✅ Nusxa olindi!</div>
<div class="bottom-nav"><div class="nav-item active" onclick="showPage('home',this)"><div class="nav-icon">🏠</div><span>Bosh sahifa</span></div><div class="nav-item" onclick="showPage('guides',this)"><div class="nav-icon">📖</div><span>Qo'llanmalar</span></div><div class="nav-item" onclick="showPage('tests',this)"><div class="nav-icon">📝</div><span>Testlar</span></div><div class="nav-item" onclick="showPage('profile',this)"><div class="nav-icon">👤</div><span>Profil</span></div></div>
<div id="confirm-finish" class="confirm-overlay"><div class="confirm-box"><div class="confirm-title">Testni yakunlamoqchimisiz?</div><div class="confirm-sub">Belgilanmagan savollar hisobga olinmaydi.</div><div class="confirm-actions"><button class="confirm-no" onclick="cancelFinishTest()">Yo'q</button><button class="confirm-yes" onclick="confirmFinishTest()">Ha</button></div></div></div>

<script>
document.addEventListener('contextmenu',e=>e.preventDefault());
document.addEventListener('copy',e=>{if(e.target&&e.target.tagName==='TEXTAREA')return;e.preventDefault();});
document.addEventListener('cut',e=>e.preventDefault());
document.addEventListener('selectstart',e=>e.preventDefault());
document.addEventListener('dragstart',e=>e.preventDefault());

var pdfIsOpen=false,testIsOpen=false,activeTestBook=null;
var FREE_BOOK="6-Qadimgi dunyo tarixi 2022",isGold=false;

function showPage(pg,el){
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  var t=document.getElementById('page-'+pg);if(t)t.classList.add('active');
  document.querySelectorAll('.nav-item').forEach(n=>n.classList.remove('active'));
  if(el)el.classList.add('active');
  window.scrollTo(0,0);
  if(pg!=='pdf')document.body.classList.remove('pdf-fullscreen','pdf-landscape');
  if(pg==='guides'&&pdfIsOpen&&currentPdfUrl){
    var pp=document.getElementById('page-pdf');
    if(pp&&pp.querySelector('.pdf-canvas-el')){
      document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
      pp.classList.add('active');
      document.querySelectorAll('.nav-item').forEach((n,i)=>n.classList.toggle('active',i===1));
      window.scrollTo(0,0);return;
    }else pdfIsOpen=false;
  }
  if(pg==='tests'){
    if(activeTestBook&&testIsOpen){
      var tp=document.getElementById('page-topics');
      if(tp){document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));tp.classList.add('active');document.querySelectorAll('.nav-item').forEach((n,i)=>n.classList.toggle('active',i===2));window.scrollTo(0,0);return;}
    }else renderTestFolderStats();
  }
  if(pg==='home')updateHomePage();
  if(pg==='profile'){updateProfileStatus();var ap=document.getElementById('admin-panel-shortcut');if(ap)ap.style.display=(String(ui)==='__ADMIN_ID__'?'flex':'none');}
}
function showRecommendations(){showPage('recommendations',document.querySelectorAll('.nav-item')[3]);}
try{if(window.Telegram&&window.Telegram.WebApp){var tg=window.Telegram.WebApp;tg.ready&&tg.ready();tg.expand&&tg.expand();tg.setHeaderColor&&tg.setHeaderColor('#0B0F19');tg.setBackgroundColor&&tg.setBackgroundColor('#0B0F19');}}catch(e){}
var params=new URLSearchParams(window.location.search);
var tgUser=null;var tgInitData='';try{if(window.Telegram&&window.Telegram.WebApp){tgInitData=window.Telegram.WebApp.initData||'';if(window.Telegram.WebApp.initDataUnsafe)tgUser=window.Telegram.WebApp.initDataUnsafe.user||null;}}catch(e){}
// Har bir API fetch so'roviga Telegram imzolangan initData qo'shiladi.
(function(){var nativeFetch=window.fetch.bind(window);window.fetch=function(input,init){init=init||{};var headers=new Headers(init.headers||{});if(tgInitData)headers.set('X-Telegram-Init-Data',tgInitData);init.headers=headers;return nativeFetch(input,init);};})();
var un=params.get('name')||(tgUser&&tgUser.first_name)||'Foydalanuvchi';
var ui=params.get('id')||(tgUser&&tgUser.id)||'0';
document.getElementById('username').innerText=un;
document.getElementById('profile-name').innerText=un;
document.getElementById('profile-id').innerText=ui;
if(ui&&ui!=='0'){fetch('/register-user?user_id='+encodeURIComponent(ui)+'&name='+encodeURIComponent(un),{keepalive:true}).catch(()=>{});}
var folderNames=["6-Qadimgi dunyo tarixi 2022","7-Jahon tarixi 2022","7-O'zbekiston tarixi 2022","8-Jahon tarixi 2024","8-O'zbekiston tarixi 2023","9-Jahon tarixi 2024","9-O'zbekiston tarixi 2024","10-Jahon tarixi 2022","10-O'zbekiston tarixi 2022","11-Jahon tarixi 2025","11-O'zbekiston tarixi 2025"];
var guidePdfs = __GUIDE_PDFS__;
var timelineData = __TIMELINE_DATA__;

var userBookmarks = {};
function loadBookmarks(){
  return fetch('/get-bookmarks?user_id='+encodeURIComponent(ui))
    .then(r=>{if(!r.ok)throw new Error('Saqlanganlarni yuklab bo\'lmadi');return r.json();})
    .then(d=>{ userBookmarks = d.bookmarks && typeof d.bookmarks==='object' ? d.bookmarks : {}; refreshBookmarkIcons(); return userBookmarks; })
    .catch(()=>userBookmarks);
}
function toggleBookmark(type, key, name, data){
  if(!key || !ui || ui==='0'){showCopyToast('❌ Foydalanuvchi aniqlanmadi');return Promise.resolve(false);}
  var existing = userBookmarks[key];
  var action = existing ? 'remove' : 'add';
  return fetch('/bookmark', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({ user_id: ui, action: action, type: type, key: key, name: name, data: data || {} })
  }).then(r=>r.json()).then(d=>{
    if(d.ok){
      userBookmarks = d.bookmarks && typeof d.bookmarks==='object' ? d.bookmarks : {};
      refreshBookmarkIcons();
      showCopyToast(existing ? '🗑 O\'chirildi' : '❤️ Saqlandi');
      if(document.getElementById('page-bookmarks').classList.contains('active')) renderBookmarks();
      return true;
    }
    showCopyToast('❌ Saqlash amalga oshmadi'); return false;
  }).catch(()=>{showCopyToast('❌ Saqlashda xatolik');return false;});
}
function refreshBookmarkIcons(){
  document.querySelectorAll('.bm-btn[data-bm-key]').forEach(btn=>{
    var k = btn.getAttribute('data-bm-key');
    if(userBookmarks[k]){ btn.classList.add('saved'); btn.textContent = '❤️'; }
    else { btn.classList.remove('saved'); btn.textContent = '🤍'; }
  });
}
function bookmarkKeyForTopic(book, idx){ return 'topic:' + book + ':' + idx; }
function bookmarkKeyForPdf(name){ return 'pdf:' + name; }

var searchTimer = null;
function initSearch(){
  var inp = document.getElementById('home-search-input');
  var inp2 = document.getElementById('search-input');
  if(inp) inp.addEventListener('input', function(e){ doSearch(e.target.value); });
  if(inp2) inp2.addEventListener('input', function(e){ doSearch(e.target.value); });
}
function clearSearch(){
  var a = document.getElementById('home-search-input');
  var b = document.getElementById('search-input');
  if(a) a.value = '';
  if(b) b.value = '';
  document.getElementById('search-results').innerHTML = '';
  document.getElementById('home-search-clear').classList.remove('show');
  document.getElementById('search-clear').classList.remove('show');
  if(document.getElementById('page-search').classList.contains('active')){
    showPage('home', document.querySelectorAll('.nav-item')[0]);
  }
}
function doSearch(q){
  var trimmed = (q||'').trim();
  var clearBtn = document.getElementById('home-search-clear');
  var clearBtn2 = document.getElementById('search-clear');
  if(clearBtn) clearBtn.classList.toggle('show', trimmed.length > 0);
  if(clearBtn2) clearBtn2.classList.toggle('show', trimmed.length > 0);
  if(trimmed.length < 2){
    if(document.getElementById('search-results')) document.getElementById('search-results').innerHTML = '';
    return;
  }
  if(document.getElementById('home-search-input').value === trimmed){
    if(document.getElementById('search-input')) document.getElementById('search-input').value = trimmed;
  }
  if(searchTimer) clearTimeout(searchTimer);
  searchTimer = setTimeout(()=>{
    showPage('search');
    var box = document.getElementById('search-results');
    box.innerHTML = '<div class="search-empty">🔍 Qidirilmoqda...</div>';
    fetch('/search?q='+encodeURIComponent(trimmed))
      .then(r=>r.json())
      .then(d=>renderSearchResults(d, trimmed))
      .catch(()=>{ box.innerHTML = '<div class="search-empty">❌ Xatolik yuz berdi</div>'; });
  }, 300);
}
function highlightText(text, q){
  if(!q) return escapeHtml(text);
  var safeQ = q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  var re = new RegExp('('+safeQ+')', 'gi');
  return escapeHtml(text).replace(re, '<span style="background:rgba(229,184,75,.25);color:#E5B84B;padding:0 2px;border-radius:3px">$1</span>');
}
function renderSearchResults(d, q){
  var box = document.getElementById('search-results');
  var html = '';
  var topics = d.topics || [], questions = d.questions || [], pdfs = d.pdfs || [];
  if(topics.length + questions.length + pdfs.length === 0){
    box.innerHTML = '<div class="search-empty">😔 "'+escapeHtml(q)+'" bo\'yicha hech narsa topilmadi<br><br>Boshqa kalit so\'z bilan urinib ko\'ring</div>';
    return;
  }
  if(pdfs.length){
    html += '<div class="search-section-title">📜 PDF Qo\'llanmalar ('+pdfs.length+')</div>';
    pdfs.forEach(p=>{ html += '<div class="search-item" onclick="openPdfSearch(\''+escapeHtml(p.name).replace(/'/g,"\\'")+'\')"><div class="search-item-icon">📜</div><div class="search-item-info"><div class="search-item-title">'+highlightText(p.name, q)+'</div><div class="search-item-sub">Qo\'llanma · Ochish uchun bosing</div></div><div style="color:#E5B84B;font-size:18px">›</div></div>'; });
  }
  if(topics.length){
    html += '<div class="search-section-title">📝 Mavzular ('+topics.length+')</div>';
    topics.forEach(t=>{ html += '<div class="search-item" onclick="openTopicSearch(\''+escapeHtml(t.book).replace(/'/g,"\\'")+'\','+t.idx+')"><div class="search-item-icon">📝</div><div class="search-item-info"><div class="search-item-title">'+highlightText(t.title, q)+'</div><div class="search-item-sub">'+escapeHtml(t.book)+' · '+t.q_count+' savol</div></div><div style="color:#E5B84B;font-size:18px">›</div></div>'; });
  }
  if(questions.length){
    html += '<div class="search-section-title">❓ Savollar ('+questions.length+')</div>';
    questions.forEach(qq=>{ html += '<div class="search-item" onclick="openTopicSearch(\''+escapeHtml(qq.book).replace(/'/g,"\\'")+'\','+qq.topic_idx+')"><div class="search-item-icon">❓</div><div class="search-item-info"><div class="search-item-title" style="font-size:13px">'+highlightText(qq.q, q)+'</div><div class="search-item-sub">'+escapeHtml(qq.topic_title)+'</div></div><div style="color:#E5B84B;font-size:18px">›</div></div>'; });
  }
  box.innerHTML = html;
}
function openPdfSearch(name){
  var pdfFile = guidePdfs[name]; if(!pdfFile) return;
  if(!isGold && name !== FREE_BOOK){ showLockAlert(); return; }
  openPdfInApp(name, window.location.origin + '/pdf/' + encodeURIComponent(pdfFile));
}
function openTopicSearch(book, idx){
  if(!isGold && book !== FREE_BOOK){ showLockAlert(); return; }
  currentBook = book; testIsOpen = true; saveTestBookToServer(book); openBook(book);
  setTimeout(()=>openIntro(idx), 50);
}

function openBookmarks(){
  showPage('bookmarks');
  var box=document.getElementById('bookmarks-list');
  box.innerHTML='<div class="search-empty">🔄 Saqlanganlar yuklanmoqda...</div>';
  loadBookmarks().then(renderBookmarks);
}
function renderBookmarks(){
  var box=document.getElementById('bookmarks-list');if(!box)return;
  var keys=Object.keys(userBookmarks||{}).filter(k=>userBookmarks[k]&&typeof userBookmarks[k]==='object');
  if(!keys.length){box.innerHTML='<div class="search-empty">🔖 Hali saqlangan narsalar yo\'q<br><br>Mavzu yoki qo\'llanma yonidagi 🤍 tugmasini bosing</div>';return;}
  keys.sort((a,b)=>(userBookmarks[b].ts||0)-(userBookmarks[a].ts||0));
  var groups={"📝 Test mavzulari":[],"📚 Qo\'llanmalar":[]};
  keys.forEach(k=>{var b=userBookmarks[k]||{};(b.type==='pdf'?groups["📚 Qo\'llanmalar"]:groups["📝 Test mavzulari"]).push(k);});
  box.innerHTML='';
  Object.keys(groups).forEach(group=>{if(!groups[group].length)return;var h=document.createElement('div');h.className='collection-head';h.textContent=group+' · '+groups[group].length;box.appendChild(h);
    groups[group].forEach(k=>{var b=userBookmarks[k]||{},isPdf=b.type==='pdf',item=document.createElement('div');item.className='search-item premium-card';
      var ico=document.createElement('div');ico.className='search-item-icon';ico.textContent=isPdf?'📜':'📝';
      var info=document.createElement('div');info.className='search-item-info';var title=document.createElement('div');title.className='search-item-title';title.textContent=b.name||'Nomsiz';
      var sub=document.createElement('div');sub.className='search-item-sub';sub.textContent=isPdf?'PDF qo\'llanma':(b.data&&b.data.book?b.data.book:'Test mavzusi');info.append(title,sub);
      var btn=document.createElement('button');btn.className='bm-btn saved';btn.type='button';btn.textContent='❤️';btn.onclick=function(e){e.stopPropagation();removeBookmark(k);};
      item.append(ico,info,btn);item.onclick=function(){openBookmarkItem(k);};box.appendChild(item);
    });
  });
}
function removeBookmark(k){
  var b=userBookmarks[k];if(!b)return;
  toggleBookmark(b.type||'topic',k,b.name||'',b.data||{});
}
function openBookmarkItem(k){
  var b=userBookmarks[k];if(!b)return;
  if(b.type==='pdf'){openPdfSearch(b.name);return;}
  var d=b.data||{}, book=d.book||b.name, idx=Number(d.idx);
  if(!book || !Number.isInteger(idx) || !testBooks[book] || !testBooks[book][idx]){
    showCopyToast('❌ Test topilmadi');return;
  }
  openTopicSearch(book,idx);
}

function openUserStats(){
  showPage('user-stats', document.querySelectorAll('.nav-item')[3]);
  fetch('/user-stats?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>renderUserStats(d)).catch(()=>{ document.getElementById('user-stats-content').innerHTML = '<div class="search-empty">❌ Xatolik</div>'; });
}
function renderUserStats(d){
  var box = document.getElementById('user-stats-content'), html = '';
  html += '<div class="stats-grid"><div class="stat-box"><div class="val">'+(d.avg_pct||0)+'%</div><div class="lbl">O\'rtacha ball</div></div><div class="stat-box green"><div class="val">'+(d.completed_topics||0)+'/'+(d.total_topics||0)+'</div><div class="lbl">Mavzu tugatilgan</div></div><div class="stat-box"><div class="val">'+(d.total_attempts||0)+'</div><div class="lbl">Test urinishlari</div></div><div class="stat-box red"><div class="val">'+(d.wrong_answers_count||0)+'</div><div class="lbl">Xato savollar</div></div></div>';
  html += '<div class=\"stats-grid\"><div class=\"stat-box\"><div class=\"val\">'+(d.total_correct_rate||0)+'%</div><div class=\"lbl\">Savollar aniqligi</div></div><div class=\"stat-box\"><div class=\"val\">'+(d.active_days_7||0)+'/7</div><div class=\"lbl\">Faol kunlar</div></div></div>';
  if(d.strongest || d.weakest){
    html += '<div class="strong-weak">';
    if(d.strongest) html += '<div class="sw-box strong"><div class="sw-icon">💪</div><div class="sw-label">Eng kuchli</div><div class="sw-name">'+escapeHtml(d.strongest.book)+'</div><div class="sw-pct">'+d.strongest.avg_pct+'%</div></div>';
    if(d.weakest && (!d.strongest || d.weakest.book !== d.strongest.book)) html += '<div class="sw-box weak"><div class="sw-icon">📚</div><div class="sw-label">Kuchaytirish kerak</div><div class="sw-name">'+escapeHtml(d.weakest.book)+'</div><div class="sw-pct">'+d.weakest.avg_pct+'%</div></div>';
    html += '</div>';
  }
  var last7 = d.last7 || [];
  if(last7.length){
    html += '<div class="chart-wrap"><div class="chart-title">📈 Oxirgi 7 kunlik faollik</div>';
    var w=320,h=120,pad=20,stepX=(w-pad*2)/Math.max(1,last7.length-1);
    var points = last7.map((day,i)=>({x:pad+stepX*i,y:h-pad-(day.avg/100)*(h-pad*2),label:day.label,avg:day.avg,count:day.count}));
    var pathD = points.map((p,i)=>(i===0?'M':'L')+p.x+','+p.y).join(' ');
    var areaD = pathD+' L'+points[points.length-1].x+','+(h-pad)+' L'+points[0].x+','+(h-pad)+' Z';
    html += '<svg viewBox="0 0 '+w+' '+h+'" class="chart-svg" preserveAspectRatio="none"><defs><linearGradient id="grad1" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stop-color="#E5B84B" stop-opacity="0.4"/><stop offset="100%" stop-color="#E5B84B" stop-opacity="0"/></linearGradient></defs><path d="'+areaD+'" fill="url(#grad1)"/><path d="'+pathD+'" fill="none" stroke="#E5B84B" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>';
    points.forEach(p=>{ html += '<circle cx="'+p.x+'" cy="'+p.y+'" r="4" fill="#E5B84B" stroke="#0B0F19" stroke-width="1.5"/>'; });
    html += '</svg><div style="display:flex;justify-content:space-between;margin-top:6px">';
    last7.forEach(day=>{ html += '<div style="text-align:center;font-size:10px;color:#8A94A6;flex:1"><div style="font-weight:700;color:'+(day.count>0?'#E5B84B':'#5A6478')+'">'+(day.count>0?day.avg+'%':'—')+'</div><div>'+day.label+'</div></div>'; });
    html += '</div></div>';
  }
  if(d.books && d.books.length){
    html += '<div class="section-title" style="margin-top:20px"><h2 style="font-size:16px">Fanlar bo\'yicha</h2></div>';
    d.books.forEach(b=>{ html += '<div class="book-stat-row"><div class="book-stat-name">'+escapeHtml(b.book)+'</div><div style="text-align:right"><div class="book-stat-pct">'+b.avg_pct+'%</div><div style="font-size:11px;color:#8A94A6">'+b.attempts+' urinish</div></div></div>'; });
  }
  box.innerHTML = html;
}

var wrongItems = [], wrongReviewState = {list:[],currentIdx:0,answers:[],results:[]};
function openWrongAnswers(){
  showPage('wrong-answers');
  var box = document.getElementById('wrong-list');
  box.innerHTML = '<div class="search-empty">Yuklanmoqda...</div>';
  fetch('/wrong-answers?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>{
    wrongItems = d.items || [];
    var dueCount = d.due_count || 0;
    document.getElementById('wrong-info').innerHTML = wrongItems.length ? '📊 Jami: <b style="color:#E5B84B">'+wrongItems.length+'</b> xato savol' + (dueCount>0?' · 🔔 Takrorlashga tayyor: <b style="color:#22C55E">'+dueCount+'</b>':'') : '';
    renderWrongList();
  }).catch(()=>{ box.innerHTML = '<div class="search-empty">❌ Xatolik</div>'; });
}
function renderWrongList(){
  var box = document.getElementById('wrong-list');
  if(!wrongItems.length){ box.innerHTML = '<div class="search-empty">🎉 Xato savollar yo\'q!<br><br>Test ishlashda davom eting</div>'; return; }
  var html = '', dueItems = wrongItems.filter(x=>x.is_due);
  if(dueItems.length) html += '<button class="wrong-btn" onclick="startWrongReview()">▶️ Takrorlashni boshlash ('+dueItems.length+' savol)</button>';
  wrongItems.forEach(item=>{
    var status = item.is_due ? 'due' : 'wait';
    var statusText = item.is_due ? '🔔 Bugun takrorlash' : ('⏳ '+item.days_until+' kun qoldi');
    html += '<div class="wrong-card '+(item.is_due?'due':'')+'"><div class="wrong-top"><div class="wrong-meta">'+escapeHtml(item.topic_title||'')+'</div><div class="wrong-status '+status+'">'+statusText+'</div></div><div class="wrong-q">'+escapeHtml(item.q)+'</div><div class="wrong-meta">❌ '+item.wrong_count+' marta xato · ✅ '+item.correct_count+' marta to\'g\'ri</div></div>';
  });
  box.innerHTML = html;
}
function startWrongReview(){
  var due = wrongItems.filter(x=>x.is_due);
  if(!due.length){ showCopyToast('Hozircha takrorlashga tayyor savol yo\'q'); return; }
  wrongReviewState.list = due.map(x=>{
    var indexed = x.options.map((t,i)=>({t,origIdx:i}));
    var shuf = shuffleArray(indexed), newOpts=[], newCorrect=-1;
    shuf.forEach((o,i)=>{ newOpts.push(o.t); if(o.origIdx===x.correct) newCorrect=i; });
    return {hash:x.hash,q:x.q,options:newOpts,correct:newCorrect,explain:x.explain,topic_title:x.topic_title,user_answer:null};
  });
  wrongReviewState.currentIdx = 0;
  wrongReviewState.answers = new Array(wrongReviewState.list.length).fill(null);
  showPage('wrong-review'); renderWrongReview();
}
function renderWrongReview(){
  var s = wrongReviewState, item = s.list[s.currentIdx]; if(!item) return;
  var total = s.list.length;
  document.getElementById('wr-progress').innerText = 'Savol '+(s.currentIdx+1)+' / '+total;
  document.getElementById('wr-info').innerText = item.topic_title || '';
  document.getElementById('wr-progress-fill').style.width = ((s.currentIdx+1)/total*100)+'%';
  document.getElementById('wr-question').textContent = item.q;
  var opts = document.getElementById('wr-options'); opts.innerHTML = '';
  var letters = ['A','B','C','D'];
  item.options.forEach((opt,i)=>{
    var btn = document.createElement('button');
    btn.className = 'opt-btn'+(s.answers[s.currentIdx]===i?' selected':'');
    btn.innerHTML = '<span class="opt-letter">'+letters[i]+'</span><span>'+escapeHtml(opt)+'</span>';
    btn.onclick = ()=>{
      s.answers[s.currentIdx] = i;
      var correct = (i===item.correct);
      fetch('/review-wrong',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,hash:item.hash,correct:correct})}).catch(()=>{});
      showCopyToast(correct?'✅ To\'g\'ri! Ertaga qayta ko\'rasiz':'❌ Xato. 1 kundan keyin qayta so\'raladi');
      setTimeout(()=>{ if(s.currentIdx<s.list.length-1){ s.currentIdx++; renderWrongReview(); } else { showCopyToast('🎉 Takrorlash yakunlandi!'); setTimeout(exitWrongReview,600); } },900);
    };
    opts.appendChild(btn);
  });
  var nextBtn = document.getElementById('wr-next-btn');
  if(nextBtn) nextBtn.style.display = (s.currentIdx>=total-1)?'none':'block';
}
function wrNext(){ var s=wrongReviewState; if(s.currentIdx<s.list.length-1){ s.currentIdx++; renderWrongReview(); } }
function wrPrev(){ var s=wrongReviewState; if(s.currentIdx>0){ s.currentIdx--; renderWrongReview(); } }
function exitWrongReview(){ showPage('wrong-answers'); openWrongAnswers(); }

var currentTimelineIdx = 0;
var geoMapState = {loaded:false,loading:false,geojson:null,svg:null,gRoot:null,zoom:null,projection:null,path:null,width:420,height:300,selectedCountry:null};
var COUNTRY_ALIASES = {"United States of America":"United States","Russian Federation":"Russia","Syrian Arab Republic":"Syria","Iran (Islamic Republic of)":"Iran","Kyrgyzstan":"Kyrgyz Republic","Lao People's Democratic Republic":"Laos","Viet Nam":"Vietnam","Republic of Korea":"South Korea","Dem. Rep. Korea":"North Korea"};
var COUNTRY_LABELS_UZ = {"Uzbekistan":"Oʻzbekiston","Kazakhstan":"Qozogʻiston","Kyrgyzstan":"Qirgʻiziston","Kyrgyz Republic":"Qirgʻiziston","Tajikistan":"Tojikiston","Turkmenistan":"Turkmaniston","Afghanistan":"Afgʻoniston","Iran":"Eron","Iraq":"Iroq","Turkey":"Turkiya","Syria":"Suriya","Saudi Arabia":"Saudiya Arabistoni","Egypt":"Misr","India":"Hindiston","Pakistan":"Pokiston","China":"Xitoy","Mongolia":"Moʻgʻuliston","Russia":"Rossiya","Ukraine":"Ukraina","Germany":"Germaniya","France":"Fransiya","United Kingdom":"Buyuk Britaniya","Italy":"Italiya","Spain":"Ispaniya","Poland":"Polsha","Japan":"Yaponiya","South Korea":"Janubiy Koreya","North Korea":"Shimoliy Koreya","United States":"AQSh","Canada":"Kanada","Brazil":"Braziliya","Argentina":"Argentina","Australia":"Avstraliya","Algeria":"Jazoir","Libya":"Liviya","Sudan":"Sudan","Ethiopia":"Efiopiya","South Africa":"JAR","Nigeria":"Nigeriya","Indonesia":"Indoneziya"};
function normalizeCountryName(name){ if(!name) return ''; var s=String(name).trim(); return COUNTRY_ALIASES[s]||s; }
function getCountryLabel(rawName){ var norm=normalizeCountryName(rawName); return COUNTRY_LABELS_UZ[norm]||COUNTRY_LABELS_UZ[rawName]||norm; }
function setMapStatus(msg){ var el=document.getElementById('tl-map-status'); if(el) el.textContent=msg; }
async function fetchGeoJsonWorld(){
  var topoUrls=['/geojson/countries-110m.json','https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json','https://unpkg.com/world-atlas@2/countries-110m.json'];
  for(var i=0;i<topoUrls.length;i++){
    try{
      var r=await fetch(topoUrls[i],{cache:'force-cache'}); if(!r.ok) continue;
      var topo=await r.json();
      if(topo&&topo.type==='Topology'&&topo.objects&&topo.objects.countries&&window.topojson) return {fc:topojson.feature(topo,topo.objects.countries),source:'TopoJSON'};
      if(topo&&topo.type==='FeatureCollection') return {fc:topo,source:'GeoJSON'};
    }catch(e){}
  }
  return null;
}
function buildFallbackGeoJson(){
  var box=(name,lon1,lat1,lon2,lat2)=>({type:"Feature",properties:{name},geometry:{type:"Polygon",coordinates:[[[lon1,lat1],[lon2,lat1],[lon2,lat2],[lon1,lat2],[lon1,lat1]]]}});
  return {type:"FeatureCollection",features:[box("Uzbekistan",56,37,73,45.5),box("Kazakhstan",50,41,87,55),box("Turkmenistan",52.5,35,66.5,42.8),box("Kyrgyzstan",69,39,80.2,43.3),box("Tajikistan",67.5,36.7,75,41),box("Afghanistan",60.5,29.4,74.8,38.4),box("Iran",44,25,63.3,39.8),box("Turkey",26,36,44.8,42.1),box("India",68,8,97,35.5),box("China",73.5,21,134,53),box("Mongolia",87.8,41.6,119.9,52.1),box("Russia",28,44,179,75)]};
}
async function ensureGeoMapLoaded(){
  if(geoMapState.loaded||geoMapState.loading) return;
  geoMapState.loading=true; setMapStatus('');
  var res=await fetchGeoJsonWorld();
  if(res&&res.fc){ geoMapState.geojson=res.fc; setMapStatus(''); }
  else { geoMapState.geojson=buildFallbackGeoJson(); setMapStatus('Zaxira GeoJSON xarita (offline)'); }
  initGeoSvg(); geoMapState.loaded=true; geoMapState.loading=false;
  renderGeoMapPeriod(timelineData[currentTimelineIdx]||timelineData[0]);
}
function initGeoSvg(){
  if(!window.d3||!geoMapState.geojson) return;
  var svg=d3.select('#tl-geo-svg'); svg.selectAll('*').remove();
  var w=geoMapState.width,h=geoMapState.height;
  var projection=d3.geoNaturalEarth1().center([64,38]).scale(150).translate([w/2,h/2]);
  var path=d3.geoPath().projection(projection);
  var gRoot=svg.append('g').attr('class','geo-root');
  gRoot.append('path').datum(d3.geoGraticule10()).attr('class','map-graticule').attr('d',path);
  gRoot.append('g').attr('class','countries-layer').selectAll('path').data(geoMapState.geojson.features).enter().append('path').attr('class','map-country').attr('d',path)
    .on('click',function(event,d){ var rawName=(d.properties&&(d.properties.name||d.properties.NAME||d.properties.ADMIN))||'Davlat'; var name=getCountryLabel(rawName); geoMapState.selectedCountry=name; setMapStatus('📍 '+name); showCopyToast('🗺️ '+name); });
  gRoot.append('g').attr('class','labels-layer');
  gRoot.append('g').attr('class','markers-layer');
  var zoom=d3.zoom().scaleExtent([0.85,9]).on('zoom',function(event){ gRoot.attr('transform',event.transform); });
  svg.call(zoom);
  geoMapState.svg=svg; geoMapState.gRoot=gRoot; geoMapState.zoom=zoom; geoMapState.projection=projection; geoMapState.path=path;
}
function renderGeoMapPeriod(p){
  if(!p||!geoMapState.loaded||!geoMapState.gRoot) return;
  var activeSet=new Set((p.countries||[]).map(normalizeCountryName)), color=p.color||'#E5B84B', isCurrentEra=p.id==='mustaqil';
  geoMapState.gRoot.selectAll('path.map-country')
    .classed('active-territory',d=>activeSet.has(normalizeCountryName((d.properties&&(d.properties.name||d.properties.NAME||d.properties.ADMIN))||'')))
    .style('fill',d=>activeSet.has(normalizeCountryName((d.properties&&(d.properties.name||d.properties.NAME||d.properties.ADMIN))||''))?color+'AA':'#192438');
  var labelsLayer=geoMapState.gRoot.select('g.labels-layer'); labelsLayer.selectAll('*').remove();
  if(isCurrentEra&&geoMapState.path&&geoMapState.geojson){
    var seenLabels=new Set(), pathGen=geoMapState.path;
    geoMapState.geojson.features.forEach(d=>{
      var rawName=(d.properties&&(d.properties.name||d.properties.NAME||d.properties.ADMIN))||'', norm=normalizeCountryName(rawName);
      if(!norm||activeSet.has(norm)) return;
      var labelText=getCountryLabel(rawName); if(!labelText||seenLabels.has(labelText)) return;
      var area=pathGen.area(d); if(!area||area<18) return;
      var centroid=pathGen.centroid(d); if(!centroid||isNaN(centroid[0])||isNaN(centroid[1])) return;
      seenLabels.add(labelText);
      labelsLayer.append('text').attr('class','map-country-lbl').attr('x',centroid[0]).attr('y',centroid[1]).text(labelText);
    });
  }
  var markersLayer=geoMapState.gRoot.select('g.markers-layer'); markersLayer.selectAll('*').remove();
  var proj=geoMapState.projection;
  (p.markers||[]).forEach(m=>{ var pt=proj(m.coords); if(!pt) return; markersLayer.append('circle').attr('class','map-marker-dot').attr('cx',pt[0]).attr('cy',pt[1]).attr('r',4.2).attr('fill',color); markersLayer.append('text').attr('class','map-marker-lbl').attr('x',pt[0]+6).attr('y',pt[1]+3).text(m.name); });
  if(p.center&&geoMapState.svg&&geoMapState.zoom){
    var targetPt=proj(p.center);
    if(targetPt){
      var k=isCurrentEra?1.05:(p.id==='ssr'?3.4:(p.id==='mongol'?1.45:2.15));
      var tx=isCurrentEra?0:(geoMapState.width/2-targetPt[0]*k), ty=isCurrentEra?0:(geoMapState.height/2-targetPt[1]*k);
      geoMapState.svg.transition().duration(550).call(geoMapState.zoom.transform,d3.zoomIdentity.translate(tx,ty).scale(k));
    }
  }
}
function zoomGeoMap(factor){ if(geoMapState.svg&&geoMapState.zoom) geoMapState.svg.transition().duration(250).call(geoMapState.zoom.scaleBy,factor); }
function resetGeoMap(){ if(geoMapState.svg&&geoMapState.zoom) geoMapState.svg.transition().duration(350).call(geoMapState.zoom.transform,d3.zoomIdentity); }
function openTimeline(){ showPage('timeline'); initTimeline(); }
function initTimeline(){
  var dots=document.getElementById('tl-dots');
  if(dots&&dots.children.length===0){
    timelineData.forEach((p,i)=>{ var d=document.createElement('div'); d.className='tl-dot'; d.onclick=()=>{ document.getElementById('tl-slider').value=i; selectTimelinePeriod(i); }; dots.appendChild(d); });
    var slider=document.getElementById('tl-slider'); if(slider) slider.max=timelineData.length-1;
  }
  ensureGeoMapLoaded(); selectTimelinePeriod(currentTimelineIdx);
}
function selectTimelinePeriod(idx){
  idx=parseInt(idx); if(idx<0||idx>=timelineData.length) return;
  currentTimelineIdx=idx; var p=timelineData[idx];
  document.querySelectorAll('.tl-dot').forEach((d,i)=>d.classList.toggle('active',i===idx));
  var info=document.getElementById('tl-info');
  if(info){ var cList=(p.countries||[]).join(', '); info.innerHTML='<div class="tl-period">'+escapeHtml(p.period)+'</div><div class="tl-title">'+escapeHtml(p.title)+'</div><div class="tl-desc">'+escapeHtml(p.desc)+'</div>'+(cList?'<div class="tl-countries">🌍 Hududlar: '+escapeHtml(cList)+'</div>':''); }
  if(geoMapState.loaded) renderGeoMapPeriod(p); else ensureGeoMapLoaded();
}

function renderFolders(id,data,isTest){
  var grid=document.getElementById(id);if(!grid)return; grid.innerHTML='';
  data.forEach(item=>{
    var div=document.createElement('div'); div.className='folder-card';
    var iconHtml=item.icon?'<span class="f-icon">'+item.icon+'</span>':'';
    div.innerHTML=iconHtml+'<span class="f-name">'+item.name+'</span>';
    if(!isGold&&item.name!==FREE_BOOK){div.classList.add('locked');var lock=document.createElement('span');lock.className='lock-ic';lock.textContent='🔒';div.appendChild(lock);}
    div.onclick=function(){
      if(!isGold&&item.name!==FREE_BOOK){showLockAlert();return;}
      if(isTest){openBook(item.name);}
      else{ var pdfFile=guidePdfs[item.name]; if(!pdfFile){alert(item.name+' qo‘llanmasi uchun PDF hali biriktirilmagan');return;} openPdfInApp(item.name,window.location.origin+'/pdf/'+encodeURIComponent(pdfFile)); }
    };
    grid.appendChild(div);
  });
}
function showLockAlert(){alert('🔒 Bu bo‘lim GOLD status uchun. Statusni "Profil" → "Status harid qilish" orqali oling.');}

function renderTestFolderStats(){
  var grid=document.getElementById('tests-grid');if(!grid)return;
  var cards=grid.querySelectorAll('.folder-card');if(!cards.length)return;
  cards.forEach(card=>{
    var nameEl=card.querySelector('.f-name');if(!nameEl)return;
    var bookName=nameEl.textContent, pct=getLastBookPct(bookName), circ=2*Math.PI*16;
    var color=pct>=70?'#22C55E':pct>=40?'#E5B84B':'#EF4444';
    var existing=card.querySelector('.f-ring');if(existing)existing.remove();
    var ring=document.createElement('div');ring.className='f-ring';
    ring.innerHTML='<svg width="44" height="44" viewBox="0 0 44 44"><circle cx="22" cy="22" r="16" fill="none" stroke="#1B2338" stroke-width="5"/><circle cx="22" cy="22" r="16" fill="none" stroke="'+color+'" stroke-width="5" stroke-linecap="round" stroke-dasharray="'+circ+'" stroke-dashoffset="'+(circ*(1-pct/100))+'" transform="rotate(-90 22 22)"/></svg><div class="f-ring-txt">'+pct+'%</div>';
    card.insertBefore(ring,card.firstChild);
  });
}
function getLastBookPct(bookName){
  var topics=testBooks[bookName]||[],sum=0,count=0;
  for(var i=0;i<topics.length;i++){var list=attempts[bookName+'_'+i]||[];if(list.length){var last=list[list.length-1];if(last&&typeof last.pct==='number'){sum+=last.pct;count++;}}}
  return count>0?Math.round(sum/count):0;
}

var currentPdfUrl=null,currentZoom=1,currentVisiblePage=0,pageObserver=null;
function saveLastPageToServer(url,idx){try{var payload=JSON.stringify({user_id:ui,url:url,page:idx});fetch('/save-page',{method:'POST',headers:{'Content-Type':'application/json'},body:payload,keepalive:true}).catch(()=>{});}catch(e){}}
function saveLastPageLocal(url,idx){try{localStorage.setItem('tarxon_lastpage_'+url,String(idx));}catch(e){}}
function saveLastPage(idx){currentVisiblePage=idx;if(currentPdfUrl){saveLastPageLocal(currentPdfUrl,idx);saveLastPageToServer(currentPdfUrl,idx);}}
function restoreLastPageFromServer(cb){if(!currentPdfUrl){cb(0);return;}try{fetch('/get-page?user_id='+encodeURIComponent(ui)+'&url='+encodeURIComponent(currentPdfUrl)).then(r=>r.json()).then(d=>cb(d&&typeof d.page==='number'?d.page:0)).catch(()=>cb(0));}catch(e){cb(0);}}
function setupPageObserver(){
  var container=document.getElementById('pdf-container'),wrap=document.getElementById('pdf-pages-wrap');
  if(!container||!wrap)return;
  var canvases=wrap.querySelectorAll('.pdf-canvas-el');if(!canvases.length)return;
  if(pageObserver){try{pageObserver.disconnect();}catch(e){}pageObserver=null;}
  pageObserver=new IntersectionObserver(entries=>{
    var best=null,bestRatio=-1;
    entries.forEach(en=>{if(en.isIntersecting&&en.intersectionRatio>bestRatio){bestRatio=en.intersectionRatio;best=en.target;}});
    if(best){var idx=parseInt(best.getAttribute('data-page-index'),10);if(!isNaN(idx))saveLastPage(idx);}
  },{root:container,rootMargin:'0px',threshold:[0,0.1,0.5,0.9,1.0]});
  canvases.forEach((c,i)=>{c.setAttribute('data-page-index',i);pageObserver.observe(c);});
}
function scrollToPageIndex(pageIdx){
  var wrap=document.getElementById('pdf-pages-wrap'),container=document.getElementById('pdf-container');
  if(!wrap||!container)return;
  var canvases=wrap.querySelectorAll('.pdf-canvas-el');if(!canvases.length)return;
  if(pageIdx>=canvases.length)pageIdx=canvases.length-1;if(pageIdx<0)pageIdx=0;
  var target=canvases[pageIdx];if(!target)return;
  try{target.scrollIntoView({block:'start',behavior:'auto'});}catch(e){}
  setTimeout(()=>{try{container.scrollTop=target.offsetTop;}catch(e){}},50);
  setTimeout(()=>{try{container.scrollTop=target.offsetTop;}catch(e){}},300);
}
function setPdfMode(mode){document.body.classList.toggle('pdf-night',mode==='night');var bd=document.getElementById('btn-day'),bn=document.getElementById('btn-night');if(bd)bd.classList.toggle('active',mode!=='night');if(bn)bn.classList.toggle('active',mode==='night');try{localStorage.setItem('tarxon_pdf_mode',mode);}catch(e){}}
function loadPdfMode(){var m='day';try{m=localStorage.getItem('tarxon_pdf_mode')||'day';}catch(e){}setPdfMode(m);}
function downloadPdf(){if(!currentPdfUrl)return;showCopyToast('⬇️ PDF yuklab olinmoqda...');var dlUrl=currentPdfUrl+(currentPdfUrl.indexOf('?')>=0?'&':'?')+'download=1';try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openLink){window.Telegram.WebApp.openLink(dlUrl);}else{window.open(dlUrl,'_blank');}}catch(e){}}
async function openPdfInApp(title,url){
  currentPdfUrl=url;currentZoom=1;currentVisiblePage=0;pdfIsOpen=true;
  try{localStorage.setItem('tarxon_lastpdf_name_'+ui,title);}catch(e){}
  document.getElementById('pdf-title').innerText=title;
  switchPage('pdf');loadPdfMode();
  var container=document.getElementById('pdf-container'),wrap=document.getElementById('pdf-pages-wrap');
  if(wrap.querySelector('.pdf-canvas-el')&&wrap.getAttribute('data-pdf-url')===url){restoreLastPageFromServer(p=>{if(p>0)scrollToPageIndex(p);});return;}
  wrap.setAttribute('data-pdf-url',url);
  wrap.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">PDF yuklanmoqda...</div>';
  if(!window.pdfjsLib){wrap.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">PDF.js yuklanmadi</div>';return;}
  try{
    var pdf=await pdfjsLib.getDocument(url).promise;
    wrap.innerHTML='';
    var cw=container.clientWidth||window.innerWidth;
    var dpr=Math.min(window.devicePixelRatio||1,2);if(dpr<1.5)dpr=1.5;
    var first=await pdf.getPage(1);
    var bv=first.getViewport({scale:1});
    var cssScale=(cw-20)/bv.width,renderScale=cssScale*dpr;
    var pageSlots=new Array(pdf.numPages);
    var firstViewport=first.getViewport({scale:renderScale});
    for(var n=1;n<=pdf.numPages;n++){
      var slot=document.createElement('div');
      slot.style.width=(firstViewport.width/dpr)+'px';
      slot.style.height=(firstViewport.height/dpr)+'px';
      slot.style.margin='0 auto 12px';
      pageSlots[n-1]=slot;
      wrap.appendChild(slot);
    }
    var nextPage=1;
    async function renderWorker(){
      while(true){
        var pageNumber=nextPage++;
        if(pageNumber>pdf.numPages)return;
        var page=pageNumber===1?first:await pdf.getPage(pageNumber);
        var viewport=page.getViewport({scale:renderScale});
        var canvas=document.createElement('canvas');canvas.className='pdf-canvas-el';
        canvas.width=viewport.width;canvas.height=viewport.height;
        canvas.style.width=(viewport.width/dpr)+'px';canvas.style.height=(viewport.height/dpr)+'px';
        canvas.setAttribute('data-base-width',viewport.width/dpr);
        canvas.setAttribute('data-base-height',viewport.height/dpr);
        canvas.setAttribute('data-page-index',pageNumber-1);
        pageSlots[pageNumber-1].replaceWith(canvas);
        await page.render({canvasContext:canvas.getContext('2d'),viewport:viewport}).promise;
        if(page!==first&&page.cleanup)page.cleanup();
      }
    }
    await Promise.all(Array.from({length:Math.min(3,pdf.numPages)},()=>renderWorker()));
    if(first.cleanup)first.cleanup();
    setupZoom();setupPageObserver();
    restoreLastPageFromServer(p=>{if(p>0)scrollToPageIndex(p);});
  }catch(e){wrap.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">PDF yuklab bo‘lmadi</div>';}
}
function setupZoom(){
  var container=document.getElementById('pdf-container'),wrap=document.getElementById('pdf-pages-wrap');
  var canvases=wrap.querySelectorAll('.pdf-canvas-el'),zoomInfo=document.getElementById('zoom-info');
  var initDist=0,initZoom=1,isPinch=false,tx=0,ty=0,moved=false;
  function dist(a,b){var dx=a.clientX-b.clientX,dy=a.clientY-b.clientY;return Math.sqrt(dx*dx+dy*dy);}
  function applyZoom(z){
    currentZoom=Math.max(0.5,Math.min(3,z));
    canvases.forEach(c=>{var bw=parseFloat(c.getAttribute('data-base-width'))||c.width/(window.devicePixelRatio||1);var bh=parseFloat(c.getAttribute('data-base-height'))||c.height/(window.devicePixelRatio||1);c.style.width=(bw*currentZoom)+'px';c.style.height=(bh*currentZoom)+'px';});
    zoomInfo.style.display='block';zoomInfo.textContent=Math.round(currentZoom*100)+'%';
  }
  container.addEventListener('touchstart',e=>{
    if(e.touches.length===2){isPinch=true;moved=true;initDist=dist(e.touches[0],e.touches[1]);initZoom=currentZoom;e.preventDefault();}
    else if(e.touches.length===1){tx=e.touches[0].clientX;ty=e.touches[0].clientY;moved=false;}
  },{passive:false});
  container.addEventListener('touchmove',e=>{
    if(e.touches.length===2&&isPinch){applyZoom(initZoom*(dist(e.touches[0],e.touches[1])/initDist));e.preventDefault();}
    else if(e.touches.length===1){if(Math.abs(e.touches[0].clientX-tx)>10||Math.abs(e.touches[0].clientY-ty)>10)moved=true;}
  },{passive:false});
  container.addEventListener('touchend',e=>{
    if(isPinch){if(e.touches.length<2)isPinch=false;return;}
    if(e.touches.length===0){if(!moved&&e.target.closest&&e.target.closest('.pdf-canvas-el'))document.body.classList.toggle('pdf-fullscreen');setTimeout(()=>{zoomInfo.style.display='none';},1200);}
  },{passive:true});
}
function closePdf(){
  if(currentPdfUrl){saveLastPageToServer(currentPdfUrl,currentVisiblePage);saveLastPageLocal(currentPdfUrl,currentVisiblePage);}
  if(pageObserver){try{pageObserver.disconnect();}catch(e){}pageObserver=null;}
  var wrap=document.getElementById('pdf-pages-wrap');
  if(wrap){wrap.innerHTML='';wrap.removeAttribute('data-pdf-url');}
  currentPdfUrl=null;currentZoom=1;pdfIsOpen=false;
  document.body.classList.remove('pdf-fullscreen','pdf-landscape');
  switchPage('guides');
}

var guidesData=folderNames.map(n=>({name:n,icon:'📜'}));
var testsData=folderNames.map(n=>({name:n,icon:''}));
var testBooks = __TEST_BOOKS__;
var currentBook=null,currentTopicIndex=0,currentIndex=0,answers=[];
var attempts={};
try{attempts=JSON.parse(localStorage.getItem('tarxon_attempts')||'{}');}catch(e){attempts={};}

function loadAttemptsFromServer(){
  fetch('/get-attempts?user_id='+encodeURIComponent(ui))
    .then(r=>r.json())
    .then(d=>{
      var serverData=(d&&d.attempts)?d.attempts:null;
      if(serverData&&Object.keys(serverData).length>0){
        attempts=serverData;
        try{localStorage.setItem('tarxon_attempts',JSON.stringify(attempts));}catch(e){}
      }
      if(document.getElementById('page-tests').classList.contains('active'))renderTestFolderStats();
      if(document.getElementById('page-home').classList.contains('active'))updateHomePage();
    }).catch(()=>{});
}

function shuffleArray(arr){var a=arr.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}
var currentQuestions=[];
function switchPage(id){document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));var p=document.getElementById('page-'+id);if(p)p.classList.add('active');window.scrollTo(0,0);}
function saveTestBookToServer(bookName){try{var payload=JSON.stringify({user_id:ui,book:bookName||''});fetch('/save-book',{method:'POST',headers:{'Content-Type':'application/json'},body:payload,keepalive:true}).catch(()=>{});}catch(e){}try{localStorage.setItem('tarxon_lastbook_'+ui,bookName||'');}catch(e){}}
function restoreTestBookFromServer(cb){try{fetch('/get-book?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>cb(d&&d.book?d.book:null)).catch(()=>{try{cb(localStorage.getItem('tarxon_lastbook_'+ui)||null);}catch(e){cb(null);}});}catch(e){try{cb(localStorage.getItem('tarxon_lastbook_'+ui)||null);}catch(err){cb(null);}}}

function openBook(bookName){
  if(!isGold&&bookName!==FREE_BOOK){showLockAlert();return;}
  currentBook=bookName;activeTestBook=bookName;testIsOpen=true;saveTestBookToServer(bookName);
  var topics=testBooks[bookName]||[];
  document.getElementById('topics-title').innerText=bookName;
  document.getElementById('topics-count').innerText=topics.length+' mavzu';
  var list=document.getElementById('topics-list');list.innerHTML='';
  if(!topics.length)list.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">Bu kitob uchun testlar hali kiritilmagan.</div>';
  topics.forEach((topic,idx)=>{
    var list2=attempts[bookName+'_'+idx]||[], pct=list2.length?list2[list2.length-1].pct:0;
    var color=pct>=70?'#22C55E':pct>=40?'#E5B84B':'#EF4444';
    var bmKey=bookmarkKeyForTopic(bookName,idx), isSaved=!!userBookmarks[bmKey];
    var div=document.createElement('div');div.className='topic-item';
    var top=document.createElement('div');top.className='topic-top';
    var ico=document.createElement('span');ico.className='topic-icon';ico.textContent='📝';
    var info=document.createElement('div');info.style.cssText='flex:1;min-width:0';
    var title=document.createElement('div');title.className='topic-name';title.textContent=topic.title||'Nomsiz mavzu';
    var count=document.createElement('div');count.className='topic-count';count.textContent=(topic.questions||[]).length+' savol';
    info.appendChild(title);info.appendChild(count);
    var save=document.createElement('button');save.type='button';save.className='bm-btn'+(isSaved?' saved':'');save.setAttribute('data-bm-key',bmKey);save.textContent=isSaved?'❤️':'🤍';
    save.title=isSaved?'Saqlanganlardan olib tashlash':'Saqlanganlarga qo\'shish';
    save.onclick=function(e){e.stopPropagation();toggleBookmark('topic',bmKey,topic.title||'Nomsiz mavzu',{book:bookName,idx:idx});};
    top.appendChild(ico);top.appendChild(info);top.appendChild(save);
    var progress=document.createElement('div');progress.className='topic-progress';
    var progressTop=document.createElement('div');progressTop.className='topic-progress-top';
    var pctEl=document.createElement('div');pctEl.className='topic-progress-pct';pctEl.style.color=color;pctEl.textContent=pct+'%';progressTop.appendChild(pctEl);
    var bar=document.createElement('div');bar.className='topic-progress-bar';
    var fill=document.createElement('div');fill.className='topic-progress-fill';fill.style.width=pct+'%';fill.style.background=color;bar.appendChild(fill);
    progress.appendChild(progressTop);progress.appendChild(bar);
    div.appendChild(top);div.appendChild(progress);
    div.onclick=function(){openIntro(idx);};list.appendChild(div);
  });
  switchPage('topics');
}
function openIntro(idx){
  currentTopicIndex=idx; var topic=testBooks[currentBook][idx], prev=attempts[currentBook+'_'+idx]||[];
  document.getElementById('intro-title').innerText=topic.title;
  document.getElementById('intro-meta').innerText='📋 '+topic.questions.length+' savol · ⏱ Vaqtsiz';
  document.getElementById('start-btn').innerText=prev.length?'↻ Qayta ishlash':'▷ Boshlash';
  switchPage('test-intro');
}
function startTopic(){
  var qs=testBooks[currentBook][currentTopicIndex].questions;
  if(!qs||!qs.length){alert('Test savollari topilmadi');return;}
  currentQuestions=shuffleArray(qs.map((q,i)=>({q,origIdx:i}))).map(({q,origIdx})=>{
    var optIndexed=q.options.map((t,i)=>({text:t,origIndex:i})), shuf=shuffleArray(optIndexed), newOpts=[], newCorrect=-1;
    shuf.forEach((o,i)=>{ newOpts.push(o.text); if(o.origIndex===q.correct) newCorrect=i; });
    return {q:q.q,options:newOpts,correct:newCorrect,explain:q.explain||'',orig_q_idx:origIdx};
  });
  currentIndex=0;answers=currentQuestions.map(()=>null); switchPage('test-run');showQuestion();
}
function showQuestion(){
  var q=currentQuestions[currentIndex],total=currentQuestions.length;
  document.getElementById('test-progress').innerText='Savol '+(currentIndex+1)+' / '+total;
  var marked=answers.filter(a=>a!==null).length;
  document.getElementById('test-marked').innerText=marked+'/'+total+' belgilandi';
  document.getElementById('test-progress-fill').style.width=((currentIndex+1)/total*100)+'%';
  document.getElementById('test-question').innerText=q.q;
  var opts=document.getElementById('test-options');opts.innerHTML='';
  var letters=['A','B','C','D'];
  q.options.forEach((opt,i)=>{
    var btn=document.createElement('button');
    btn.className='opt-btn'+(answers[currentIndex]===i?' selected':'');
    btn.innerHTML='<span class="opt-letter">'+letters[i]+'</span><span>'+escapeHtml(opt)+'</span>';
    btn.onclick=()=>{answers[currentIndex]=i;showQuestion();}; opts.appendChild(btn);
  });
  var nb=document.getElementById('btn-next-q'); if(nb)nb.style.display=(currentIndex>=total-1)?'none':'block';
}
function nextQuestion(){if(currentIndex<currentQuestions.length-1){currentIndex++;showQuestion();}else finishTest();}
function prevQuestion(){if(currentIndex>0){currentIndex--;showQuestion();}}
function askFinishTest(){document.getElementById('confirm-finish')?.classList.add('show');}
function cancelFinishTest(){document.getElementById('confirm-finish')?.classList.remove('show');}
function confirmFinishTest(){document.getElementById('confirm-finish')?.classList.remove('show');finishTest();}

function finishTest(){
  if(!currentQuestions.length)return;
  var correct=0,wrong=0,unanswered=0;
  currentQuestions.forEach((q,i)=>{
    if(answers[i]===null) unanswered++;
    else if(answers[i]===q.correct) correct++;
    else { wrong++; saveWrongAnswer(q.orig_q_idx); }
  });
  var pct=Math.round(correct/currentQuestions.length*100), key=currentBook+'_'+currentTopicIndex;
  if(!attempts[key])attempts[key]=[];
  var newAttempt={date:new Date().toLocaleDateString('uz-UZ'),pct:pct,correct:correct,wrong:wrong,unanswered:unanswered,total:currentQuestions.length,answers:answers.slice(),ts:Date.now()};
  attempts[key].push(newAttempt);
  try{localStorage.setItem('tarxon_attempts',JSON.stringify(attempts));}catch(e){}
  fetch('/save-attempt',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,key:key,attempt:newAttempt})}).catch(()=>{});
  switchPage('result');
  document.getElementById('result-pct').innerText=pct+'%';
  var circle=document.getElementById('result-fill'),circ=2*Math.PI*68;
  circle.style.strokeDasharray=circ;circle.style.strokeDashoffset=circ*(1-pct/100);
  circle.style.stroke=pct>=70?'#22C55E':pct>=40?'#E5B84B':'#EF4444';
  document.getElementById('result-sub').innerText=testBooks[currentBook][currentTopicIndex].title;
  document.getElementById('res-correct').innerText=correct; document.getElementById('res-wrong').innerText=wrong; document.getElementById('res-unanswered').innerText=unanswered;
  document.getElementById('result-title').innerText=pct>=70?'Ajoyib natija! 🎉':pct>=40?'Yaxshi, davom eting 👍':'Yana mashq qilish kerak 💪';
}
function saveWrongAnswer(origQIdx){ fetch('/save-wrong',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,book:currentBook,topic_idx:currentTopicIndex,q_idx:origQIdx})}).catch(()=>{}); }
function retryTest(){startTopic();}
function goBackToTests(){activeTestBook=null;testIsOpen=false;saveTestBookToServer('');switchPage('tests');}
function goBackToTopics(){switchPage('topics');}
function goBackToIntro(){switchPage('test-intro');}
function goBackToResult(){switchPage('result');}

function openResultsList(){
  var list=attempts[currentBook+'_'+currentTopicIndex]||[],box=document.getElementById('attempts-list');box.innerHTML='';
  if(!list.length)box.innerHTML='<div style="color:#8A94A6;text-align:center;padding:30px">Hali urinishlar yo‘q</div>';
  for(var i=list.length-1;i>=0;i--){
    (function(a,idx){
      var div=document.createElement('div');div.className='attempt-item';
      var cls=a.pct>=70?'high':a.pct>=40?'mid':'low';
      div.innerHTML='<div class="attempt-top"><span class="attempt-badge '+cls+'">'+a.pct+'%</span><span>›</span></div><div class="attempt-name">'+(idx+1)+'-urinish</div><div class="attempt-meta">📅 '+a.date+' · 🎯 '+a.correct+'/'+a.total+' ball</div>';
      div.onclick=()=>openReviewAttempt(a);box.appendChild(div);
    })(list[i],i);
  }
  switchPage('attempts');
}
var reviewAnswers=null;
function openReview(){var list=attempts[currentBook+'_'+currentTopicIndex]||[];reviewAnswers=list.length?list[list.length-1].answers:answers;showReview();switchPage('review');}
function openReviewAttempt(attempt){reviewAnswers=attempt.answers;showReview();switchPage('review');}
function showReview(){
  var qs=currentQuestions,box=document.getElementById('review-list');box.innerHTML='';
  var letters=['A','B','C','D'];
  qs.forEach((q,idx)=>{
    var userAns=reviewAnswers?reviewAnswers[idx]:null, isCorrect=userAns===q.correct, isUnanswered=userAns===null;
    var statusClass=isUnanswered?'unanswered':(isCorrect?'correct':'wrong'), statusText=isUnanswered?'Javobsiz':(isCorrect?'✓ To‘g‘ri':'✕ Xato');
    var card=document.createElement('div');card.className='review-card';
    card.innerHTML='<div class="review-q-num"><span>'+(idx+1)+'-savol</span><span class="review-status '+statusClass+'">'+statusText+'</span></div><div class="review-q-text"></div>';
    card.querySelector('.review-q-text').textContent=q.q;
    q.options.forEach((opt,oi)=>{
      var cls=!isUnanswered?(oi===q.correct?'correct':(oi===userAns&&!isCorrect?'wrong':'')):(oi===q.correct?'correct':'');
      var row=document.createElement('div');row.className='review-opt '+cls;
      row.innerHTML='<span class="letter">'+letters[oi]+'</span><span></span>';
      row.querySelector('span:last-child').textContent=opt; card.appendChild(row);
    });
    var ex=document.createElement('div');ex.className='review-explain';ex.innerHTML='<b>Izoh: </b>'+(q.explain||'Izoh mavjud emas.');
    card.appendChild(ex);box.appendChild(card);
  });
  if(!box.innerHTML)box.innerHTML='<div style="color:#8A94A6;text-align:center;padding:30px">Savollar yo‘q!</div>';
}

var currentUserStatus={status:'FREE',expires:0,days_left:0,streak:0,best_streak:0};
function updateProfileStatus(){
  var pill=document.getElementById('profile-status-pill'),subInfo=document.getElementById('profile-sub-info');
  var st=currentUserStatus.status,days=currentUserStatus.days_left; isGold=(st==='GOLD');
  if(pill){if(st==='GOLD'){pill.className='status-pill gold';pill.textContent='STATUS: 👑 GOLD';}else{pill.className='status-pill free';pill.textContent='STATUS: 🔓 FREE';}}
  if(subInfo){if(st==='GOLD'&&days>0){subInfo.style.display='inline-flex';subInfo.className='sub-info '+(days>=30?'green':(days>3?'gold':'red'));subInfo.textContent=(days<=3?'⚠️ ':'📅 ')+'Obuna: '+days+' kun qoldi'+(days<=3?'!':'');}else subInfo.style.display='none';}
  var streakPill=document.getElementById('profile-streak');
  if(streakPill){var s=currentUserStatus.streak||0;if(s>0){streakPill.style.display='inline-flex';document.getElementById('streak-count').textContent=s;}else streakPill.style.display='none';}
  renderFolders('guides-grid',guidesData,false); renderFolders('tests-grid',testsData,true); renderTestFolderStats();
}
function updateExpireBanner(){var banner=document.getElementById('expire-banner'),text=document.getElementById('expire-banner-text');if(!banner)return;var st=currentUserStatus.status,days=currentUserStatus.days_left;if(st==='GOLD'&&days>0&&days<=3){banner.classList.add('show');if(text)text.textContent='Obunangiz tugashiga '+days+' kun qoldi! Statusni yangilang.';}else banner.classList.remove('show');}
function checkStreakMilestone(streak){
  if(!streak)return; var milestones=[3,7,14,30,60,100]; if(milestones.indexOf(streak)===-1)return;
  var key='tarxon_streak_shown_'+streak; try{if(localStorage.getItem(key)==='1')return;localStorage.setItem(key,'1');}catch(e){return;}
  showCopyToast('🔥 '+streak+' kun ketma-ket o\'qidingiz!');
}
function refreshUserStatus(){
  fetch('/get-user-status?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(data=>{
    if(data){
      currentUserStatus={status:data.status||'FREE',expires:data.expires||0,days_left:data.days_left||0,streak:data.streak||0,best_streak:data.best_streak||0};
      updateProfileStatus();updateExpireBanner();checkStreakMilestone(currentUserStatus.streak);
    }
  }).catch(()=>{});
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden){refreshUserStatus();loadAttemptsFromServer();loadBookmarks();}});
window.addEventListener('focus',refreshUserStatus);

function openSupport(){try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openTelegramLink)window.Telegram.WebApp.openTelegramLink('https://t.me/TARIXON_BEK');else window.open('https://t.me/TARIXON_BEK','_blank');}catch(e){}}
function shareApp(){var url='https://t.me/tarixonbot',text='Buyuk o‘tmish, yorqin kelajak!',shareUrl='https://t.me/share/url?url='+encodeURIComponent(url)+'&text='+encodeURIComponent(text);try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openTelegramLink)window.Telegram.WebApp.openTelegramLink(shareUrl);else window.open(shareUrl,'_blank');}catch(e){}}
var copyToastTimer=null;
function showCopyToast(text){var toast=document.getElementById('copy-toast');if(!toast)return;toast.textContent=text||'✅ Nusxa olindi!';toast.classList.add('show');if(copyToastTimer)clearTimeout(copyToastTimer);copyToastTimer=setTimeout(()=>toast.classList.remove('show'),2200);}
function fallbackCopy(text,cb){try{var ta=document.createElement('textarea');ta.value=text;ta.style.position='fixed';ta.style.left='-9999px';ta.style.top='0';document.body.appendChild(ta);ta.focus();ta.select();var ok=document.execCommand('copy');document.body.removeChild(ta);if(cb)cb(ok);}catch(e){if(cb)cb(false);}}
function copyCardNumber(){var num='4073420083937080';function onCopied(){showCopyToast('✅ Nusxa olindi!');try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.HapticFeedback)window.Telegram.WebApp.HapticFeedback.notificationOccurred('success');}catch(e){}}try{if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(num).then(onCopied).catch(()=>fallbackCopy(num,onCopied));else fallbackCopy(num,onCopied);}catch(e){fallbackCopy(num,onCopied);}}
function openReceiptUpload(){var text=encodeURIComponent("Salom! 👑 GOLD status (100 000 so'm) uchun chek yubormoqchiman.\nID: "+ui+"\nIsm: "+un);var url="https://t.me/TARIXON_BEK?text="+text;try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openTelegramLink)window.Telegram.WebApp.openTelegramLink(url);else window.open(url,'_blank');}catch(e){}}

var HISTORY_DATES_CLIENT = __HISTORY_DATES__;
var HISTORY_FACTS_CLIENT = __HISTORY_FACTS__;
var HISTORY_QUOTES_CLIENT = __HISTORY_QUOTES__;

var dailyHistoryQuestionPool=null;
function loadTodayHistory(){
  var now=new Date(), uzb=new Date(now.getTime()+5*3600*1000);
  var mm=String(uzb.getUTCMonth()+1).padStart(2,'0'), dd=String(uzb.getUTCDate()).padStart(2,'0');
  var key=mm+'-'+dd, events=HISTORY_DATES_CLIENT[key]||[];
  var start=new Date(Date.UTC(uzb.getUTCFullYear(),0,0)), doy=Math.floor((uzb-start)/86400000);
  renderTodayHistory({date:key,events:events,fact:HISTORY_FACTS_CLIENT[doy%HISTORY_FACTS_CLIENT.length],quote:HISTORY_QUOTES_CLIENT[doy%HISTORY_QUOTES_CLIENT.length]});
}
function renderTodayHistory(d){
  var card=document.getElementById('home-history-card');if(!card)return;
  var events=d&&d.events?d.events:[], fact=d?d.fact:null, quote=d?d.quote:null;
  if(!events.length&&!fact){card.style.display='none';return;}
  card.style.display='block'; document.getElementById('hdc-date').textContent=formatDateUz(d.date||'');
  var box=document.getElementById('hdc-events');box.innerHTML='';
  if(events.length){
    events.forEach(e=>{ var row=document.createElement('div');row.className='hdc-event'; var y=document.createElement('span');y.className='year';y.textContent=e.year?e.year:'—'; var t=document.createElement('span');t.textContent=e.text; row.appendChild(y);row.appendChild(t);box.appendChild(row); });
  }else if(fact){
    var f=document.createElement('div');f.className='hdc-fact';f.textContent='💡 '+fact;box.appendChild(f);
    if(quote){var q=document.createElement('div');q.className='hdc-quote';q.textContent='“'+quote+'”';box.appendChild(q);}
  }
  // Kunlik mini-savol: javob serverda foydalanuvchi va kun bo‘yicha saqlanadi.
  try{
    if(!dailyHistoryQuestionPool){dailyHistoryQuestionPool=[];Object.keys(testBooks||{}).forEach(function(book){(testBooks[book]||[]).forEach(function(topic,ti){(topic.questions||[]).forEach(function(question){if(question&&Array.isArray(question.options)&&question.options.length)dailyHistoryQuestionPool.push({book:book,idx:ti,q:question});});});});}
    var pool=dailyHistoryQuestionPool;
    if(pool.length){
      var dayNo=Math.floor(Date.now()/86400000),item=pool[dayNo%pool.length];
      var quiz=document.createElement('div');quiz.style.cssText='margin-top:12px;padding-top:12px;border-top:1px solid rgba(138,148,166,.18)';
      var head=document.createElement('div');head.className='hdc-title';head.textContent='🧠 KUNLIK MINI-SAVOL';head.style.marginBottom='8px';quiz.appendChild(head);
      var questionText=document.createElement('div');questionText.style.cssText='font-size:13px;font-weight:700;line-height:1.45;margin-bottom:8px';questionText.textContent=item.q.q||'Savol';quiz.appendChild(questionText);
      var buttons=[];
      function showDailyAnswer(saved){
        buttons.forEach(function(b,index){b.disabled=true;b.style.opacity='.85';if(index===Number(saved.answer)){b.style.borderColor=saved.correct?'#22C55E':'#EF4444';b.style.color=saved.correct?'#22C55E':'#EF4444';b.textContent+='  '+(saved.correct?'✓':'✕');}else if(index===Number(item.q.correct)){b.style.borderColor='#22C55E';b.style.color='#22C55E';}});
        var note=document.createElement('div');note.style.cssText='font-size:12px;margin-top:7px;color:'+(saved.correct?'#22C55E':'#E5B84B');note.textContent=saved.correct?'✅ Javobingiz saqlangan — to‘g‘ri!':'📖 Javobingiz saqlangan. To‘g‘ri javob: '+(item.q.options[Number(item.q.correct)]||'');quiz.appendChild(note);
      }
      item.q.options.forEach(function(option,index){var btn=document.createElement('button');btn.type='button';btn.textContent=String.fromCharCode(65+index)+'. '+option;btn.style.cssText='display:block;width:100%;text-align:left;padding:9px 11px;margin:5px 0;border-radius:10px;border:1px solid #2A3448;background:#1B2338;color:#fff;font-size:12px';btn.onclick=function(){if(btn.dataset.done)return;buttons.forEach(function(b){b.disabled=true;});var correct=Number(item.q.correct)===index;fetch('/daily-answer',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,day:dayNo,answer:index,correct:correct})}).then(function(r){if(!r.ok)throw new Error('save');return r.json();}).then(function(d){if(d.ok){showDailyAnswer({answer:index,correct:correct});}else{buttons.forEach(function(b){b.disabled=false;});showCopyToast('❌ Javobni saqlab bo‘lmadi');}}).catch(function(){buttons.forEach(function(b){b.disabled=false;});showCopyToast('❌ Internetni tekshiring va qayta urinib ko‘ring');});};buttons.push(btn);quiz.appendChild(btn);});
      box.appendChild(quiz);
      fetch('/daily-answer?user_id='+encodeURIComponent(ui)+'&day='+dayNo).then(function(r){if(!r.ok)throw new Error('load');return r.json();}).then(function(d){if(d.answered)showDailyAnswer(d);}).catch(function(){});
    }
  }catch(e){}
}
function formatDateUz(md){
  if(!md)return ''; var parts=md.split('-');if(parts.length!==2)return md;
  var m=parseInt(parts[0],10),d=parseInt(parts[1],10);
  var months=['yanvar','fevral','mart','aprel','may','iyun','iyul','avgust','sentabr','oktabr','noyabr','dekabr'];
  return d+' '+months[m-1];
}
function escapeHtml(text){if(text===null||text===undefined)return '';var div=document.createElement('div');div.textContent=String(text);return div.innerHTML;}

function openLeaderboard(){
  showPage('leaderboard',document.querySelectorAll('.nav-item')[3]);
  var box=document.getElementById('leaderboard-list');box.innerHTML='<div style="text-align:center;padding:30px;color:var(--text-gray)">Yuklanmoqda...</div>';
  fetch('/get-leaderboard?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>{renderLeaderboard(d.leaderboard||[],d.my_rank,d.my_score);}).catch(()=>{box.innerHTML='<div style="text-align:center;padding:30px;color:var(--text-gray)">Yuklab bo\'lmadi</div>';});
}
function renderLeaderboard(list,myRank,myScore){
  var box=document.getElementById('leaderboard-list');box.innerHTML='';
  if(!list.length){box.innerHTML='<div style="text-align:center;padding:30px;color:var(--text-gray)">Hozircha reyting bo\'sh. Kamida 3 ta test ishlang!</div>';return;}
  list.forEach((u,idx)=>{
    var isMe=String(u.uid)===String(ui), medal=idx===0?'🥇':idx===1?'🥈':idx===2?'🥉':(idx+1)+'.';
    var div=document.createElement('div');div.className='lb-item'+(isMe?' me':'');
    div.innerHTML='<div class="lb-rank">'+medal+'</div><div class="lb-info"><div class="lb-name">'+escapeHtml(u.name)+(isMe?' <span class="lb-you">(siz)</span>':'')+'</div><div class="lb-stats">'+u.attempts+' ta test · o\'rtacha '+u.avg+'%</div></div><div class="lb-avg">'+u.avg+'%</div>';
    box.appendChild(div);
  });
  if(myRank&&myRank>10&&myScore){
    var sep=document.createElement('div');sep.style.cssText='text-align:center;color:var(--text-gray);font-size:12px;margin:10px 0';sep.textContent='...';box.appendChild(sep);
    var meDiv=document.createElement('div');meDiv.className='lb-item me';
    meDiv.innerHTML='<div class="lb-rank">'+myRank+'.</div><div class="lb-info"><div class="lb-name">'+escapeHtml(myScore.name)+' <span class="lb-you">(siz)</span></div><div class="lb-stats">'+myScore.attempts+' ta test · o\'rtacha '+myScore.avg+'%</div></div><div class="lb-avg">'+myScore.avg+'%</div>';
    box.appendChild(meDiv);
  }
  var countEl=document.getElementById('lb-count');if(countEl)countEl.textContent=list.length+' o\'quvchi';
}

var personalPlanCacheAt=0;
function loadPersonalPlan(){
  if(Date.now()-personalPlanCacheAt<120000)return;personalPlanCacheAt=Date.now();
  var card=document.getElementById('daily-plan-card'),box=document.getElementById('daily-plan-content');if(!card||!box||!ui||ui==='0')return;
  fetch('/learning-plan?user_id='+encodeURIComponent(ui)).then(r=>{if(!r.ok)throw new Error('plan');return r.json();}).then(d=>{
    var tasks=d.tasks||[];card.style.display='block';box.innerHTML='';
    if(!tasks.length){box.innerHTML='<div class="daily-plan-task">🌱 Bugun 10 ta savol yeching va yangi mavzu bilan tanishing. Reja natijalaringizga qarab yangilanadi.</div>';return;}
    tasks.forEach(t=>{var row=document.createElement('div');row.className='daily-plan-task';var tag=document.createElement('span');tag.className='plan-tag';tag.textContent=t.kind==='weak'?'MUSTAHKAMLASH':'DAVOM ETISH';var body=document.createElement('span');body.textContent=t.title+' · '+t.reason;row.append(tag,body);row.onclick=function(){if(t.book&&Number.isInteger(t.idx)){if(!isGold&&t.book!==FREE_BOOK){showLockAlert();return;}currentBook=t.book;openIntro(t.idx);}};box.appendChild(row);});
  }).catch(()=>{card.style.display='none';});
}
function continueLastTest(){
  restoreTestBookFromServer(function(book){if(book&&testBooks[book]){if(!isGold&&book!==FREE_BOOK){showLockAlert();return;}currentBook=book;activeTestBook=book;testIsOpen=true;openBook(book);}else{showPage('tests',document.querySelectorAll('.nav-item')[2]);}});
}
function openAdminPanel(){
  showPage('profile',document.querySelectorAll('.nav-item')[3]);
  var old=document.getElementById('admin-panel-content');if(old){old.remove();}
  var panel=document.createElement('div');panel.id='admin-panel-content';panel.className='history-date-card';panel.innerHTML='<div class="hdc-title">🛠️ ADMIN PANEL</div><div class="search-empty">Ma’lumotlar yuklanmoqda...</div>';
  document.getElementById('page-profile').appendChild(panel);
  fetch('/admin-overview?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>{if(!d.ok)throw new Error('admin');panel.innerHTML='<div class="hdc-title">🛠️ ADMIN PANEL · jonli ko‘rsatkichlar</div><div class="admin-metric">👥 Foydalanuvchilar <b>'+d.users+'</b></div><div class="admin-metric">📝 Test urinishlari <b>'+d.attempts+'</b></div><div class="admin-metric">🔖 Saqlangan elementlar <b>'+d.bookmarks+'</b></div><div class="admin-metric">💎 GOLD foydalanuvchilar <b>'+d.gold+'</b></div><div class="hdc-quote">Hisoblash serverda cheklangan hajmda bajariladi.</div>';}).catch(()=>{panel.innerHTML='<div class="hdc-title">🛠️ ADMIN PANEL</div><div class="search-empty">Ruxsat yo‘q yoki ma’lumot olinmadi.</div>';});
}
function updateHomePage(){
  var lastPdfName=null;try{lastPdfName=localStorage.getItem('tarxon_lastpdf_name_'+ui);}catch(e){}
  var agt=document.getElementById('home-active-guide-title');if(agt)agt.innerText=(lastPdfName&&guidePdfs[lastPdfName])?lastPdfName:"6-Qadimgi dunyo tarixi 2022";
  updateExpireBanner(); loadTodayHistory(); loadPersonalPlan();
}
function continueLastPdf(){
  var lastPdfName=null;try{lastPdfName=localStorage.getItem('tarxon_lastpdf_name_'+ui);}catch(e){}
  var name=(lastPdfName&&guidePdfs[lastPdfName])?lastPdfName:"6-Qadimgi dunyo tarixi 2022", pdfFile=guidePdfs[name];
  if(!pdfFile){showPage('guides',document.querySelectorAll('.nav-item')[1]);return;}
  openPdfInApp(name,window.location.origin+'/pdf/'+encodeURIComponent(pdfFile));
}

renderFolders('guides-grid',guidesData,false); renderFolders('tests-grid',testsData,true);
loadPdfMode();updateHomePage();renderTestFolderStats();updateProfileStatus();
Promise.all([refreshUserStatus(),loadAttemptsFromServer(),loadBookmarks()]).catch(()=>{});
initSearch();
restoreTestBookFromServer(bookName=>{if(bookName&&testBooks[bookName]){activeTestBook=bookName;testIsOpen=true;}});
</script>
</body></html>
'''

HTML_PAGE = (
    HTML_PAGE_TEMPLATE
    .replace("__GUIDE_PDFS__", json.dumps(guidePdfs, ensure_ascii=False, separators=(",", ":")))
    .replace("__TIMELINE_DATA__", json.dumps(TIMELINE_DATA, ensure_ascii=False, separators=(",", ":")))
    .replace("__TEST_BOOKS__", json.dumps(TEST_BOOKS, ensure_ascii=False, separators=(",", ":")))
    .replace("__HISTORY_DATES__", json.dumps(HISTORY_DATES, ensure_ascii=False, separators=(",", ":")))
    .replace("__HISTORY_FACTS__", json.dumps(HISTORY_FACTS, ensure_ascii=False, separators=(",", ":")))
    .replace("__HISTORY_QUOTES__", json.dumps(HISTORY_QUOTES, ensure_ascii=False, separators=(",", ":")))
    .replace("__ADMIN_ID__", str(ADMIN_ID))
)
HTML_PAGE_BYTES = HTML_PAGE.encode("utf-8")
HTML_PAGE_GZIP = gzip.compress(HTML_PAGE_BYTES, compresslevel=4)
HTML_PAGE_ETAG = '"' + hashlib.md5(HTML_PAGE_BYTES).hexdigest() + '"'

# Immutable lookup indexes: avoid repeatedly lowercasing/joining the complete test bank.
_SEARCH_INDEX = []
_DAILY_QUESTION_POOL = []
for _book_name, _topics in TEST_BOOKS.items():
    _book_l = _book_name.lower()
    for _topic_idx, _topic in enumerate(_topics):
        _topic_title = str(_topic.get("title", ""))
        _topic_search = (_topic_title.lower() + " " + _book_l)
        _topic_questions = []
        for _q_idx, _question in enumerate(_topic.get("questions", [])):
            if not isinstance(_question, dict):
                continue
            _options = _question.get("options", [])
            _q_text = str(_question.get("q", ""))
            _question_search = (_q_text.lower() + " " + " ".join(str(x).lower() for x in _options) + " " + _topic_title.lower() + " " + _book_l)
            _topic_questions.append((_q_idx, _question, _question_search))
            if isinstance(_options, list) and _options:
                _DAILY_QUESTION_POOL.append(_question)
        _SEARCH_INDEX.append((_book_name, _topic_idx, _topic, _topic_search, _topic_questions))

_leaderboard_cache = {}  # uid -> (expires_at, response_data)

BLOCKED_HTML = "<html><body style='background:#0B0F19;color:#fff;font-family:sans-serif;text-align:center;padding-top:80px'><h2>⛔ Siz TARIXON botidan chiqarilgansiz.</h2></body></html>"

async def get_http_session() -> aiohttp.ClientSession:
    global _http_session
    if _http_session is None or _http_session.closed:
        timeout = aiohttp.ClientTimeout(total=25, connect=5, sock_read=20)
        connector = aiohttp.TCPConnector(
            limit=100,
            limit_per_host=20,
            keepalive_timeout=30,
            ttl_dns_cache=300,
            enable_cleanup_closed=True,
        )
        _http_session = aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
            headers={"User-Agent": "TARIXON/1.0"},
        )
    return _http_session

async def handle_page(request: web.Request) -> web.Response:
    uid = request.query.get("id")
    if uid and is_blocked(uid):
        return web.Response(text=BLOCKED_HTML, content_type="text/html", charset="utf-8")
    if request.headers.get("If-None-Match") == HTML_PAGE_ETAG:
        return web.Response(status=304, headers={"ETag": HTML_PAGE_ETAG, "Cache-Control": "public, max-age=300, stale-while-revalidate=60"})
    headers = {"ETag": HTML_PAGE_ETAG, "Cache-Control": "public, max-age=300, stale-while-revalidate=60"}
    if "gzip" in request.headers.get("Accept-Encoding", ""):
        headers["Content-Encoding"] = "gzip"
        return web.Response(body=HTML_PAGE_GZIP, content_type="text/html", charset="utf-8", headers=headers)
    return web.Response(body=HTML_PAGE_BYTES, content_type="text/html", charset="utf-8", headers=headers)

async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="OK", content_type="text/plain")

_geojson_cache = None

async def handle_geojson_map(request: web.Request) -> web.Response:
    global _geojson_cache
    if _geojson_cache is None:
        local_topo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "countries-110m.json")
        if os.path.exists(local_topo):
            try:
                with open(local_topo, "r", encoding="utf-8") as f:
                    _geojson_cache = f.read()
            except OSError:
                _geojson_cache = None
    if _geojson_cache is not None:
        return web.Response(
            text=_geojson_cache,
            content_type="application/json",
            headers={
                "Access-Control-Allow-Origin": "*",
                "Cache-Control": "public, max-age=86400",
            },
        )
    return web.Response(status=404, text="Local TopoJSON not found")

async def handle_pdf(request: web.Request) -> web.Response:
    filename = request.match_info['filename']
    download = request.query.get("download") == "1"
    now = time.time()
    cached = _pdf_cache.get(filename)
    if cached and cached[0] > now:
        data = cached[1]
    else:
        url = f"{GUIDES_BASE_URL}/{quote(filename)}"
        session = await get_http_session()
        async with session.get(url) as resp:
            if resp.status != 200:
                return web.Response(status=404, text="PDF topilmadi")
            data = await resp.read()
        if len(_pdf_cache) >= 6:
            oldest_key = next(iter(_pdf_cache))
            _pdf_cache.pop(oldest_key, None)
        _pdf_cache[filename] = (time.time() + 1800, data)
    disposition = "attachment" if download else "inline"
    return web.Response(
        body=data,
        content_type="application/pdf",
        headers={
            "Content-Disposition": f'{disposition}; filename="{filename}"',
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "public, max-age=1800, stale-while-revalidate=300",
        },
    )

async def handle_save_page(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(data.get("user_id", "0"))
        if is_blocked(uid):
            return web.json_response({"ok": False}, status=403)
        last_pages[f"{uid}::{data.get('url','')}"] = int(data.get("page", 0))
        save_pages()
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_get_page(request: web.Request) -> web.Response:
    try:
        page = last_pages.get(f"{request.query.get('user_id','0')}::{request.query.get('url','')}", 0)
        return web.json_response({"page": page})
    except Exception:
        return web.json_response({"page": 0}, status=400)

async def handle_save_book(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(data.get("user_id", "0"))
        if is_blocked(uid):
            return web.json_response({"ok": False}, status=403)
        last_books[uid] = data.get("book", "")
        save_books()
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_get_book(request: web.Request) -> web.Response:
    try:
        return web.json_response({"book": last_books.get(str(request.query.get("user_id", "0")), "")})
    except Exception:
        return web.json_response({"book": ""}, status=400)

async def handle_get_user_status(request: web.Request) -> web.Response:
    try:
        uid = str(request.query.get("user_id", "0"))
        data = get_user_status_data(uid)
        u_info = users.get(uid, {})
        if not isinstance(u_info, dict): u_info = {}
        data["streak"] = int(u_info.get("streak", 0))
        data["best_streak"] = int(u_info.get("best_streak", 0))
        return web.json_response(data)
    except Exception:
        return web.json_response({"status": "FREE", "expires": 0, "days_left": 0, "streak": 0, "best_streak": 0}, status=400)

async def handle_register_user(request: web.Request) -> web.Response:
    try:
        uid = request.query.get("user_id", "0")
        name = request.query.get("name", "Foydalanuvchi")
        if uid and uid != "0" and not is_blocked(uid):
            register_user(uid, name)
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_save_attempt(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(data.get("user_id", "0"))
        key = data.get("key", "")
        attempt = data.get("attempt", {})
        if is_blocked(uid):
            return web.json_response({"ok": False}, status=403)
        if not uid or not key or not isinstance(attempt, dict):
            return web.json_response({"ok": False}, status=400)
        if not isinstance(attempt.get("ts"), (int, float)):
            attempt["ts"] = int(time.time() * 1000)
        u_att = attempts.get(uid, {})
        if not isinstance(u_att, dict): u_att = {}
        lst = u_att.get(key, [])
        if not isinstance(lst, list): lst = []
        lst.append(attempt)
        u_att[key] = lst
        attempts[uid] = u_att
        save_user_attempts(uid)
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_get_attempts(request: web.Request) -> web.Response:
    try:
        uid = str(request.query.get("user_id", "0"))
        data = attempts.get(uid, {})
        if not isinstance(data, dict): data = {}
        return web.json_response({"attempts": data})
    except Exception:
        return web.json_response({"attempts": {}})

async def handle_today_history(request: web.Request) -> web.Response:
    try:
        uzb_now = datetime.now(UZB_TZ)
        key = uzb_now.strftime("%m-%d")
        events = HISTORY_DATES.get(key, [])
        if not events:
            day_of_year = uzb_now.timetuple().tm_yday
            return web.json_response({
                "date": key, "events": [],
                "fact": HISTORY_FACTS[day_of_year % len(HISTORY_FACTS)],
                "quote": HISTORY_QUOTES[day_of_year % len(HISTORY_QUOTES)],
            })
        return web.json_response({"date": key, "events": events})
    except Exception as e:
        return web.json_response({"date": "", "events": [], "error": str(e)}, status=400)

async def handle_get_leaderboard(request: web.Request) -> web.Response:
    try:
        my_uid = str(request.query.get("user_id", "0"))
        cached = _leaderboard_cache.get(my_uid)
        now_mono = time.monotonic()
        if cached and cached[0] > now_mono:
            return web.json_response(cached[1])
        now_ts = int(time.time())
        cutoff = now_ts - 30 * 86400
        scores = []
        for uid, u_att in attempts.items():
            if not isinstance(u_att, dict): continue
            u_info = users.get(str(uid), {})
            if not isinstance(u_info, dict): u_info = {}
            if u_info.get("blocked"): continue
            total = total_pct = 0
            for _, lst in u_att.items():
                if not isinstance(lst, list): continue
                for a in lst:
                    if not isinstance(a, dict): continue
                    if attempt_ts(a) < cutoff: continue
                    if isinstance(a.get("pct"), (int, float)):
                        total += 1
                        total_pct += a["pct"]
            if total < 3: continue
            scores.append({"uid": str(uid), "name": u_info.get("name", "Foydalanuvchi"), "attempts": total, "avg": round(total_pct / total)})
        scores.sort(key=lambda x: (-x["avg"], -x["attempts"]))
        my_rank = my_score = None
        for i, s in enumerate(scores):
            if s["uid"] == my_uid:
                my_rank, my_score = i + 1, s
                break
        payload = {"leaderboard": scores[:10], "my_rank": my_rank, "my_score": my_score}
        _leaderboard_cache[my_uid] = (time.monotonic() + 8.0, payload)
        return web.json_response(payload)
    except Exception as e:
        return web.json_response({"leaderboard": [], "error": str(e)}, status=400)

async def handle_search(request: web.Request) -> web.Response:
    try:
        q = (request.query.get("q") or "").strip().lower()
        q = re.sub(r"\s+", " ", q)
        tokens = [x for x in q.split(" ") if x]
        result = {"topics": [], "questions": [], "pdfs": []}
        if len(q) < 2:
            return web.json_response(result)
        for book_name, t_idx, topic, topic_search, topic_questions in _SEARCH_INDEX:
            if all(tok in topic_search for tok in tokens):
                result["topics"].append({"book": book_name, "idx": t_idx, "title": topic["title"], "q_count": len(topic.get("questions", []))})
            for q_idx, question, question_search in topic_questions:
                if all(tok in question_search for tok in tokens):
                    result["questions"].append({"book": book_name, "topic_idx": t_idx, "q_idx": q_idx, "topic_title": topic["title"], "q": str(question.get("q", ""))[:140]})
                    if len(result["questions"]) >= 25:
                        break
            if len(result["questions"]) >= 25:
                break
        for name in guidePdfs:
            if all(tok in name.lower() for tok in tokens):
                result["pdfs"].append({"name": name})
        return web.json_response(result)
    except Exception as e:
        return web.json_response({"topics": [], "questions": [], "pdfs": [], "error": str(e)}, status=400)

async def handle_bookmark(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(data.get("user_id", "0"))
        if is_blocked(uid):
            return web.json_response({"ok": False}, status=403)
        action, key = data.get("action", "add"), data.get("key", "")
        if not uid or not key:
            return web.json_response({"ok": False}, status=400)
        u_bm = bookmarks.get(uid, {})
        if not isinstance(u_bm, dict): u_bm = {}
        if action == "add":
            u_bm[key] = {"type": data.get("type", "topic"), "name": data.get("name", ""), "data": data.get("data", {}), "ts": int(time.time())}
        elif action == "remove":
            u_bm.pop(key, None)
        bookmarks[uid] = u_bm
        save_bookmarks()
        return web.json_response({"ok": True, "bookmarks": u_bm})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_get_bookmarks(request: web.Request) -> web.Response:
    try:
        uid = str(request.query.get("user_id", "0"))
        bm = bookmarks.get(uid, {})
        return web.json_response({"bookmarks": bm if isinstance(bm, dict) else {}})
    except Exception:
        return web.json_response({"bookmarks": {}})

async def handle_user_stats(request: web.Request) -> web.Response:
    try:
        uid = str(request.query.get("user_id", "0"))
        u_att = attempts.get(uid, {})
        if not isinstance(u_att, dict): u_att = {}
        total_attempts = total_correct = total_questions = 0
        all_pcts, daily, book_attempts = [], {}, {}
        for key, lst in u_att.items():
            if not isinstance(lst, list): continue
            book = key.rsplit("_", 1)[0]
            for a in lst:
                if not isinstance(a, dict): continue
                total_attempts += 1
                total_correct += a.get("correct", 0)
                total_questions += a.get("total", 0)
                pct = a.get("pct", 0)
                all_pcts.append(pct)
                ts = attempt_ts(a)
                if ts:
                    daily.setdefault(datetime.fromtimestamp(ts, UZB_TZ).strftime("%Y-%m-%d"), []).append(pct)
                book_attempts.setdefault(book, []).append(pct)
        completed_topics = sum(1 for lst in u_att.values() if lst and isinstance(lst[-1], dict) and lst[-1].get("pct", 0) >= 70)
        total_topics = sum(len(ts) for ts in TEST_BOOKS.values())
        book_list = []
        for book, pcts in book_attempts.items():
            book_completed = sum(1 for key, lst in u_att.items() if key.startswith(book + "_") and lst and isinstance(lst[-1], dict) and lst[-1].get("pct", 0) >= 70)
            book_list.append({"book": book, "attempts": len(pcts), "avg_pct": round(sum(pcts) / len(pcts)) if pcts else 0, "topics_completed": book_completed, "total_topics": len(TEST_BOOKS.get(book, []))})
        book_list.sort(key=lambda x: -x["avg_pct"])
        today = datetime.now(UZB_TZ)
        last7 = []
        for i in range(6, -1, -1):
            day = today - timedelta(days=i)
            date_key = day.strftime("%Y-%m-%d")
            values = daily.get(date_key, [])
            last7.append({
                "date": date_key,
                "label": day.strftime("%d/%m"),
                "count": len(values),
                "avg": round(sum(values) / len(values)) if values else 0,
            })
        u_wrong = wrong_answers.get(uid, {})
        return web.json_response({"total_attempts": total_attempts, "total_correct": total_correct, "total_questions": total_questions, "avg_pct": round(sum(all_pcts) / len(all_pcts)) if all_pcts else 0, "completed_topics": completed_topics, "total_topics": total_topics, "strongest": book_list[0] if book_list else None, "weakest": book_list[-1] if book_list else None, "last7": last7, "books": book_list, "wrong_answers_count": len(u_wrong) if isinstance(u_wrong, dict) else 0,
            "total_correct_rate": round((total_correct / total_questions) * 100) if total_questions else 0,
            "active_days_7": sum(1 for day in last7 if day["count"]),
            "recent_best": max((day["avg"] for day in last7), default=0),
            "weak_topics": sorted([{"book": k.rsplit("_",1)[0], "key": k, "pct": round(sum(a.get("pct",0) for a in v[-5:] if isinstance(a,dict) and isinstance(a.get("pct",0),(int,float)))/max(1,len([a for a in v[-5:] if isinstance(a,dict) and isinstance(a.get("pct",0),(int,float))])))} for k,v in u_att.items() if isinstance(v,list) and v], key=lambda x:x["pct"])[:5]})
    except Exception as e:
        return web.json_response({"error": str(e)}, status=400)

async def handle_save_wrong(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(data.get("user_id", "0"))
        if is_blocked(uid): return web.json_response({"ok": False}, status=403)
        book, topic_idx, q_idx = data.get("book"), int(data.get("topic_idx", 0)), int(data.get("q_idx", 0))
        topics = TEST_BOOKS.get(book, [])
        if topic_idx >= len(topics): return web.json_response({"ok": False}, status=400)
        topic = topics[topic_idx]
        questions = topic.get("questions", [])
        if q_idx >= len(questions): return web.json_response({"ok": False}, status=400)
        q = questions[q_idx]
        h = q_hash(book, topic_idx, q_idx, q.get("q", ""))
        now = int(time.time())
        u_wrong = wrong_answers.get(uid, {})
        if not isinstance(u_wrong, dict): u_wrong = {}
        if h in u_wrong:
            u_wrong[h]["wrong_count"] = int(u_wrong[h].get("wrong_count", 0)) + 1
            u_wrong[h]["interval_idx"] = 0
            u_wrong[h]["next_due"] = now + SRS_INTERVALS[0] * 86400
            u_wrong[h]["last_seen"] = now
        else:
            u_wrong[h] = {"book": book, "topic_idx": topic_idx, "q_idx": q_idx, "topic_title": topic.get("title", ""), "q": q.get("q", ""), "options": q.get("options", []), "correct": q.get("correct", 0), "explain": q.get("explain", ""), "interval_idx": 0, "next_due": now + SRS_INTERVALS[0] * 86400, "last_seen": now, "wrong_count": 1, "correct_count": 0, "created": now}
        wrong_answers[uid] = u_wrong
        save_wrong()
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_wrong_answers(request: web.Request) -> web.Response:
    try:
        uid = str(request.query.get("user_id", "0"))
        now = int(time.time())
        u_wrong = wrong_answers.get(uid, {})
        if not isinstance(u_wrong, dict): u_wrong = {}
        items, due_count = [], 0
        for h, e in u_wrong.items():
            if not isinstance(e, dict): continue
            next_due = int(e.get("next_due", 0))
            is_due = next_due <= now
            if is_due: due_count += 1
            items.append({"hash": h, "book": e.get("book", ""), "topic_title": e.get("topic_title", ""), "q": e.get("q", ""), "options": e.get("options", []), "correct": e.get("correct", 0), "explain": e.get("explain", ""), "next_due": next_due, "is_due": is_due, "days_until": max(0, (next_due - now) // 86400) if next_due > now else 0, "wrong_count": int(e.get("wrong_count", 0)), "correct_count": int(e.get("correct_count", 0)), "interval_idx": int(e.get("interval_idx", 0))})
        items.sort(key=lambda x: x["next_due"])
        return web.json_response({"items": items, "due_count": due_count})
    except Exception as e:
        return web.json_response({"items": [], "due_count": 0, "error": str(e)}, status=400)

async def handle_review_wrong(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid, h, correct = str(data.get("user_id", "0")), data.get("hash", ""), bool(data.get("correct", False))
        if is_blocked(uid): return web.json_response({"ok": False}, status=403)
        u_wrong = wrong_answers.get(uid, {})
        if not isinstance(u_wrong, dict) or h not in u_wrong: return web.json_response({"ok": False}, status=404)
        e, now = u_wrong[h], int(time.time())
        if correct:
            e["correct_count"] = int(e.get("correct_count", 0)) + 1
            new_idx = min(int(e.get("interval_idx", 0)) + 1, len(SRS_INTERVALS) - 1)
            e["interval_idx"] = new_idx
            e["next_due"] = now + SRS_INTERVALS[new_idx] * 86400
            next_days = SRS_INTERVALS[new_idx]
        else:
            e["wrong_count"] = int(e.get("wrong_count", 0)) + 1
            e["interval_idx"] = 0
            e["next_due"] = now + SRS_INTERVALS[0] * 86400
            next_days = SRS_INTERVALS[0]
        e["last_seen"] = now
        wrong_answers[uid] = u_wrong
        save_wrong()
        return web.json_response({"ok": True, "next_days": next_days})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_timeline(request: web.Request) -> web.Response:
    return web.json_response({"periods": TIMELINE_DATA})

async def handle_learning_plan(request: web.Request) -> web.Response:
    """At most 12 topic summaries; no external calls and O(user attempts) per open."""
    try:
        uid = str(request.query.get("user_id", "0"))
        u_att = attempts.get(uid, {})
        if not isinstance(u_att, dict): u_att = {}
        ranked = []
        seen = 0
        for key, history in u_att.items():
            if not isinstance(history, list) or not history: continue
            book, _, raw_idx = key.rpartition("_")
            try: idx = int(raw_idx)
            except ValueError: continue
            if book not in TEST_BOOKS or idx < 0 or idx >= len(TEST_BOOKS[book]): continue
            vals = [float(a.get("pct", 0)) for a in history[-5:] if isinstance(a, dict) and isinstance(a.get("pct", 0), (int, float))]
            if not vals: continue
            avg = sum(vals) / len(vals)
            latest = vals[-1]
            topic = TEST_BOOKS[book][idx]
            ranked.append({"book": book, "idx": idx, "title": str(topic.get("title", "Mavzu"))[:120], "avg": avg, "latest": latest, "count": len(history)})
            seen += 1
            if seen >= 500: break
        ranked.sort(key=lambda x: (x["avg"], x["latest"]))
        tasks = []
        ranked_keys = {(item["book"], item["idx"]) for item in ranked}
        for item in ranked[:3]:
            tasks.append({"kind": "weak", "book": item["book"], "idx": item["idx"], "title": item["title"], "reason": f"so‘nggi natija {round(item['latest'])}% · o‘rtacha {round(item['avg'])}%"})
        if len(tasks) < 3:
            for book, topics in TEST_BOOKS.items():
                for idx, topic in enumerate(topics):
                    if (book, idx) not in ranked_keys:
                        tasks.append({"kind": "next", "book": book, "idx": idx, "title": str(topic.get("title", "Mavzu"))[:120], "reason": "hali yetarli natija yo‘q — bilimni tekshiring"})
                        if len(tasks) >= 3: break
                if len(tasks) >= 3: break
        return web.json_response({"tasks": tasks[:3], "based_on": len(ranked)})
    except Exception:
        return web.json_response({"tasks": []}, status=400)


async def handle_daily_answer_get(request: web.Request) -> web.Response:
    try:
        uid = str(request.get("verified_telegram_uid") or request.query.get("user_id", "0"))
        day = str(int(request.query.get("day", "0")))
        record = daily_answers.get(uid, {}).get(day)
        if isinstance(record, dict):
            return web.json_response({"answered": True, "answer": int(record.get("answer", -1)), "correct": bool(record.get("correct", False))})
        return web.json_response({"answered": False})
    except Exception:
        return web.json_response({"answered": False}, status=400)

async def handle_daily_answer_post(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(request.get("verified_telegram_uid") or data.get("user_id", "0"))
        day = str(int(data.get("day", 0)))
        answer = int(data.get("answer", -1))
        if uid == "0" or answer < 0 or answer > 20:
            return web.json_response({"ok": False}, status=400)
        # To‘g‘rilik serverda hisoblanadi; mijoz yuborgan correct qiymatiga ishonilmaydi.
        if not _DAILY_QUESTION_POOL:
            return web.json_response({"ok": False}, status=503)
        question = _DAILY_QUESTION_POOL[int(day) % len(_DAILY_QUESTION_POOL)]
        if answer >= len(question.get("options", [])):
            return web.json_response({"ok": False}, status=400)
        is_correct = answer == int(question.get("correct", -1))
        per_user = daily_answers.setdefault(uid, {})
        # Kuniga bir marta javob beriladi; takroriy so‘rov avvalgi javobni o‘zgartirmaydi.
        if day not in per_user:
            per_user[day] = {"answer": answer, "correct": is_correct, "answered_at": int(time.time())}
            save_daily_answers()
        saved = per_user[day]
        return web.json_response({"ok": True, "answered": True, "answer": int(saved.get("answer", -1)), "correct": bool(saved.get("correct", False))})
    except Exception:
        return web.json_response({"ok": False}, status=400)

async def handle_admin_overview(request: web.Request) -> web.Response:
    try:
        uid = str(request.get("verified_telegram_uid") or request.query.get("user_id", "0"))
        if uid != str(ADMIN_ID): return web.json_response({"ok": False}, status=403)
        total_attempts = sum(len(lst) for per_user in attempts.values() if isinstance(per_user, dict) for lst in per_user.values() if isinstance(lst, list))
        total_bookmarks = sum(len(v) for v in bookmarks.values() if isinstance(v, dict))
        gold = sum(1 for k in user_status if get_user_status_data(k).get("status") == "GOLD")
        return web.json_response({"ok": True, "users": len(users), "attempts": total_attempts, "bookmarks": total_bookmarks, "gold": gold})
    except Exception:
        return web.json_response({"ok": False}, status=400)

async def start_web_server():
    app = web.Application(middlewares=[telegram_auth_middleware])
    app.router.add_get("/", handle_page)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/geojson/countries-110m.json", handle_geojson_map)
    app.router.add_get("/pdf/{filename}", handle_pdf)
    app.router.add_post("/save-page", handle_save_page)
    app.router.add_get("/get-page", handle_get_page)
    app.router.add_post("/save-book", handle_save_book)
    app.router.add_get("/get-book", handle_get_book)
    app.router.add_get("/get-user-status", handle_get_user_status)
    app.router.add_get("/register-user", handle_register_user)
    app.router.add_post("/save-attempt", handle_save_attempt)
    app.router.add_get("/get-attempts", handle_get_attempts)
    app.router.add_get("/today-history", handle_today_history)
    app.router.add_get("/get-leaderboard", handle_get_leaderboard)
    app.router.add_get("/search", handle_search)
    app.router.add_post("/bookmark", handle_bookmark)
    app.router.add_get("/get-bookmarks", handle_get_bookmarks)
    app.router.add_get("/user-stats", handle_user_stats)
    app.router.add_post("/save-wrong", handle_save_wrong)
    app.router.add_get("/wrong-answers", handle_wrong_answers)
    app.router.add_post("/review-wrong", handle_review_wrong)
    app.router.add_get("/timeline", handle_timeline)
    app.router.add_get("/learning-plan", handle_learning_plan)
    app.router.add_get("/admin-overview", handle_admin_overview)
    app.router.add_get("/daily-answer", handle_daily_answer_get)
    app.router.add_post("/daily-answer", handle_daily_answer_post)

    port = int(os.environ.get("PORT", "10000"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    return runner

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

def extract_user_id(text):
    if not text: return None
    m = re.search(r'\b(\d{6,12})\b', text)
    return m.group(1) if m else None

def admin_confirm_kb(target_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ GOLD berish (365 kun)", callback_data=f"gold_{target_id}")],
        [InlineKeyboardButton(text="🔓 FREE qilish", callback_data=f"free_{target_id}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_admin")]
    ])

def subscribe_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Kanalga o'tish", url="https://t.me/tarixonuz")],
        [InlineKeyboardButton(text="✅ Obuna bo'ldim, tekshirish", callback_data="check_sub")]
    ])

async def is_subscribed(user_id):
    now = time.time()
    cached = _sub_cache.get(user_id)
    if cached and cached[0] > now:
        return cached[1]
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        ok = member.status not in ("left", "kicked")
        _sub_cache[user_id] = (now + 120, ok)
        return ok
    except Exception as e:
        print(f"Subscription check error for {user_id}:", e)
        return True

async def notify_user_status(target_id, is_gold):
    try:
        text = ("🎉 <b>Tabriklaymiz!</b>\n\nSizning <b>TARIXON</b> botidagi statusingiz <b>👑 GOLD</b> ga o'tkazildi!\n📅 Muddat: <b>365 kun</b>\n\nEndi barcha qo'llanmalar va testlar to'liq ochiq!") if is_gold else "ℹ️ Sizning <b>TARIXON</b> botidagi statusingiz <b>🔓 FREE</b> ga o'zgartirildi."
        query = urlencode({"id": target_id})
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=WebAppInfo(url=f"{WEBAPP_URL}?{query}"))]])
        await bot.send_message(chat_id=int(target_id), text=text, reply_markup=kb)
        return True
    except Exception:
        return False

DAILY_REMINDERS = [
    "📚 <b>Tarixni o'qish, kelajak qurish!</b>\n\nBugun bilim olishni davom ettiring — ertaga buyuk natijalarga erishasiz!",
    "🏛️ <b>Tarixni o'qish, kelajak qurish!</b>\n\nO'tmishni bilgan — kelajakni yaratadi. TARIXON ilovasiga kirib, yangi mavzuni o'rganing!",
    "📖 <b>Tarixni o'qish, kelajak qurish!</b>\n\nHar kuni bir mavzu — har kuni yangi bilim! Ilovaga kirishni unutmang.",
    "🎯 <b>Tarixni o'qish, kelajak qurish!</b>\n\nBugun qilgan harakatingiz — ertangi muvaffaqiyatingiz. TARIXON sizni kutmoqda!",
    "⭐ <b>Tarixni o'qish, kelajak qurish!</b>\n\nBilim — sizning eng kuchli qurolingiz. Bugun ham yangi mavzuni o'rganing!",
    "🌟 <b>Tarixni o'qish, kelajak qurish!</b>\n\nHar bir o'qilgan mavzu — yangi imkoniyat. Ilovaga kirib bilimingizni oshiring!",
    "🚀 <b>Tarixni o'qish, kelajak qurish!</b>\n\nBugun ham TARIXON ilovasida bilim olishni davom ettiring — sizni kutamiz!",
    "💡 <b>Tarixni o'qish, kelajak qurish!</b>\n\nKunlik mashq — muvaffaqiyat kaliti. Ilovaga kirib, bugungi mavzuni o'rganing!",
    "🏆 <b>Tarixni o'qish, kelajak qurish!</b>\n\nBuyuk kelajak — bilimli avlod qo'lida. TARIXON ilovasini oching va davom eting!",
    "📜 <b>Tarixni o'qish, kelajak qurish!</b>\n\nTarixni chuqur o'rganish orqali kelajakni yaratamiz. Ilovaga kirishni unutmang!",
]

async def background_status_task():
    while True:
        try:
            now_ts = int(time.time())
            uzb_now = datetime.now(UZB_TZ)
            today_str = uzb_now.strftime("%Y-%m-%d")

            changed = False
            for uid, data in list(user_status.items()):
                if not isinstance(data, dict): continue
                if data.get("status") == "GOLD":
                    exp = data.get("expires", 0)
                    if exp and now_ts >= exp:
                        user_status[uid] = {"status": "FREE", "expires": 0}
                        changed = True
            if changed: save_status()

            if uzb_now.hour == 8:
                for uid, data in list(user_status.items()):
                    if not isinstance(data, dict) or data.get("status") != "GOLD": continue
                    exp = data.get("expires", 0)
                    if not exp or (exp - now_ts) / 86400 <= 0: continue
                    days_ceil = math.ceil((exp - now_ts) / 86400)
                    if days_ceil <= 3:
                        u = users.get(str(uid), {})
                        if not isinstance(u, dict) or u.get("last_expire_warn") == today_str: continue
                        try:
                            query = urlencode({"id": uid})
                            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=WebAppInfo(url=f"{WEBAPP_URL}?{query}"))]])
                            await bot.send_message(int(uid), f"⚠️ <b>Diqqat!</b>\n\nSizning 👑 GOLD obunangiz tugashiga <b>{days_ceil} kun</b> qoldi.\n\nIlovaga kirib obunani yangilang.", reply_markup=kb)
                            u["last_expire_warn"] = today_str
                            users[str(uid)] = u
                        except Exception as e:
                            print(f"Expire reminder error {uid}:", e)
                save_users()

            for check_hour, key in ((8, "morning"), (20, "evening")):
                if uzb_now.hour != check_hour: continue
                tag_field, sent = f"last_daily_{key}", 0
                for uid, u in list(users.items()):
                    if not isinstance(u, dict) or u.get("blocked") or u.get(tag_field) == today_str: continue
                    try: uid_int = int(uid)
                    except Exception: continue
                    try:
                        query = urlencode({"id": uid})
                        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=WebAppInfo(url=f"{WEBAPP_URL}?{query}"))]])
                        await bot.send_message(uid_int, random.choice(DAILY_REMINDERS) + "\n\n<b>TARIXON</b> — Buyuk o'tmish, yorqin kelajak!", reply_markup=kb)
                        u[tag_field] = today_str; users[str(uid)] = u; sent += 1
                        await asyncio.sleep(0.05)
                    except Exception:
                        u[tag_field] = today_str; users[str(uid)] = u
                if sent > 0:
                    save_users()
                    print(f"Daily {key} reminder sent to {sent} users")

            if uzb_now.hour == 10:
                for uid, u_wrong in list(wrong_answers.items()):
                    if not isinstance(u_wrong, dict) or not u_wrong: continue
                    u_info = users.get(str(uid), {})
                    if not isinstance(u_info, dict) or u_info.get("blocked") or u_info.get("last_srs_warn") == today_str: continue
                    due_count = sum(1 for e in u_wrong.values() if isinstance(e, dict) and int(e.get("next_due", 0)) <= now_ts)
                    if due_count < 3: continue
                    try:
                        query = urlencode({"id": uid})
                        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📝 Xato savollarni takrorlash", web_app=WebAppInfo(url=f"{WEBAPP_URL}?{query}"))]])
                        await bot.send_message(int(uid), f"📝 <b>Xato savollar eslatmasi</b>\n\nSizda <b>{due_count} ta</b> xato savol takrorlashga tayyor!\n\nIlmiy jihatdan eng samarali usul — spaced repetition — orqali bilimingizni mustahkamlang.", reply_markup=kb)
                        u_info["last_srs_warn"] = today_str; users[str(uid)] = u_info
                    except Exception as e:
                        print(f"SRS reminder error {uid}:", e)
                save_users()
        except Exception as e:
            print("Background task error:", e)
        await asyncio.sleep(600)

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.first_name or "Foydalanuvchi"
    if is_blocked(user_id):
        await message.answer("⛔ Siz TARIXON botidan chiqarilgansiz.")
        return
    register_user(user_id, username, message.from_user.username)
    if not await is_subscribed(user_id):
        await message.answer("Botdan foydalanish uchun kanalimizga obuna bo'ling, so'ng tekshirish tugmasini bosing.", reply_markup=subscribe_kb())
        return
    query = urlencode({"id": user_id, "name": username})
    web_app = WebAppInfo(url=f"{WEBAPP_URL}?{query}")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]])
    await message.answer(f"Salom, <b>{username}</b>!\n\n<b>TARIXON</b> — Buyuk o‘tmish, yorqin kelajak!\n\nID: <code>{user_id}</code>\nTarix kurslarini boshlash uchun pastdagi tugmani bosing:", reply_markup=keyboard)

@dp.callback_query(F.data == "check_sub")
async def check_sub_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if is_blocked(user_id):
        await callback.answer("⛔ Siz botdan chiqarilgansiz.", show_alert=True)
        return
    _sub_cache.pop(user_id, None)
    if await is_subscribed(user_id):
        username = callback.from_user.first_name or "Foydalanuvchi"
        register_user(user_id, username, callback.from_user.username)
        query = urlencode({"id": user_id, "name": username})
        web_app = WebAppInfo(url=f"{WEBAPP_URL}?{query}")
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]])
        try: await callback.message.delete()
        except Exception: pass
        await callback.message.answer(f"Salom, <b>{username}</b>!\n\n<b>TARIXON</b> — Buyuk o‘tmish, yorqin kelajak!\n\nID: <code>{user_id}</code>\nTarix kurslarini boshlash uchun pastdagi tugmani bosing:", reply_markup=keyboard)
        await callback.answer("✅ Obuna tasdiqlandi!")
    else:
        await callback.answer("❌ Siz hali kanalga obuna bo'lmagansiz!\n\n📢 Kanalga o'tib, obuna bo'ling va qayta tekshiring.", show_alert=True)

@dp.message(Command("gold"))
async def gold_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    text = message.text or ""
    if len(text.split()) < 2 and message.reply_to_message:
        text += " " + (message.reply_to_message.text or message.reply_to_message.caption or "")
    target_id = extract_user_id(text)
    if not target_id:
        await message.answer("❌ Foydalanish: <code>/gold 1070302014</code>")
        return
    await message.answer(f"👤 ID: <code>{target_id}</code>\nStatusni 👑 GOLD ga o'tkazamizmi?", reply_markup=admin_confirm_kb(target_id))

@dp.message(Command("free"))
async def free_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    target_id = extract_user_id(message.text or "")
    if not target_id:
        await message.answer("❌ Foydalanish: <code>/free 1070302014</code>")
        return
    set_user_free(target_id)
    await notify_user_status(target_id, False)
    await message.answer(f"🔓 <code>{target_id}</code> FREE statusga o'tkazildi.")

@dp.message(Command("status"))
async def status_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    target_id = extract_user_id(message.text or "")
    if not target_id:
        await message.answer("❌ Foydalanish: <code>/status 1070302014</code>")
        return
    st = get_user_status_data(target_id)
    u_info = users.get(str(target_id), {})
    if not isinstance(u_info, dict): u_info = {}
    blocked = " ⛔BLOCKED" if is_blocked(target_id) else ""
    att_count = user_attempts_count(target_id)
    streak, best = int(u_info.get("streak", 0)), int(u_info.get("best_streak", 0))
    bm_count = len(bookmarks.get(str(target_id), {})) if isinstance(bookmarks.get(str(target_id), {}), dict) else 0
    wr_count = len(wrong_answers.get(str(target_id), {})) if isinstance(wrong_answers.get(str(target_id), {}), dict) else 0
    await message.answer(f"👤 ID: <code>{target_id}</code>\nStatus: <b>{st['status']}</b>\nQolgan kun: <b>{st['days_left']}</b>\n🔥 Streak: <b>{streak} kun</b> (rekord: {best})\nTest urinishlari: <b>{att_count}</b>\n🔖 Saqlangan: <b>{bm_count}</b>\n📝 Xato savollar: <b>{wr_count}</b>{blocked}")

@dp.message(Command("users"))
async def users_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    if not users:
        await message.answer("Hozircha foydalanuvchilar yo‘q.")
        return
    items = sorted(users.items(), key=lambda kv: kv[1].get("joined", 0) if isinstance(kv[1], dict) else 0)
    lines = []
    for idx, (uid, u) in enumerate(items, 1):
        if not isinstance(u, dict): continue
        st = get_user_status_data(uid)
        st_txt = "👑 GOLD" if st["status"] == "GOLD" else "🔓 FREE"
        days = f" ({st['days_left']} kun)" if st["status"] == "GOLD" else ""
        blk = " ⛔BLOCKED" if u.get("blocked") else ""
        streak = int(u.get("streak", 0))
        streak_txt = f" — 🔥{streak}" if streak >= 2 else ""
        lines.append(f"{idx}. <code>{uid}</code> — {u.get('name', 'Foydalanuvchi')} — {st_txt}{days} — 🎯{user_attempts_count(uid)}{streak_txt}{blk}")
    chunks, cur = [], ""
    for line in lines:
        if len(cur) + len(line) + 1 > 3500: chunks.append(cur); cur = line + "\n"
        else: cur += line + "\n"
    if cur: chunks.append(cur)
    for c in chunks:
        await message.answer("<b>👥 Foydalanuvchilar:</b>\n\n" + c)

@dp.message(Command("stats"))
async def stats_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    now, day_ago, week_ago = int(time.time()), int(time.time()) - 86400, int(time.time()) - 7 * 86400
    total_users = len(users)
    joined_today = sum(1 for u in users.values() if isinstance(u, dict) and u.get("joined", 0) >= day_ago)
    joined_week = sum(1 for u in users.values() if isinstance(u, dict) and u.get("joined", 0) >= week_ago)
    active_today = sum(1 for u in users.values() if isinstance(u, dict) and u.get("last_seen", 0) >= day_ago)
    active_week = sum(1 for u in users.values() if isinstance(u, dict) and u.get("last_seen", 0) >= week_ago)
    blocked_count = sum(1 for u in users.values() if isinstance(u, dict) and u.get("blocked"))
    active_streak = sum(1 for u in users.values() if isinstance(u, dict) and int(u.get("streak", 0)) >= 2)
    max_streak = max((int(u.get("streak", 0)) for u in users.values() if isinstance(u, dict)), default=0)
    gold_count = sum(1 for uid in users if get_user_status_data(uid)["status"] == "GOLD")
    free_count = total_users - gold_count
    total_attempts = today_attempts = week_attempts = 0
    today_scores, week_scores = [], []
    for _, u_att in attempts.items():
        if not isinstance(u_att, dict): continue
        for _, lst in u_att.items():
            if not isinstance(lst, list): continue
            for a in lst:
                total_attempts += 1
                ts = attempt_ts(a)
                if ts >= day_ago:
                    today_attempts += 1
                    if isinstance(a.get("pct"), (int, float)): today_scores.append(a["pct"])
                if ts >= week_ago:
                    week_attempts += 1
                    if isinstance(a.get("pct"), (int, float)): week_scores.append(a["pct"])
    avg_today = round(sum(today_scores) / len(today_scores)) if today_scores else 0
    avg_week = round(sum(week_scores) / len(week_scores)) if week_scores else 0
    total_bookmarks = sum(len(v) for v in bookmarks.values() if isinstance(v, dict))
    total_wrong = sum(len(v) for v in wrong_answers.values() if isinstance(v, dict))
    due_wrong = sum(1 for v in wrong_answers.values() if isinstance(v, dict) for e in v.values() if isinstance(e, dict) and int(e.get("next_due", 0)) <= now)
    await message.answer(
        f"📊 <b>TARIXON statistikasi</b>\n\n👥 <b>Foydalanuvchilar</b>\n• Jami: <b>{total_users}</b>\n• Bugun: <b>{joined_today}</b>\n• Hafta: <b>{joined_week}</b>\n• Faol (bugun): <b>{active_today}</b>\n• Faol (hafta): <b>{active_week}</b>\n\n🔥 <b>Faollik</b>\n• Streak ≥ 2: <b>{active_streak}</b>\n• Eng uzun: <b>{max_streak} kun</b>\n\n👑 <b>Statuslar</b>\n• GOLD: <b>{gold_count}</b>\n• FREE: <b>{free_count}</b>\n• Bloklangan: <b>{blocked_count}</b>\n\n📝 <b>Test urinishlari</b>\n• Jami: <b>{total_attempts}</b>\n• Bugun: <b>{today_attempts}</b>\n• Hafta: <b>{week_attempts}</b>\n• O'rtacha (bugun): <b>{avg_today}%</b>\n• O'rtacha (hafta): <b>{avg_week}%</b>\n\n🔖 <b>Saqlanganlar</b>: <b>{total_bookmarks}</b>\n📝 <b>Xato savollar</b>: <b>{total_wrong}</b> (due: <b>{due_wrong}</b>)"
    )

@dp.message(Command("remove"))
async def remove_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    target_id = extract_user_id(message.text or "")
    if not target_id:
        await message.answer("❌ Foydalanish: <code>/remove 1070302014</code>")
        return
    set_blocked(target_id, True); set_user_free(target_id)
    try: await bot.send_message(int(target_id), "⛔ Siz TARIXON botidan chiqarildingiz.")
    except Exception: pass
    await message.answer(f"⛔ <code>{target_id}</code> botdan chiqarildi (bloklandi) va statusi FREE qilindi.")

@dp.message(Command("unblock"))
async def unblock_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    target_id = extract_user_id(message.text or "")
    if not target_id:
        await message.answer("❌ Foydalanish: <code>/unblock 1070302014</code>")
        return
    set_blocked(target_id, False)
    await message.answer(f"✅ <code>{target_id}</code> qayta ruxsat berildi.")

@dp.callback_query()
async def admin_callback(query: types.CallbackQuery):
    if query.from_user.id != ADMIN_ID:
        await query.answer("Ruxsat yo'q", show_alert=True)
        return
    data = query.data or ""
    if data.startswith("gold_"):
        tid = data.split("_", 1)[1]; set_user_gold(tid); await notify_user_status(tid, True)
        await query.message.edit_text(f"✅ <code>{tid}</code> foydalanuvchiga 👑 GOLD status berildi (365 kun).")
    elif data.startswith("free_"):
        tid = data.split("_", 1)[1]; set_user_free(tid); await notify_user_status(tid, False)
        await query.message.edit_text(f"🔓 <code>{tid}</code> foydalanuvchi FREE statusga o'tkazildi.")
    elif data == "cancel_admin":
        await query.message.edit_text("❌ Bekor qilindi.")
    await query.answer()

@dp.message()
async def admin_forward_detect(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    txt = (message.text or "") + " " + (message.caption or "")
    if "ID:" in txt or "ID :" in txt:
        tid = extract_user_id(txt)
        if tid:
            await message.answer(f"💳 Aniqlandi:\nID: <code>{tid}</code>\n\nStatusni o'zgartirish uchun tugmani bosing:", reply_markup=admin_confirm_kb(tid))

async def main():
    # Bind the HTTP port immediately. Render's health check must not wait for
    # Firebase/network reads or other state initialization to finish.
    runner = await start_web_server()
    firebase_task = None
    bg_task = None
    try:
        # Local JSON reads are quick and run in worker threads.
        await load_all_state(load_firebase=False)
        # Firebase is optional for startup; load it in the background so the
        # web app and /health endpoint can respond while Firebase is waking up.
        if firebase_admin._apps:
            firebase_task = asyncio.create_task(load_firebase_state())
        bg_task = asyncio.create_task(background_status_task())
        await dp.start_polling(bot)
    finally:
        for task in (bg_task, firebase_task):
            if task is not None:
                task.cancel()
        pending = [task for task in (bg_task, firebase_task) if task is not None]
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        _flush_worker()
        if _http_session and not _http_session.closed:
            await _http_session.close()
        await runner.cleanup()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
