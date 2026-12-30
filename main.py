import os
import re
import json
import asyncio
import time
import threading
import math
import random
import hashlib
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

last_pages = {}
last_books = {}
user_status = {}
users = {}
attempts = {}
bookmarks = {}
wrong_answers = {}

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

TEST_BOOKS_JSON = json.dumps(TEST_BOOKS, ensure_ascii=False, separators=(",", ":"))
TEST_BOOKS_ETAG = '"' + hashlib.md5(TEST_BOOKS_JSON.encode("utf-8")).hexdigest() + '"'

HTTP_SESSION: aiohttp.ClientSession | None = None

def save_json(fn, data):
    try:
        with open(fn, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    except Exception:
        pass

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
    threading.Thread(target=fb_save, args=(path, data), daemon=True).start()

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

def save_bookmarks():
    save_json(BOOKMARKS_FILE, bookmarks)
    fb_save_async("bookmarks", bookmarks)

def save_wrong():
    save_json(WRONG_ANSWERS_FILE, wrong_answers)
    fb_save_async("wrong_answers", wrong_answers)

def _read_local_json(fn):
    try:
        if os.path.exists(fn):
            with open(fn, "r", encoding="utf-8") as f:
                return json.load(f) or {}
    except Exception:
        pass
    return {}

async def load_all_state():
    global last_pages, last_books, user_status, users, attempts, bookmarks, wrong_answers
    files = [
        (LAST_PAGES_FILE, "pages"),
        (LAST_BOOKS_FILE, "books"),
        (USER_STATUS_FILE, "status"),
        (USERS_FILE, "users"),
        (ATTEMPTS_FILE, "attempts"),
        (BOOKMARKS_FILE, "bookmarks"),
        (WRONG_ANSWERS_FILE, "wrong_answers"),
    ]
    local_results = await asyncio.gather(*(asyncio.to_thread(_read_local_json, fn) for fn, _ in files))
    mapping = {key: (res if isinstance(res, dict) else {}) for (_, key), res in zip(files, local_results)}

    if firebase_admin._apps:
        keys = [k for _, k in files]
        fb_results = await asyncio.gather(*(asyncio.to_thread(fb_load, k, None) for k in keys))
        for k, r in zip(keys, fb_results):
            if isinstance(r, dict):
                mapping[k] = r

    last_pages = mapping["pages"]
    last_books = mapping["books"]
    user_status = mapping["status"]
    users = mapping["users"]
    attempts = mapping["attempts"]
    bookmarks = mapping["bookmarks"]
    wrong_answers = mapping["wrong_answers"]

def get_user_status_data(user_id):
    key = str(user_id)
    data = user_status.get(key, {})
    if not isinstance(data, dict):
        data = {}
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

def register_user(user_id, name, username=None):
    key = str(user_id)
    u = users.get(key, {})
    if not isinstance(u, dict):
        u = {}
    prev_name = u.get("name")
    prev_username = u.get("username")
    prev_last_seen = int(u.get("last_seen", 0))
    prev_date = u.get("last_active_date", "")

    u["name"] = name or prev_name or "Foydalanuvchi"
    if username is not None:
        u["username"] = username
    now_ts = int(time.time())
    is_new = "joined" not in u
    if is_new:
        u["joined"] = now_ts
    u["last_seen"] = now_ts

    uzb_now = datetime.now(UZB_TZ)
    today_str = uzb_now.strftime("%Y-%m-%d")
    yesterday_str = (uzb_now - timedelta(days=1)).strftime("%Y-%m-%d")
    streak = int(u.get("streak", 0))
    best = int(u.get("best_streak", 0))

    if prev_date == today_str:
        pass
    elif prev_date == yesterday_str:
        streak += 1
    else:
        streak = 1
    u["last_active_date"] = today_str
    if streak > best:
        best = streak
    u["streak"] = streak
    u["best_streak"] = best

    users[key] = u
    if (
        is_new
        or prev_date != today_str
        or prev_name != u["name"]
        or (username is not None and prev_username != username)
        or (now_ts - prev_last_seen >= 300)
    ):
        save_users()

def is_blocked(user_id):
    u = users.get(str(user_id), {})
    return bool(isinstance(u, dict) and u.get("blocked"))

def set_blocked(user_id, value):
    key = str(user_id)
    u = users.get(key, {})
    if not isinstance(u, dict):
        u = {}
    u["blocked"] = bool(value)
    users[key] = u
    save_users()

def attempt_ts(a):
    if not isinstance(a, dict):
        return 0
    ts = a.get("ts", 0)
    if not isinstance(ts, (int, float)):
        return 0
    if ts > 10**11:
        return ts / 1000
    return ts

def user_attempts_count(uid):
    u_att = attempts.get(str(uid), {})
    if not isinstance(u_att, dict):
        return 0
    total = 0
    for _, lst in u_att.items():
        if isinstance(lst, list):
            total += len(lst)
    return total

def q_hash(book, topic_idx, q_idx, q_text):
    s = f"{book}|{topic_idx}|{q_idx}|{q_text}"
    return hashlib.md5(s.encode("utf-8")).hexdigest()[:16]

HTML_PAGE = r'''<!DOCTYPE html>
<html lang="uz"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no">
<title>TARIXON</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script defer src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js" onload="if(window.pdfjsLib){pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';}"></script>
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
.recommended-scroll{display:flex;gap:15px;overflow-x:auto;padding-bottom:10px}
.rec-card{min-width:200px;height:150px;border-radius:20px;background:var(--history-gradient);padding:15px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer}
.badge-open{align-self:flex-end;color:var(--gold);font-size:11px}.icon-big{font-size:55px;text-align:center}.rec-title{font-size:13px;font-weight:600}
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
.search-item-icon{font-size:22px;flex-shrink:0}
.search-item-info{flex:1;min-width:0}
.search-item-title{font-size:14px;font-weight:700;color:#fff;margin-bottom:3px;overflow:hidden;text-overflow:ellipsis}
.search-item-sub{font-size:12px;color:var(--text-gray)}
.search-empty{text-align:center;padding:40px 20px;color:var(--text-gray);font-size:14px}
.bm-btn{background:transparent;border:none;color:var(--text-gray);font-size:20px;cursor:pointer;padding:4px;flex-shrink:0}
.bm-btn.saved{color:#EF4444}
.topic-top .bm-btn{margin-left:auto}
.stats-grid{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:18px}
.stat-box{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:18px;text-align:center}
.stat-box .val{font-size:26px;font-weight:900;color:var(--gold);line-height:1}
.stat-box .lbl{font-size:12px;color:var(--text-gray);margin-top:6px;font-weight:600}
.stat-box.green .val{color:#22C55E}.stat-box.red .val{color:#EF4444}
.chart-wrap{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:16px;margin-bottom:18px}
.chart-title{font-size:13px;font-weight:700;color:var(--text-gray);margin-bottom:14px;text-transform:uppercase;letter-spacing:.5px}
.chart-svg{width:100%;height:140px}
.book-stat-row{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:14px;padding:14px;margin-bottom:10px;display:flex;justify-content:space-between;align-items:center}
.book-stat-name{font-size:14px;font-weight:700;flex:1;margin-right:10px}
.book-stat-pct{font-size:18px;font-weight:800;color:var(--gold)}
.strong-weak{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:18px}
.sw-box{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:14px;padding:14px;text-align:center}
.sw-box.strong{border-color:rgba(34,197,94,.4)}.sw-box.weak{border-color:rgba(239,68,68,.4)}
.sw-icon{font-size:24px;margin-bottom:6px}.sw-label{font-size:11px;color:var(--text-gray);font-weight:700;text-transform:uppercase;margin-bottom:6px}
.sw-name{font-size:13px;font-weight:700;color:#fff;line-height:1.3;margin-bottom:4px}.sw-pct{font-size:15px;font-weight:800;color:var(--gold)}
.wrong-card{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:14px;padding:16px;margin-bottom:12px}
.wrong-card.due{border-color:rgba(229,184,75,.5);background:linear-gradient(135deg,#1E2A3D 0%,#131A2A 100%)}
.wrong-top{display:flex;justify-content:space-between;margin-bottom:8px;align-items:center}
.wrong-status{padding:4px 10px;border-radius:8px;font-size:11px;font-weight:700}
.wrong-status.due{background:rgba(229,184,75,.2);color:var(--gold)}.wrong-status.wait{background:rgba(138,148,166,.15);color:var(--text-gray)}
.wrong-q{font-size:14px;font-weight:600;color:#fff;line-height:1.45;margin-bottom:6px}.wrong-meta{font-size:12px;color:var(--text-gray)}
.wrong-btn{width:100%;background:var(--gold);color:#0B0F19;border:none;padding:15px;border-radius:14px;font-weight:700;font-size:15px;cursor:pointer;margin-bottom:16px}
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
.timeline-slider::-webkit-slider-thumb{-webkit-appearance:none;appearance:none;width:24px;height:24px;border-radius:50%;background:var(--gold);cursor:pointer}
.timeline-info{background:linear-gradient(135deg,#1E2A3D 0%,#131A2A 100%);border:1px solid rgba(229,184,75,.25);border-radius:16px;padding:18px}
.tl-period{font-size:12px;font-weight:800;color:var(--gold);text-transform:uppercase;margin-bottom:6px}
.tl-title{font-size:19px;font-weight:800;color:#fff;margin-bottom:10px}.tl-desc{font-size:14px;color:var(--text-gray);line-height:1.55}
.tl-countries{margin-top:10px;font-size:12px;color:#D6F5DF}
.timeline-dots{display:flex;justify-content:space-between;margin-top:14px;padding:0 4px}
.tl-dot{width:8px;height:8px;border-radius:50%;background:#2A3448;cursor:pointer}.tl-dot.active{background:var(--gold);transform:scale(1.4)}
.home-shortcuts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:0 0 20px}
.home-shortcut{min-width:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;padding:14px 4px;border:1px solid rgba(229,184,75,.22);border-radius:16px;background:var(--bg-card);color:var(--text-white);font-size:11px;font-weight:700;cursor:pointer}
.home-shortcut span:first-child{font-size:25px}.map-status:empty{display:none}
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
<div class="section-title"><h2>Tavsiya etilgan mavzular</h2></div>
<div class="recommended-scroll" id="home-recommended"></div>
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
<div id="page-leaderboard" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="showPage('home', document.querySelectorAll('.nav-item')[0])">← Orqaga</button><div class="section-title"><h2>🏆 Reyting</h2><span id="lb-count"></span></div><div id="leaderboard-list"></div></div>
<div id="page-profile" class="page">
<div class="profile-hero"><div class="avatar-big">🏛️</div><h3 id="profile-name">Foydalanuvchi</h3><p>ID: <span id="profile-id">0</span></p><div id="profile-status-pill" class="status-pill free">STATUS: 🔓 FREE</div><div id="profile-sub-info" class="sub-info green" style="display:none"></div><div id="profile-streak" class="streak-pill" style="display:none">🔥 <span id="streak-count">0</span> kun ketma-ket</div></div>
<div class="profile-menu-card" onclick="openUserStats()"><div class="profile-menu-icon">📊</div><div class="profile-menu-text"><h4>Statistika</h4><p>Batafsil natijalar va grafik</p></div></div>
<div class="profile-menu-card" onclick="openLeaderboard()"><div class="profile-menu-icon">🏆</div><div class="profile-menu-text"><h4>Reyting</h4><p>Eng faol o‘quvchilar</p></div></div>
<div class="profile-menu-card" onclick="showPage('buy',document.querySelectorAll('.nav-item')[3])"><div class="profile-menu-icon">💎</div><div class="profile-menu-text"><h4>Status harid qilish</h4><p>GOLD statusga ega bo‘ling</p></div></div>
<div class="profile-menu-card" onclick="showRecommendations()"><div class="profile-menu-icon">💡</div><div class="profile-menu-text"><h4>Tavsiyalar</h4><p>Foydali maslahatlar</p></div></div>
<div class="profile-menu-card" onclick="openSupport()"><div class="profile-menu-icon">💬</div><div class="profile-menu-text"><h4>Qo‘llab quvvatlash</h4><p>Savollaringizga javob oling</p></div></div>
<div class="profile-menu-card" onclick="shareApp()"><div class="profile-menu-icon">🔗</div><div class="profile-menu-text"><h4>Ilovani ulashish</h4><p>Botni do‘stlaringizga yuboring</p></div></div>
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
<div class="tip-item"><div class="tip-icon">📖</div><div class="tip-text"><h4>Har bir mavzuni to‘liq o‘qing</h4><p>Qo‘llanmalar bo‘limidan mavzuni boshidan oxirigacha diqqat bilan o‘qing.</p></div></div>
<div class="tip-item"><div class="tip-icon">✍️</div><div class="tip-text"><h4>Mavzudan keyin darhol test ishlang</h4><p>Mavzuni o‘rganib bo‘lgach, testni yechib mustahkamlang.</p></div></div>
</div>
</div>
<div id="page-user-stats" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="showPage('profile',document.querySelectorAll('.nav-item')[3])">← Orqaga</button><div class="section-title"><h2>📊 Statistika</h2></div><div id="user-stats-content"><div style="text-align:center;padding:30px;color:var(--text-gray)">Yuklanmoqda...</div></div></div>
<div id="page-bookmarks" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="showPage('home',document.querySelectorAll('.nav-item')[0])">← Orqaga</button><div class="section-title"><h2>🔖 Saqlanganlar</h2></div><div id="bookmarks-list"></div></div>
<div id="page-wrong-answers" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="showPage('home',document.querySelectorAll('.nav-item')[0])">← Orqaga</button><div class="section-title"><h2>📝 Xato savollar</h2></div><div id="wrong-info" style="color:var(--text-gray);font-size:13px;margin-bottom:14px"></div><div id="wrong-list"></div></div>
<div id="page-wrong-review" class="page"><div class="test-topbar"><button class="back-btn" onclick="exitWrongReview()">← Orqaga</button><button class="test-finish" onclick="exitWrongReview()">✓ Tugatish</button></div><div class="test-progress-bar"><div class="test-progress-fill" id="wr-progress-fill"></div></div><div class="test-question-meta"><span id="wr-progress"></span><span id="wr-info"></span></div><div class="test-question-text" id="wr-question"></div><div id="wr-options"></div><div class="test-nav-row"><button class="btn-nav btn-prev" onclick="wrPrev()">‹ Oldingi</button><button class="btn-nav btn-next" id="wr-next-btn" onclick="wrNext()">Keyingi ›</button></div></div>
<div id="page-timeline" class="page">
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('home',document.querySelectorAll('.nav-item')[0])">← Orqaga</button>
<div class="section-title"><h2>🗺️ Interaktiv xarita</h2></div>
<div class="timeline-wrap">
<div class="timeline-map-wrap">
<svg id="tl-geo-svg" class="timeline-svg" viewBox="0 0 420 300"></svg>
<div class="map-controls">
<button class="map-btn" onclick="zoomGeoMap(1.35)">+</button>
<button class="map-btn" onclick="zoomGeoMap(0.74)">−</button>
<button class="map-btn" onclick="resetGeoMap()">⌖</button>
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
<div class="bottom-nav">
<div class="nav-item active" onclick="showPage('home',this)"><div class="nav-icon">🏠</div><span>Bosh sahifa</span></div>
<div class="nav-item" onclick="showPage('guides',this)"><div class="nav-icon">📖</div><span>Qo'llanmalar</span></div>
<div class="nav-item" onclick="showPage('tests',this)"><div class="nav-icon">📝</div><span>Testlar</span></div>
<div class="nav-item" onclick="showPage('profile',this)"><div class="nav-icon">👤</div><span>Profil</span></div>
</div>
<div id="confirm-finish" class="confirm-overlay"><div class="confirm-box"><div class="confirm-title">Testni yakunlamoqchimisiz?</div><div class="confirm-sub">Belgilanmagan savollar hisobga olinmaydi.</div><div class="confirm-actions"><button class="confirm-no" onclick="cancelFinishTest()">Yo'q</button><button class="confirm-yes" onclick="confirmFinishTest()">Ha</button></div></div></div>

<script>
document.addEventListener('contextmenu',e=>e.preventDefault());
document.addEventListener('copy',e=>{if(e.target&&e.target.tagName==='TEXTAREA')return;e.preventDefault();});
document.addEventListener('cut',e=>e.preventDefault());
document.addEventListener('selectstart',e=>e.preventDefault());
document.addEventListener('dragstart',e=>e.preventDefault());

var pdfIsOpen=false,testIsOpen=false,activeTestBook=null;
var FREE_BOOK="6-Qadimgi dunyo tarixi 2022",isGold=false;
var testBooks={};
var testBooksLoaded=false;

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
  if(pg==='profile')updateProfileStatus();
}
function showRecommendations(){showPage('recommendations',document.querySelectorAll('.nav-item')[3]);}
try{if(window.Telegram&&window.Telegram.WebApp){var tg=window.Telegram.WebApp;tg.ready&&tg.ready();tg.expand&&tg.expand();tg.setHeaderColor&&tg.setHeaderColor('#0B0F19');tg.setBackgroundColor&&tg.setBackgroundColor('#0B0F19');}}catch(e){}
var params=new URLSearchParams(window.location.search);
var tgUser=null;try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.initDataUnsafe)tgUser=window.Telegram.WebApp.initDataUnsafe.user||null;}catch(e){}
var un=params.get('name')||(tgUser&&tgUser.first_name)||'Foydalanuvchi';
var ui=params.get('id')||(tgUser&&tgUser.id)||'0';
document.getElementById('username').innerText=un;
document.getElementById('profile-name').innerText=un;
document.getElementById('profile-id').innerText=ui;

var folderNames=["6-Qadimgi dunyo tarixi 2022","7-Jahon tarixi 2022","7-O'zbekiston tarixi 2022","8-Jahon tarixi 2024","8-O'zbekiston tarixi 2023","9-Jahon tarixi 2024","9-O'zbekiston tarixi 2024","10-Jahon tarixi 2022","10-O'zbekiston tarixi 2022","11-Jahon tarixi 2025","11-O'zbekiston tarixi 2025"];
var guidePdfs = ''' + json.dumps(guidePdfs, ensure_ascii=False, separators=(",", ":")) + r''';
var timelineData = ''' + json.dumps(TIMELINE_DATA, ensure_ascii=False, separators=(",", ":")) + r''';

async function loadTestBooks(){
  try{
    var cached=localStorage.getItem('tarxon_test_books_v1');
    if(cached){
      var parsed=JSON.parse(cached);
      if(parsed&&parsed.data){testBooks=parsed.data;testBooksLoaded=true;renderTestFolderStats();updateHomePage();}
    }
  }catch(e){}
  try{
    var r=await fetch('/api/test-books',{cache:'default'});
    if(!r.ok)return;
    var etag=r.headers.get('ETag')||'';
    var data=await r.json();
    testBooks=data||{};
    testBooksLoaded=true;
    try{localStorage.setItem('tarxon_test_books_v1',JSON.stringify({etag:etag,data:testBooks}));}catch(e){}
    renderTestFolderStats();
    updateHomePage();
  }catch(e){}
}

var userBookmarks = {};
function loadBookmarks(){
  fetch('/get-bookmarks?user_id='+encodeURIComponent(ui))
    .then(r=>r.json())
    .then(d=>{userBookmarks=d.bookmarks||{};refreshBookmarkIcons();})
    .catch(()=>{});
}
function toggleBookmark(type,key,name,data){
  var existing=userBookmarks[key];
  var action=existing?'remove':'add';
  fetch('/bookmark',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,action:action,type:type,key:key,name:name,data:data||{}})})
    .then(r=>r.json()).then(d=>{if(d.ok){userBookmarks=d.bookmarks||{};refreshBookmarkIcons();showCopyToast(existing?'🗑 O\'chirildi':'❤️ Saqlandi');}}).catch(()=>{});
}
function refreshBookmarkIcons(){
  document.querySelectorAll('.bm-btn[data-bm-key]').forEach(btn=>{
    var k=btn.getAttribute('data-bm-key');
    btn.classList.toggle('saved',!!userBookmarks[k]);
    btn.textContent=userBookmarks[k]?'❤️':'🤍';
  });
}
function bookmarkKeyForTopic(book,idx){return 'topic:'+book+':'+idx;}

var searchTimer=null;
function initSearch(){
  var inp=document.getElementById('home-search-input');
  var inp2=document.getElementById('search-input');
  if(inp)inp.addEventListener('input',e=>doSearch(e.target.value));
  if(inp2)inp2.addEventListener('input',e=>doSearch(e.target.value));
}
function clearSearch(){
  ['home-search-input','search-input'].forEach(id=>{var el=document.getElementById(id);if(el)el.value='';});
  document.getElementById('search-results').innerHTML='';
  document.getElementById('home-search-clear').classList.remove('show');
  document.getElementById('search-clear').classList.remove('show');
  if(document.getElementById('page-search').classList.contains('active'))showPage('home',document.querySelectorAll('.nav-item')[0]);
}
function doSearch(q){
  var trimmed=(q||'').trim();
  ['home-search-clear','search-clear'].forEach(id=>{var el=document.getElementById(id);if(el)el.classList.toggle('show',trimmed.length>0);});
  if(trimmed.length<2){document.getElementById('search-results').innerHTML='';return;}
  if(searchTimer)clearTimeout(searchTimer);
  searchTimer=setTimeout(()=>{
    showPage('search');
    var box=document.getElementById('search-results');
    box.innerHTML='<div class="search-empty">🔍 Qidirilmoqda...</div>';
    fetch('/search?q='+encodeURIComponent(trimmed)).then(r=>r.json()).then(d=>renderSearchResults(d,trimmed)).catch(()=>{box.innerHTML='<div class="search-empty">❌ Xatolik</div>';});
  },350);
}
function highlightText(text,q){
  if(!q)return escapeHtml(text);
  var safeQ=q.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
  return escapeHtml(text).replace(new RegExp('('+safeQ+')','gi'),'<span style="background:rgba(229,184,75,.25);color:#E5B84B;padding:0 2px;border-radius:3px">$1</span>');
}
function renderSearchResults(d,q){
  var box=document.getElementById('search-results'),html='';
  var topics=d.topics||[],questions=d.questions||[],pdfs=d.pdfs||[];
  if(!topics.length&&!questions.length&&!pdfs.length){box.innerHTML='<div class="search-empty">😔 "'+escapeHtml(q)+'" bo\'yicha hech narsa topilmadi</div>';return;}
  if(pdfs.length){html+='<div class="search-section-title">📜 PDF Qo\'llanmalar ('+pdfs.length+')</div>';pdfs.forEach(p=>{html+='<div class="search-item" onclick="openPdfSearch(\''+escapeHtml(p.name).replace(/'/g,"\\'")+'\')"><div class="search-item-icon">📜</div><div class="search-item-info"><div class="search-item-title">'+highlightText(p.name,q)+'</div><div class="search-item-sub">Qo\'llanma</div></div><div style="color:#E5B84B">›</div></div>';});}
  if(topics.length){html+='<div class="search-section-title">📝 Mavzular ('+topics.length+')</div>';topics.forEach(t=>{html+='<div class="search-item" onclick="openTopicSearch(\''+escapeHtml(t.book).replace(/'/g,"\\'")+'\','+t.idx+')"><div class="search-item-icon">📝</div><div class="search-item-info"><div class="search-item-title">'+highlightText(t.title,q)+'</div><div class="search-item-sub">'+escapeHtml(t.book)+' · '+t.q_count+' savol</div></div><div style="color:#E5B84B">›</div></div>';});}
  if(questions.length){html+='<div class="search-section-title">❓ Savollar ('+questions.length+')</div>';questions.forEach(qq=>{html+='<div class="search-item" onclick="openTopicSearch(\''+escapeHtml(qq.book).replace(/'/g,"\\'")+'\','+qq.topic_idx+')"><div class="search-item-icon">❓</div><div class="search-item-info"><div class="search-item-title" style="font-size:13px">'+highlightText(qq.q,q)+'</div><div class="search-item-sub">'+escapeHtml(qq.topic_title)+'</div></div><div style="color:#E5B84B">›</div></div>';});}
  box.innerHTML=html;
}
function openPdfSearch(name){var pdfFile=guidePdfs[name];if(!pdfFile)return;if(!isGold&&name!==FREE_BOOK){showLockAlert();return;}openPdfInApp(name,window.location.origin+'/pdf/'+encodeURIComponent(pdfFile));}
function openTopicSearch(book,idx){if(!isGold&&book!==FREE_BOOK){showLockAlert();return;}currentBook=book;testIsOpen=true;saveTestBookToServer(book);openBook(book);setTimeout(()=>openIntro(idx),50);}

function openBookmarks(){showPage('bookmarks');renderBookmarks();}
function renderBookmarks(){
  var box=document.getElementById('bookmarks-list'),keys=Object.keys(userBookmarks);
  if(!keys.length){box.innerHTML='<div class="search-empty">🔖 Hali saqlangan narsalar yo\'q</div>';return;}
  keys.sort((a,b)=>(userBookmarks[b].ts||0)-(userBookmarks[a].ts||0));
  box.innerHTML=keys.map(k=>{var b=userBookmarks[k],icon=b.type==='pdf'?'📜':'📝',sub=b.type==='pdf'?'PDF qo\'llanma':((b.data&&b.data.book)||'Mavzu');return '<div class="search-item" onclick="openBookmarkItem(\''+escapeHtml(k).replace(/'/g,"\\'")+'\')"><div class="search-item-icon">'+icon+'</div><div class="search-item-info"><div class="search-item-title">'+escapeHtml(b.name||'')+'</div><div class="search-item-sub">'+escapeHtml(sub)+'</div></div><button class="bm-btn saved" onclick="event.stopPropagation();removeBookmark(\''+escapeHtml(k).replace(/'/g,"\\'")+'\')">❤️</button></div>';}).join('');
}
function removeBookmark(k){var b=userBookmarks[k];if(!b)return;toggleBookmark(b.type,k,b.name,b.data);setTimeout(renderBookmarks,300);}
function openBookmarkItem(k){var b=userBookmarks[k];if(!b)return;if(b.type==='pdf')openPdfSearch(b.name);else{var d=b.data||{};openTopicSearch(d.book||b.name,d.idx||0);}}

function openUserStats(){
  showPage('user-stats',document.querySelectorAll('.nav-item')[3]);
  fetch('/user-stats?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(renderUserStats).catch(()=>{document.getElementById('user-stats-content').innerHTML='<div class="search-empty">❌ Xatolik</div>';});
}
function renderUserStats(d){
  var box=document.getElementById('user-stats-content');
  var html='<div class="stats-grid"><div class="stat-box"><div class="val">'+(d.avg_pct||0)+'%</div><div class="lbl">O\'rtacha ball</div></div><div class="stat-box green"><div class="val">'+(d.completed_topics||0)+'/'+(d.total_topics||0)+'</div><div class="lbl">Mavzu tugatilgan</div></div><div class="stat-box"><div class="val">'+(d.total_attempts||0)+'</div><div class="lbl">Urinishlar</div></div><div class="stat-box red"><div class="val">'+(d.wrong_answers_count||0)+'</div><div class="lbl">Xato savollar</div></div></div>';
  if(d.books&&d.books.length){
    html+='<div class="section-title"><h2 style="font-size:16px">Fanlar bo\'yicha</h2></div>';
    d.books.forEach(b=>{html+='<div class="book-stat-row"><div class="book-stat-name">'+escapeHtml(b.book)+'</div><div class="book-stat-pct">'+b.avg_pct+'%</div></div>';});
  }
  box.innerHTML=html;
}

var wrongItems=[],wrongReviewState={list:[],currentIdx:0,answers:[]};
function openWrongAnswers(){
  showPage('wrong-answers');
  var box=document.getElementById('wrong-list');box.innerHTML='<div class="search-empty">Yuklanmoqda...</div>';
  fetch('/wrong-answers?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>{
    wrongItems=d.items||[];
    document.getElementById('wrong-info').innerHTML=wrongItems.length?'📊 Jami: <b>'+wrongItems.length+'</b> · 🔔 Tayyor: <b>'+(d.due_count||0)+'</b>':'';
    renderWrongList();
  }).catch(()=>{box.innerHTML='<div class="search-empty">❌ Xatolik</div>';});
}
function renderWrongList(){
  var box=document.getElementById('wrong-list');
  if(!wrongItems.length){box.innerHTML='<div class="search-empty">🎉 Xato savollar yo\'q!</div>';return;}
  var dueItems=wrongItems.filter(x=>x.is_due);
  var html=dueItems.length?'<button class="wrong-btn" onclick="startWrongReview()">▶️ Takrorlash ('+dueItems.length+')</button>':'';
  html+=wrongItems.map(item=>'<div class="wrong-card '+(item.is_due?'due':'')+'"><div class="wrong-top"><div class="wrong-meta">'+escapeHtml(item.topic_title||'')+'</div><div class="wrong-status '+(item.is_due?'due':'wait')+'">'+(item.is_due?'🔔 Bugun':'⏳ '+item.days_until+' kun')+'</div></div><div class="wrong-q">'+escapeHtml(item.q)+'</div></div>').join('');
  box.innerHTML=html;
}
function startWrongReview(){
  var due=wrongItems.filter(x=>x.is_due);if(!due.length)return;
  wrongReviewState.list=due.map(x=>({hash:x.hash,q:x.q,options:x.options.slice(),correct:x.correct,topic_title:x.topic_title}));
  wrongReviewState.currentIdx=0;wrongReviewState.answers=new Array(due.length).fill(null);
  showPage('wrong-review');renderWrongReview();
}
function renderWrongReview(){
  var s=wrongReviewState,item=s.list[s.currentIdx];if(!item)return;
  document.getElementById('wr-progress').innerText='Savol '+(s.currentIdx+1)+' / '+s.list.length;
  document.getElementById('wr-info').innerText=item.topic_title||'';
  document.getElementById('wr-progress-fill').style.width=((s.currentIdx+1)/s.list.length*100)+'%';
  document.getElementById('wr-question').textContent=item.q;
  var opts=document.getElementById('wr-options');opts.innerHTML='';
  ['A','B','C','D'].forEach((l,i)=>{
    var btn=document.createElement('button');btn.className='opt-btn';
    btn.innerHTML='<span class="opt-letter">'+l+'</span><span>'+escapeHtml(item.options[i])+'</span>';
    btn.onclick=()=>{
      var ok=(i===item.correct);
      fetch('/review-wrong',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,hash:item.hash,correct:ok})}).catch(()=>{});
      showCopyToast(ok?'✅ To\'g\'ri!':'❌ Xato');
      setTimeout(()=>{if(s.currentIdx<s.list.length-1){s.currentIdx++;renderWrongReview();}else exitWrongReview();},700);
    };
    opts.appendChild(btn);
  });
}
function wrPrev(){if(wrongReviewState.currentIdx>0){wrongReviewState.currentIdx--;renderWrongReview();}}
function wrNext(){if(wrongReviewState.currentIdx<wrongReviewState.list.length-1){wrongReviewState.currentIdx++;renderWrongReview();}}
function exitWrongReview(){openWrongAnswers();}

var currentTimelineIdx=0;
var geoMapState={loaded:false,loading:false,geojson:null,svg:null,gRoot:null,zoom:null,projection:null,path:null,width:420,height:300};
function setMapStatus(m){var el=document.getElementById('tl-map-status');if(el)el.textContent=m;}
async function fetchGeoJsonWorld(){
  var urls=['/geojson/countries-110m.json','https://cdn.jsdelivr.net/npm/world-atlas@2/countries-110m.json'];
  for(var i=0;i<urls.length;i++){
    try{var r=await fetch(urls[i],{cache:'force-cache'});if(!r.ok)continue;var topo=await r.json();if(topo.type==='Topology'&&window.topojson)return topojson.feature(topo,topo.objects.countries);if(topo.type==='FeatureCollection')return topo;}catch(e){}
  }
  return null;
}
async function ensureGeoMapLoaded(){
  if(geoMapState.loaded||geoMapState.loading||!window.d3)return;
  geoMapState.loading=true;
  var fc=await fetchGeoJsonWorld();
  if(fc){
    geoMapState.geojson=fc;
    var svg=d3.select('#tl-geo-svg');svg.selectAll('*').remove();
    var proj=d3.geoNaturalEarth1().center([64,38]).scale(150).translate([210,150]);
    var path=d3.geoPath().projection(proj);
    var gRoot=svg.append('g');
    gRoot.append('path').datum(d3.geoGraticule10()).attr('class','map-graticule').attr('d',path);
    gRoot.append('g').selectAll('path').data(fc.features).enter().append('path').attr('class','map-country').attr('d',path);
    gRoot.append('g').attr('class','markers-layer');
    var zoom=d3.zoom().scaleExtent([0.85,9]).on('zoom',e=>gRoot.attr('transform',e.transform));
    svg.call(zoom);
    geoMapState={loaded:true,loading:false,geojson:fc,svg:svg,gRoot:gRoot,zoom:zoom,projection:proj,path:path,width:420,height:300};
    renderGeoMapPeriod(timelineData[currentTimelineIdx]||timelineData[0]);
  }else geoMapState.loading=false;
}
function renderGeoMapPeriod(p){
  if(!p||!geoMapState.loaded)return;
  var active=new Set(p.countries||[]),color=p.color||'#E5B84B';
  geoMapState.gRoot.selectAll('path.map-country').style('fill',d=>{var n=(d.properties&&(d.properties.name||d.properties.NAME))||'';return active.has(n)?color+'AA':'#192438';});
  var ml=geoMapState.gRoot.select('g.markers-layer');ml.selectAll('*').remove();
  (p.markers||[]).forEach(m=>{var pt=geoMapState.projection(m.coords);if(!pt)return;ml.append('circle').attr('class','map-marker-dot').attr('cx',pt[0]).attr('cy',pt[1]).attr('r',4.2).attr('fill',color);ml.append('text').attr('class','map-marker-lbl').attr('x',pt[0]+6).attr('y',pt[1]+3).text(m.name);});
}
function zoomGeoMap(f){if(geoMapState.svg)geoMapState.svg.transition().duration(250).call(geoMapState.zoom.scaleBy,f);}
function resetGeoMap(){if(geoMapState.svg)geoMapState.svg.transition().duration(350).call(geoMapState.zoom.transform,d3.zoomIdentity);}
function openTimeline(){showPage('timeline');initTimeline();}
function initTimeline(){
  var dots=document.getElementById('tl-dots');
  if(dots&&!dots.children.length){timelineData.forEach((p,i)=>{var d=document.createElement('div');d.className='tl-dot';d.onclick=()=>{document.getElementById('tl-slider').value=i;selectTimelinePeriod(i);};dots.appendChild(d);});}
  ensureGeoMapLoaded();selectTimelinePeriod(currentTimelineIdx);
}
function selectTimelinePeriod(idx){
  idx=parseInt(idx,10);if(isNaN(idx)||idx<0||idx>=timelineData.length)return;
  currentTimelineIdx=idx;var p=timelineData[idx];
  document.querySelectorAll('.tl-dot').forEach((d,i)=>d.classList.toggle('active',i===idx));
  document.getElementById('tl-info').innerHTML='<div class="tl-period">'+escapeHtml(p.period)+'</div><div class="tl-title">'+escapeHtml(p.title)+'</div><div class="tl-desc">'+escapeHtml(p.desc)+'</div><div class="tl-countries">🌍 Hududlar: '+escapeHtml((p.countries||[]).join(', '))+'</div>';
  renderGeoMapPeriod(p);
}

function renderFolders(id,data,isTest){
  var grid=document.getElementById(id);if(!grid)return;grid.innerHTML='';
  data.forEach(item=>{
    var div=document.createElement('div');div.className='folder-card';
    div.innerHTML=(item.icon?'<span class="f-icon">'+item.icon+'</span>':'')+'<span class="f-name">'+item.name+'</span>';
    if(!isGold&&item.name!==FREE_BOOK){div.classList.add('locked');div.innerHTML+='<span class="lock-ic">🔒</span>';}
    div.onclick=()=>{
      if(!isGold&&item.name!==FREE_BOOK){showLockAlert();return;}
      if(isTest)openBook(item.name);
      else{var pf=guidePdfs[item.name];if(!pf)return;openPdfInApp(item.name,window.location.origin+'/pdf/'+encodeURIComponent(pf));}
    };
    grid.appendChild(div);
  });
}
function showLockAlert(){alert('🔒 Bu bo‘lim GOLD status uchun.');}
function renderTestFolderStats(){
  var grid=document.getElementById('tests-grid');if(!grid)return;
  grid.querySelectorAll('.folder-card').forEach(card=>{
    var el=card.querySelector('.f-name');if(!el)return;
    var pct=getLastBookPct(el.textContent),circ=2*Math.PI*16,color=pct>=70?'#22C55E':pct>=40?'#E5B84B':'#EF4444';
    var ex=card.querySelector('.f-ring');if(ex)ex.remove();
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
function saveLastPageToServer(url,idx){try{var p=JSON.stringify({user_id:ui,url:url,page:idx});if(navigator.sendBeacon)navigator.sendBeacon('/save-page',new Blob([p],{type:'application/json'}));else fetch('/save-page',{method:'POST',headers:{'Content-Type':'application/json'},body:p}).catch(()=>{});}catch(e){}}
function saveLastPage(idx){currentVisiblePage=idx;if(currentPdfUrl){try{localStorage.setItem('tarxon_lastpage_'+currentPdfUrl,String(idx));}catch(e){}saveLastPageToServer(currentPdfUrl,idx);}}
function restoreLastPageFromServer(cb){if(!currentPdfUrl){cb(0);return;}fetch('/get-page?user_id='+encodeURIComponent(ui)+'&url='+encodeURIComponent(currentPdfUrl)).then(r=>r.json()).then(d=>cb(d&&typeof d.page==='number'?d.page:0)).catch(()=>cb(0));}
function setupPageObserver(){
  var c=document.getElementById('pdf-container'),w=document.getElementById('pdf-pages-wrap');
  var cs=w.querySelectorAll('.pdf-canvas-el');if(!cs.length)return;
  if(pageObserver)pageObserver.disconnect();
  pageObserver=new IntersectionObserver(entries=>{
    var best=null,br=-1;
    entries.forEach(en=>{if(en.isIntersecting&&en.intersectionRatio>br){br=en.intersectionRatio;best=en.target;}});
    if(best){var idx=parseInt(best.getAttribute('data-page-index'),10);if(!isNaN(idx))saveLastPage(idx);}
  },{root:c,threshold:[0.2,0.6,0.9]});
  cs.forEach((el,i)=>{el.setAttribute('data-page-index',i);pageObserver.observe(el);});
}
function scrollToPageIndex(idx){var cs=document.querySelectorAll('.pdf-canvas-el');if(cs[idx])cs[idx].scrollIntoView({block:'start'});}
function setPdfMode(m){document.body.classList.toggle('pdf-night',m==='night');try{localStorage.setItem('tarxon_pdf_mode',m);}catch(e){}}
function loadPdfMode(){var m='day';try{m=localStorage.getItem('tarxon_pdf_mode')||'day';}catch(e){}setPdfMode(m);}
function downloadPdf(){if(!currentPdfUrl)return;var u=currentPdfUrl+(currentPdfUrl.indexOf('?')>=0?'&':'?')+'download=1';window.open(u,'_blank');}
async function openPdfInApp(title,url){
  currentPdfUrl=url;currentZoom=1;currentVisiblePage=0;pdfIsOpen=true;
  try{localStorage.setItem('tarxon_lastpdf_name_'+ui,title);}catch(e){}
  document.getElementById('pdf-title').innerText=title;
  switchPage('pdf');loadPdfMode();
  var container=document.getElementById('pdf-container'),wrap=document.getElementById('pdf-pages-wrap');
  wrap.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">PDF yuklanmoqda...</div>';
  if(!window.pdfjsLib){wrap.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">PDF.js yuklanmadi</div>';return;}
  try{
    var pdf=await pdfjsLib.getDocument(url).promise;
    wrap.innerHTML='';
    var cw=container.clientWidth||window.innerWidth,dpr=Math.min(window.devicePixelRatio||1,2);
    var first=await pdf.getPage(1),bv=first.getViewport({scale:1});
    var renderScale=((cw-20)/bv.width)*dpr;
    for(var n=1;n<=pdf.numPages;n++){
      var page=await pdf.getPage(n),vp=page.getViewport({scale:renderScale});
      var canvas=document.createElement('canvas');canvas.className='pdf-canvas-el';
      canvas.width=vp.width;canvas.height=vp.height;
      canvas.style.width=(vp.width/dpr)+'px';canvas.style.height=(vp.height/dpr)+'px';
      wrap.appendChild(canvas);
      if(n<=2)await page.render({canvasContext:canvas.getContext('2d'),viewport:vp}).promise;
      else (function(pg,cv,v){setTimeout(()=>pg.render({canvasContext:cv.getContext('2d'),viewport:v}),n*25);})(page,canvas,vp);
    }
    setupPageObserver();
    restoreLastPageFromServer(p=>{if(p>0)scrollToPageIndex(p);});
  }catch(e){wrap.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">PDF yuklab bo‘lmadi</div>';}
}
function closePdf(){
  if(currentPdfUrl)saveLastPageToServer(currentPdfUrl,currentVisiblePage);
  if(pageObserver)pageObserver.disconnect();
  document.getElementById('pdf-pages-wrap').innerHTML='';
  currentPdfUrl=null;pdfIsOpen=false;
  document.body.classList.remove('pdf-fullscreen','pdf-landscape');
  switchPage('guides');
}

var guidesData=folderNames.map(n=>({name:n,icon:'📜'}));
var testsData=folderNames.map(n=>({name:n,icon:''}));
var currentBook=null,currentTopicIndex=0,currentIndex=0,answers=[],currentQuestions=[];
var attempts={};
try{attempts=JSON.parse(localStorage.getItem('tarxon_attempts')||'{}');}catch(e){attempts={};}

function loadAttemptsFromServer(){
  fetch('/get-attempts?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>{
    if(d&&d.attempts&&Object.keys(d.attempts).length){
      attempts=d.attempts;
      try{localStorage.setItem('tarxon_attempts',JSON.stringify(attempts));}catch(e){}
      renderTestFolderStats();updateHomePage();
    }
  }).catch(()=>{});
}
function shuffleArray(arr){var a=arr.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}
function switchPage(id){document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));var p=document.getElementById('page-'+id);if(p)p.classList.add('active');window.scrollTo(0,0);}
function saveTestBookToServer(bookName){
  try{var p=JSON.stringify({user_id:ui,book:bookName||''});if(navigator.sendBeacon)navigator.sendBeacon('/save-book',new Blob([p],{type:'application/json'}));else fetch('/save-book',{method:'POST',headers:{'Content-Type':'application/json'},body:p}).catch(()=>{});}catch(e){}
  try{localStorage.setItem('tarxon_lastbook_'+ui,bookName||'');}catch(e){}
}
function restoreTestBookFromServer(cb){
  fetch('/get-book?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>cb(d&&d.book?d.book:null)).catch(()=>cb(null));
}
function openBook(bookName){
  if(!isGold&&bookName!==FREE_BOOK){showLockAlert();return;}
  if(!testBooksLoaded){loadTestBooks().then(()=>openBook(bookName));return;}
  currentBook=bookName;activeTestBook=bookName;testIsOpen=true;saveTestBookToServer(bookName);
  var topics=testBooks[bookName]||[];
  document.getElementById('topics-title').innerText=bookName;
  document.getElementById('topics-count').innerText=topics.length+' mavzu';
  var list=document.getElementById('topics-list');list.innerHTML='';
  topics.forEach((topic,idx)=>{
    var list2=attempts[bookName+'_'+idx]||[];
    var pct=list2.length?list2[list2.length-1].pct:0;
    var color=pct>=70?'#22C55E':pct>=40?'#E5B84B':'#EF4444';
    var bmKey=bookmarkKeyForTopic(bookName,idx),isSaved=!!userBookmarks[bmKey];
    var div=document.createElement('div');div.className='topic-item';
    div.innerHTML='<div class="topic-top"><span class="topic-icon">📝</span><div style="flex:1;min-width:0"><div class="topic-name">'+escapeHtml(topic.title)+'</div><div class="topic-count">'+topic.questions.length+' savol</div></div><button class="bm-btn '+(isSaved?'saved':'')+'" data-bm-key="'+escapeHtml(bmKey)+'" onclick="event.stopPropagation();toggleBookmark(\'topic\',\''+escapeHtml(bmKey)+'\',\''+escapeHtml(topic.title).replace(/'/g,"\\'")+'\',{book:\''+escapeHtml(bookName).replace(/'/g,"\\'")+'\',idx:'+idx+'})">'+(isSaved?'❤️':'🤍')+'</button></div><div class="topic-progress"><div class="topic-progress-top"><div class="topic-progress-pct" style="color:'+color+'">'+pct+'%</div></div><div class="topic-progress-bar"><div class="topic-progress-fill" style="width:'+pct+'%;background:'+color+'"></div></div></div>';
    div.onclick=()=>openIntro(idx);list.appendChild(div);
  });
  switchPage('topics');
}
function openIntro(idx){
  currentTopicIndex=idx;var topic=testBooks[currentBook][idx],prev=attempts[currentBook+'_'+idx]||[];
  document.getElementById('intro-title').innerText=topic.title;
  document.getElementById('intro-meta').innerText='📋 '+topic.questions.length+' savol · ⏱ Vaqtsiz';
  document.getElementById('start-btn').innerText=prev.length?'↻ Qayta ishlash':'▷ Boshlash';
  switchPage('test-intro');
}
function startTopic(){
  var qs=testBooks[currentBook][currentTopicIndex].questions;
  currentQuestions=shuffleArray(qs.map((q,i)=>({q,origIdx:i}))).map(({q,origIdx})=>{
    var shuf=shuffleArray(q.options.map((t,i)=>({text:t,origIndex:i})));
    var opts=[],corr=-1;shuf.forEach((o,i)=>{opts.push(o.text);if(o.origIndex===q.correct)corr=i;});
    return {q:q.q,options:opts,correct:corr,explain:q.explain||'',orig_q_idx:origIdx};
  });
  currentIndex=0;answers=currentQuestions.map(()=>null);switchPage('test-run');showQuestion();
}
function showQuestion(){
  var q=currentQuestions[currentIndex],total=currentQuestions.length;
  document.getElementById('test-progress').innerText='Savol '+(currentIndex+1)+' / '+total;
  document.getElementById('test-marked').innerText=answers.filter(a=>a!==null).length+'/'+total+' belgilandi';
  document.getElementById('test-progress-fill').style.width=((currentIndex+1)/total*100)+'%';
  document.getElementById('test-question').innerText=q.q;
  var opts=document.getElementById('test-options');opts.innerHTML='';
  ['A','B','C','D'].forEach((l,i)=>{
    var btn=document.createElement('button');btn.className='opt-btn'+(answers[currentIndex]===i?' selected':'');
    btn.innerHTML='<span class="opt-letter">'+l+'</span><span>'+escapeHtml(q.options[i])+'</span>';
    btn.onclick=()=>{answers[currentIndex]=i;showQuestion();};opts.appendChild(btn);
  });
  document.getElementById('btn-next-q').style.display=(currentIndex>=total-1)?'none':'block';
}
function nextQuestion(){if(currentIndex<currentQuestions.length-1){currentIndex++;showQuestion();}else finishTest();}
function prevQuestion(){if(currentIndex>0){currentIndex--;showQuestion();}}
function askFinishTest(){document.getElementById('confirm-finish').classList.add('show');}
function cancelFinishTest(){document.getElementById('confirm-finish').classList.remove('show');}
function confirmFinishTest(){document.getElementById('confirm-finish').classList.remove('show');finishTest();}
function finishTest(){
  var correct=0,wrong=0,unanswered=0;
  currentQuestions.forEach((q,i)=>{if(answers[i]===null)unanswered++;else if(answers[i]===q.correct)correct++;else{wrong++;saveWrongAnswer(q.orig_q_idx);}});
  var pct=Math.round(correct/currentQuestions.length*100),key=currentBook+'_'+currentTopicIndex;
  if(!attempts[key])attempts[key]=[];
  var att={date:new Date().toLocaleDateString('uz-UZ'),pct:pct,correct:correct,wrong:wrong,unanswered:unanswered,total:currentQuestions.length,answers:answers.slice(),ts:Date.now()};
  attempts[key].push(att);
  try{localStorage.setItem('tarxon_attempts',JSON.stringify(attempts));}catch(e){}
  fetch('/save-attempt',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,key:key,attempt:att})}).catch(()=>{});
  switchPage('result');
  document.getElementById('result-pct').innerText=pct+'%';
  var circle=document.getElementById('result-fill'),circ=2*Math.PI*68;
  circle.style.strokeDasharray=circ;circle.style.strokeDashoffset=circ*(1-pct/100);
  circle.style.stroke=pct>=70?'#22C55E':pct>=40?'#E5B84B':'#EF4444';
  document.getElementById('result-sub').innerText=testBooks[currentBook][currentTopicIndex].title;
  document.getElementById('res-correct').innerText=correct;document.getElementById('res-wrong').innerText=wrong;document.getElementById('res-unanswered').innerText=unanswered;
  document.getElementById('result-title').innerText=pct>=70?'Ajoyib natija! 🎉':pct>=40?'Yaxshi 👍':'Mashq qiling 💪';
}
function saveWrongAnswer(origQIdx){fetch('/save-wrong',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,book:currentBook,topic_idx:currentTopicIndex,q_idx:origQIdx})}).catch(()=>{});}
function retryTest(){startTopic();}
function goBackToTests(){activeTestBook=null;testIsOpen=false;saveTestBookToServer('');switchPage('tests');}
function goBackToTopics(){switchPage('topics');}
function goBackToIntro(){switchPage('test-intro');}
function goBackToResult(){switchPage('result');}
function openResultsList(){
  var list=attempts[currentBook+'_'+currentTopicIndex]||[],box=document.getElementById('attempts-list');
  box.innerHTML=list.length?list.slice().reverse().map((a,i)=>'<div class="attempt-item"><div class="attempt-top"><span class="attempt-badge '+(a.pct>=70?'high':a.pct>=40?'mid':'low')+'">'+a.pct+'%</span><span>›</span></div><div class="attempt-name">'+(list.length-i)+'-urinish</div><div class="attempt-meta">📅 '+a.date+' · 🎯 '+a.correct+'/'+a.total+'</div></div>').join(''):'<div style="color:#8A94A6;text-align:center;padding:30px">Urinishlar yo‘q</div>';
  switchPage('attempts');
}
var reviewAnswers=null;
function openReview(){var list=attempts[currentBook+'_'+currentTopicIndex]||[];reviewAnswers=list.length?list[list.length-1].answers:answers;showReview();switchPage('review');}
function showReview(){
  var box=document.getElementById('review-list');box.innerHTML='';
  currentQuestions.forEach((q,idx)=>{
    var ua=reviewAnswers?reviewAnswers[idx]:null,ok=ua===q.correct,un=ua===null;
    var card=document.createElement('div');card.className='review-card';
    card.innerHTML='<div class="review-q-num"><span>'+(idx+1)+'-savol</span><span class="review-status '+(un?'unanswered':ok?'correct':'wrong')+'">'+(un?'Javobsiz':ok?'✓ To‘g‘ri':'✕ Xato')+'</span></div><div class="review-q-text"></div>';
    card.querySelector('.review-q-text').textContent=q.q;
    q.options.forEach((opt,oi)=>{
      var cls=oi===q.correct?'correct':(!un&&oi===ua&&!ok?'wrong':'');
      card.innerHTML+='<div class="review-opt '+cls+'"><span class="letter">'+['A','B','C','D'][oi]+'</span><span>'+escapeHtml(opt)+'</span></div>';
    });
    card.innerHTML+='<div class="review-explain"><b>Izoh: </b>'+escapeHtml(q.explain||'Izoh yo‘q.')+'</div>';
    box.appendChild(card);
  });
}

var currentUserStatus={status:'FREE',expires:0,days_left:0,streak:0,best_streak:0};
function updateProfileStatus(){
  var pill=document.getElementById('profile-status-pill'),subInfo=document.getElementById('profile-sub-info');
  isGold=(currentUserStatus.status==='GOLD');
  if(pill){pill.className='status-pill '+(isGold?'gold':'free');pill.textContent='STATUS: '+(isGold?'👑 GOLD':'🔓 FREE');}
  if(subInfo){if(isGold&&currentUserStatus.days_left>0){subInfo.style.display='inline-flex';subInfo.textContent='📅 Obuna: '+currentUserStatus.days_left+' kun';}else subInfo.style.display='none';}
  var sp=document.getElementById('profile-streak');
  if(sp){if(currentUserStatus.streak>0){sp.style.display='inline-flex';document.getElementById('streak-count').textContent=currentUserStatus.streak;}else sp.style.display='none';}
  renderFolders('guides-grid',guidesData,false);renderFolders('tests-grid',testsData,true);renderTestFolderStats();
}
function updateExpireBanner(){
  var b=document.getElementById('expire-banner'),t=document.getElementById('expire-banner-text');
  if(isGold&&currentUserStatus.days_left>0&&currentUserStatus.days_left<=3){b.classList.add('show');t.textContent='Obunangiz tugashiga '+currentUserStatus.days_left+' kun qoldi!';}else b.classList.remove('show');
}
function refreshUserStatus(){
  fetch('/get-user-status?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>{
    if(d){currentUserStatus=d;updateProfileStatus();updateExpireBanner();}
  }).catch(()=>{});
}
function openSupport(){window.open('https://t.me/TARIXON_BEK','_blank');}
function shareApp(){window.open('https://t.me/share/url?url='+encodeURIComponent('https://t.me/tarixonbot'),'_blank');}
var copyToastTimer=null;
function showCopyToast(text){var t=document.getElementById('copy-toast');t.textContent=text||'✅ Nusxa olindi!';t.classList.add('show');clearTimeout(copyToastTimer);copyToastTimer=setTimeout(()=>t.classList.remove('show'),2200);}
function copyCardNumber(){navigator.clipboard&&navigator.clipboard.writeText('4073420083937080').then(()=>showCopyToast('✅ Nusxa olindi!')).catch(()=>showCopyToast('✅ Nusxa olindi!'));}
function openReceiptUpload(){window.open('https://t.me/TARIXON_BEK?text='+encodeURIComponent('ID: '+ui),'_blank');}

var todayHistoryCache=null;
function loadTodayHistory(){
  if(todayHistoryCache){renderTodayHistory(todayHistoryCache);return;}
  fetch('/today-history').then(r=>r.json()).then(d=>{todayHistoryCache=d;renderTodayHistory(d);}).catch(()=>{});
}
function renderTodayHistory(d){
  var card=document.getElementById('home-history-card'),events=d&&d.events?d.events:[];
  if(!events.length&&!d.fact){card.style.display='none';return;}
  card.style.display='block';
  document.getElementById('hdc-date').textContent=d.date||'';
  var box=document.getElementById('hdc-events');box.innerHTML='';
  if(events.length)events.forEach(e=>box.innerHTML+='<div class="hdc-event"><span class="year">'+(e.year||'—')+'</span><span>'+escapeHtml(e.text)+'</span></div>');
  else box.innerHTML='<div class="hdc-fact">💡 '+escapeHtml(d.fact)+'</div>';
}
function escapeHtml(text){var d=document.createElement('div');d.textContent=String(text||'');return d.innerHTML;}
function openLeaderboard(){
  showPage('leaderboard',document.querySelectorAll('.nav-item')[0]);
  fetch('/get-leaderboard?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>{
    var list=d.leaderboard||[],box=document.getElementById('leaderboard-list');
    box.innerHTML=list.length?list.map((u,i)=>'<div class="lb-item '+(String(u.uid)===String(ui)?'me':'')+'"><div class="lb-rank">'+(i+1)+'.</div><div class="lb-info"><div class="lb-name">'+escapeHtml(u.name)+'</div><div class="lb-stats">'+u.attempts+' ta test</div></div><div class="lb-avg">'+u.avg+'%</div></div>').join(''):'<div class="search-empty">Reyting bo‘sh</div>';
  });
}
function updateHomePage(){
  var lastPdfName=null;try{lastPdfName=localStorage.getItem('tarxon_lastpdf_name_'+ui);}catch(e){}
  var agt=document.getElementById('home-active-guide-title');if(agt)agt.innerText=(lastPdfName&&guidePdfs[lastPdfName])?lastPdfName:FREE_BOOK;
  var recBox=document.getElementById('home-recommended');if(!recBox)return;
  var items=[];
  for(var bk in testBooks){var ts=testBooks[bk]||[];for(var ti=0;ti<ts.length;ti++){var list=attempts[bk+'_'+ti]||[];items.push({book:bk,idx:ti,title:ts[ti].title,pct:list.length?list[list.length-1].pct:0});}}
  items.sort((a,b)=>a.pct-b.pct);
  recBox.innerHTML=items.slice(0,3).map(it=>'<div class="rec-card" onclick="currentBook=\''+escapeHtml(it.book).replace(/'/g,"\\'")+'\';openIntro('+it.idx+')"><div class="badge-open">'+it.pct+'%</div><div class="rec-title">'+escapeHtml(it.title)+'</div><div class="icon-big">📜</div></div>').join('');
  updateExpireBanner();loadTodayHistory();
}
function continueLastPdf(){
  var lastPdfName=null;try{lastPdfName=localStorage.getItem('tarxon_lastpdf_name_'+ui);}catch(e){}
  var name=(lastPdfName&&guidePdfs[lastPdfName])?lastPdfName:FREE_BOOK;
  openPdfInApp(name,window.location.origin+'/pdf/'+encodeURIComponent(guidePdfs[name]));
}

renderFolders('guides-grid',guidesData,false);
renderFolders('tests-grid',testsData,true);
loadPdfMode();updateHomePage();renderTestFolderStats();updateProfileStatus();initSearch();
setTimeout(()=>{
  if(ui&&ui!=='0')fetch('/register-user?user_id='+encodeURIComponent(ui)+'&name='+encodeURIComponent(un)).catch(()=>{});
  refreshUserStatus();loadAttemptsFromServer();loadBookmarks();loadTestBooks();
},80);
</script>
</body></html>
'''

BLOCKED_HTML = "<html><body style='background:#0B0F19;color:#fff;font-family:sans-serif;text-align:center;padding-top:80px'><h2>⛔ Siz TARIXON botidan chiqarilgansiz.</h2></body></html>"

async def handle_page(request: web.Request) -> web.Response:
    uid = request.query.get("id")
    if uid and is_blocked(uid):
        return web.Response(text=BLOCKED_HTML, content_type="text/html", charset="utf-8")
    return web.Response(
        text=HTML_PAGE,
        content_type="text/html",
        charset="utf-8",
        headers={"Cache-Control": "public, max-age=300"},
    )

async def handle_api_test_books(request: web.Request) -> web.Response:
    if request.headers.get("If-None-Match") == TEST_BOOKS_ETAG:
        return web.Response(status=304, headers={"ETag": TEST_BOOKS_ETAG, "Cache-Control": "public, max-age=3600"})
    return web.Response(
        text=TEST_BOOKS_JSON,
        content_type="application/json",
        charset="utf-8",
        headers={"ETag": TEST_BOOKS_ETAG, "Cache-Control": "public, max-age=3600"},
    )

async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="OK", content_type="text/plain")

async def handle_geojson_map(request: web.Request) -> web.Response:
    local_topo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "countries-110m.json")
    if os.path.exists(local_topo):
        try:
            with open(local_topo, "r", encoding="utf-8") as f:
                return web.Response(
                    text=f.read(),
                    content_type="application/json",
                    headers={"Access-Control-Allow-Origin": "*", "Cache-Control": "public, max-age=86400"},
                )
        except Exception:
            pass
    return web.Response(status=404, text="Local TopoJSON not found")

async def handle_pdf(request: web.Request) -> web.Response:
    filename = request.match_info["filename"]
    download = request.query.get("download") == "1"
    url = f"{GUIDES_BASE_URL}/{quote(filename)}"
    assert HTTP_SESSION is not None
    try:
        async with HTTP_SESSION.get(url) as resp:
            if resp.status != 200:
                return web.Response(status=404, text="PDF topilmadi")
            data = await resp.read()
    except Exception:
        return web.Response(status=504, text="PDF yuklashda vaqt tugadi")
    disposition = "attachment" if download else "inline"
    return web.Response(
        body=data,
        content_type="application/pdf",
        headers={
            "Content-Disposition": f'{disposition}; filename="{filename}"',
            "Access-Control-Allow-Origin": "*",
            "Cache-Control": "public, max-age=86400",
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
    return web.json_response({"page": last_pages.get(f"{request.query.get('user_id','0')}::{request.query.get('url','')}", 0)})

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
    return web.json_response({"book": last_books.get(str(request.query.get("user_id", "0")), "")})

async def handle_get_user_status(request: web.Request) -> web.Response:
    uid = str(request.query.get("user_id", "0"))
    data = get_user_status_data(uid)
    u_info = users.get(uid, {})
    if not isinstance(u_info, dict):
        u_info = {}
    data["streak"] = int(u_info.get("streak", 0))
    data["best_streak"] = int(u_info.get("best_streak", 0))
    return web.json_response(data)

async def handle_register_user(request: web.Request) -> web.Response:
    uid = request.query.get("user_id", "0")
    name = request.query.get("name", "Foydalanuvchi")
    if uid and uid != "0" and not is_blocked(uid):
        register_user(uid, name)
    return web.json_response({"ok": True})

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
        if not isinstance(u_att, dict):
            u_att = {}
        lst = u_att.get(key, [])
        if not isinstance(lst, list):
            lst = []
        lst.append(attempt)
        u_att[key] = lst
        attempts[uid] = u_att
        save_user_attempts(uid)
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_get_attempts(request: web.Request) -> web.Response:
    uid = str(request.query.get("user_id", "0"))
    data = attempts.get(uid, {})
    return web.json_response({"attempts": data if isinstance(data, dict) else {}})

async def handle_today_history(request: web.Request) -> web.Response:
    uzb_now = datetime.now(UZB_TZ)
    key = uzb_now.strftime("%m-%d")
    events = HISTORY_DATES.get(key, [])
    if not events:
        doy = uzb_now.timetuple().tm_yday
        return web.json_response({"date": key, "events": [], "fact": HISTORY_FACTS[doy % len(HISTORY_FACTS)], "quote": HISTORY_QUOTES[doy % len(HISTORY_QUOTES)]})
    return web.json_response({"date": key, "events": events})

async def handle_get_leaderboard(request: web.Request) -> web.Response:
    my_uid = str(request.query.get("user_id", "0"))
    cutoff = int(time.time()) - 30 * 86400
    scores = []
    for uid, u_att in attempts.items():
        if not isinstance(u_att, dict):
            continue
        u_info = users.get(str(uid), {})
        if isinstance(u_info, dict) and u_info.get("blocked"):
            continue
        total = total_pct = 0
        for _, lst in u_att.items():
            if not isinstance(lst, list):
                continue
            for a in lst:
                if isinstance(a, dict) and attempt_ts(a) >= cutoff and isinstance(a.get("pct"), (int, float)):
                    total += 1
                    total_pct += a["pct"]
        if total >= 3:
            scores.append({"uid": str(uid), "name": u_info.get("name", "Foydalanuvchi") if isinstance(u_info, dict) else "Foydalanuvchi", "attempts": total, "avg": round(total_pct / total)})
    scores.sort(key=lambda x: (-x["avg"], -x["attempts"]))
    return web.json_response({"leaderboard": scores[:10]})

async def handle_search(request: web.Request) -> web.Response:
    q = (request.query.get("q") or "").strip().lower()
    result = {"topics": [], "questions": [], "pdfs": []}
    if len(q) < 2:
        return web.json_response(result)
    for book_name, topics in TEST_BOOKS.items():
        for t_idx, topic in enumerate(topics):
            if q in topic.get("title", "").lower():
                result["topics"].append({"book": book_name, "idx": t_idx, "title": topic["title"], "q_count": len(topic.get("questions", []))})
            for q_idx, question in enumerate(topic.get("questions", [])):
                if q in question.get("q", "").lower() or any(q in opt.lower() for opt in question.get("options", [])):
                    result["questions"].append({"book": book_name, "topic_idx": t_idx, "q_idx": q_idx, "topic_title": topic["title"], "q": question["q"][:140]})
                    if len(result["questions"]) >= 25:
                        break
            if len(result["questions"]) >= 25:
                break
        if len(result["questions"]) >= 25:
            break
    for name in guidePdfs:
        if q in name.lower():
            result["pdfs"].append({"name": name})
    return web.json_response(result)

async def handle_bookmark(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(data.get("user_id", "0"))
        if is_blocked(uid):
            return web.json_response({"ok": False}, status=403)
        action, key = data.get("action", "add"), data.get("key", "")
        u_bm = bookmarks.get(uid, {})
        if not isinstance(u_bm, dict):
            u_bm = {}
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
    bm = bookmarks.get(str(request.query.get("user_id", "0")), {})
    return web.json_response({"bookmarks": bm if isinstance(bm, dict) else {}})

async def handle_user_stats(request: web.Request) -> web.Response:
    uid = str(request.query.get("user_id", "0"))
    u_att = attempts.get(uid, {})
    if not isinstance(u_att, dict):
        u_att = {}
    total_attempts = total_correct = total_questions = completed_topics = 0
    all_pcts, book_attempts = [], {}
    for key, lst in u_att.items():
        if not isinstance(lst, list):
            continue
        book = key.rsplit("_", 1)[0]
        if lst and isinstance(lst[-1], dict) and lst[-1].get("pct", 0) >= 70:
            completed_topics += 1
        for a in lst:
            if isinstance(a, dict):
                total_attempts += 1
                total_correct += a.get("correct", 0)
                total_questions += a.get("total", 0)
                pct = a.get("pct", 0)
                all_pcts.append(pct)
                book_attempts.setdefault(book, []).append(pct)
    book_list = sorted([{"book": b, "attempts": len(p), "avg_pct": round(sum(p) / len(p))} for b, p in book_attempts.items() if p], key=lambda x: -x["avg_pct"])
    u_wrong = wrong_answers.get(uid, {})
    return web.json_response({
        "total_attempts": total_attempts,
        "total_correct": total_correct,
        "total_questions": total_questions,
        "avg_pct": round(sum(all_pcts) / len(all_pcts)) if all_pcts else 0,
        "completed_topics": completed_topics,
        "total_topics": sum(len(ts) for ts in TEST_BOOKS.values()),
        "books": book_list,
        "wrong_answers_count": len(u_wrong) if isinstance(u_wrong, dict) else 0,
    })

async def handle_save_wrong(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid = str(data.get("user_id", "0"))
        if is_blocked(uid):
            return web.json_response({"ok": False}, status=403)
        book, topic_idx, q_idx = data.get("book"), int(data.get("topic_idx", 0)), int(data.get("q_idx", 0))
        topics = TEST_BOOKS.get(book, [])
        if topic_idx >= len(topics):
            return web.json_response({"ok": False}, status=400)
        topic = topics[topic_idx]
        questions = topic.get("questions", [])
        if q_idx >= len(questions):
            return web.json_response({"ok": False}, status=400)
        q = questions[q_idx]
        h = q_hash(book, topic_idx, q_idx, q.get("q", ""))
        now = int(time.time())
        u_wrong = wrong_answers.get(uid, {})
        if not isinstance(u_wrong, dict):
            u_wrong = {}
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
    uid = str(request.query.get("user_id", "0"))
    now = int(time.time())
    u_wrong = wrong_answers.get(uid, {})
    items, due_count = [], 0
    if isinstance(u_wrong, dict):
        for h, e in u_wrong.items():
            if not isinstance(e, dict):
                continue
            nd = int(e.get("next_due", 0))
            is_due = nd <= now
            if is_due:
                due_count += 1
            items.append({"hash": h, "topic_title": e.get("topic_title", ""), "q": e.get("q", ""), "options": e.get("options", []), "correct": e.get("correct", 0), "is_due": is_due, "days_until": max(0, (nd - now) // 86400) if nd > now else 0})
    items.sort(key=lambda x: x["days_until"])
    return web.json_response({"items": items, "due_count": due_count})

async def handle_review_wrong(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        uid, h, correct = str(data.get("user_id", "0")), data.get("hash", ""), bool(data.get("correct", False))
        u_wrong = wrong_answers.get(uid, {})
        if not isinstance(u_wrong, dict) or h not in u_wrong:
            return web.json_response({"ok": False}, status=404)
        e, now = u_wrong[h], int(time.time())
        if correct:
            e["correct_count"] = int(e.get("correct_count", 0)) + 1
            idx = min(int(e.get("interval_idx", 0)) + 1, len(SRS_INTERVALS) - 1)
            e["interval_idx"] = idx
            e["next_due"] = now + SRS_INTERVALS[idx] * 86400
        else:
            e["wrong_count"] = int(e.get("wrong_count", 0)) + 1
            e["interval_idx"] = 0
            e["next_due"] = now + SRS_INTERVALS[0] * 86400
        wrong_answers[uid] = u_wrong
        save_wrong()
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_timeline(request: web.Request) -> web.Response:
    return web.json_response({"periods": TIMELINE_DATA})

async def start_web_server():
    global HTTP_SESSION
    HTTP_SESSION = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=25))
    app = web.Application()
    app.router.add_get("/", handle_page)
    app.router.add_get("/api/test-books", handle_api_test_books)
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

    port = int(os.environ.get("PORT", "10000"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    return runner

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

def extract_user_id(text):
    m = re.search(r"\b(\d{6,12})\b", text or "")
    return m.group(1) if m else None

def admin_confirm_kb(target_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ GOLD berish (365 kun)", callback_data=f"gold_{target_id}")],
        [InlineKeyboardButton(text="🔓 FREE qilish", callback_data=f"free_{target_id}")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_admin")],
    ])

def subscribe_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Kanalga o'tish", url="https://t.me/tarixonuz")],
        [InlineKeyboardButton(text="✅ Obuna bo'ldim, tekshirish", callback_data="check_sub")],
    ])

async def is_subscribed(user_id):
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status not in ("left", "kicked")
    except Exception:
        return True

async def notify_user_status(target_id, is_gold):
    try:
        text = "🎉 <b>Tabriklaymiz!</b>\n\nSizning statusingiz <b>👑 GOLD</b> (365 kun) ga o'tkazildi!" if is_gold else "ℹ️ Statusingiz <b>🔓 FREE</b> ga o'zgartirildi."
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=WebAppInfo(url=f"{WEBAPP_URL}?{urlencode({'id': target_id})}"))]])
        await bot.send_message(chat_id=int(target_id), text=text, reply_markup=kb)
        return True
    except Exception:
        return False

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.first_name or "Foydalanuvchi"
    if is_blocked(user_id):
        await message.answer("⛔ Siz TARIXON botidan chiqarilgansiz.")
        return
    register_user(user_id, username, message.from_user.username)
    if not await is_subscribed(user_id):
        await message.answer("Botdan foydalanish uchun kanalimizga obuna bo'ling.", reply_markup=subscribe_kb())
        return
    web_app = WebAppInfo(url=f"{WEBAPP_URL}?{urlencode({'id': user_id, 'name': username})}")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]])
    await message.answer(f"Salom, <b>{username}</b>!\n\n<b>TARIXON</b> — Buyuk o‘tmish, yorqin kelajak!\nID: <code>{user_id}</code>", reply_markup=kb)

@dp.callback_query(F.data == "check_sub")
async def check_sub_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if await is_subscribed(user_id):
        username = callback.from_user.first_name or "Foydalanuvchi"
        register_user(user_id, username, callback.from_user.username)
        web_app = WebAppInfo(url=f"{WEBAPP_URL}?{urlencode({'id': user_id, 'name': username})}")
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]])
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer(f"Salom, <b>{username}</b>!\n\nID: <code>{user_id}</code>", reply_markup=kb)
        await callback.answer("✅ Tasdiqlandi!")
    else:
        await callback.answer("❌ Obuna bo'lmagansiz!", show_alert=True)

@dp.message(Command("gold"))
async def gold_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    tid = extract_user_id(message.text or "")
    if not tid:
        await message.answer("❌ Foydalanish: <code>/gold 1070302014</code>")
        return
    await message.answer(f"👤 ID: <code>{tid}</code>\nGOLD beramizmi?", reply_markup=admin_confirm_kb(tid))

@dp.message(Command("free"))
async def free_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    tid = extract_user_id(message.text or "")
    if tid:
        set_user_free(tid)
        await notify_user_status(tid, False)
        await message.answer(f"🔓 <code>{tid}</code> FREE qilindi.")

@dp.callback_query()
async def admin_callback(query: types.CallbackQuery):
    if query.from_user.id != ADMIN_ID:
        await query.answer("Ruxsat yo'q", show_alert=True)
        return
    data = query.data or ""
    if data.startswith("gold_"):
        tid = data.split("_", 1)[1]
        set_user_gold(tid)
        await notify_user_status(tid, True)
        await query.message.edit_text(f"✅ <code>{tid}</code> GOLD (365 kun).")
    elif data.startswith("free_"):
        tid = data.split("_", 1)[1]
        set_user_free(tid)
        await notify_user_status(tid, False)
        await query.message.edit_text(f"🔓 <code>{tid}</code> FREE.")
    elif data == "cancel_admin":
        await query.message.edit_text("❌ Bekor qilindi.")
    await query.answer()

async def main():
    await load_all_state()
    runner = await start_web_server()
    try:
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        if HTTP_SESSION:
            await HTTP_SESSION.close()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
