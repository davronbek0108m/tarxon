import os
import re
import json
import asyncio
import time
import threading
import math
import random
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

last_pages = {}
last_books = {}
user_status = {}
users = {}
attempts = {}

SUB_DAYS = 365
FREE_BOOK = "6-Qadimgi dunyo tarixi 2022"
UZB_TZ = timezone(timedelta(hours=5))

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

if FIREBASE_CONFIG and FIREBASE_URL:
    try:
        cred_dict = json.loads(FIREBASE_CONFIG)
        cred = credentials.Certificate(cred_dict)
        firebase_admin.initialize_app(cred, {"databaseURL": FIREBASE_URL})
    except Exception as e:
        print("Firebase init xatosi:", e)

def save_json(fn, data):
    try:
        with open(fn, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False)
    except Exception:
        pass

def fb_save(path, data):
    if not firebase_admin._apps: return
    try:
        db.reference(path).set(data)
    except Exception:
        pass

def fb_save_async(path, data):
    if not firebase_admin._apps: return
    threading.Thread(target=fb_save, args=(path, data), daemon=True).start()

def fb_load(path, default=None):
    if not firebase_admin._apps: return default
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

async def load_all_state():
    global last_pages, last_books, user_status, users, attempts
    for fn, key in ((LAST_PAGES_FILE, "pages"), (LAST_BOOKS_FILE, "books"), (USER_STATUS_FILE, "status"), (USERS_FILE, "users"), (ATTEMPTS_FILE, "attempts")):
        try:
            if os.path.exists(fn):
                with open(fn, "r", encoding="utf-8") as f:
                    d = json.load(f)
                if key == "pages": last_pages = d or {}
                elif key == "books": last_books = d or {}
                elif key == "status": user_status = d or {}
                elif key == "users": users = d or {}
                elif key == "attempts": attempts = d or {}
        except Exception:
            pass
    if firebase_admin._apps:
        rp = await asyncio.to_thread(fb_load, "pages", None)
        rb = await asyncio.to_thread(fb_load, "books", None)
        rs = await asyncio.to_thread(fb_load, "status", None)
        ru = await asyncio.to_thread(fb_load, "users", None)
        ra = await asyncio.to_thread(fb_load, "attempts", None)
        if isinstance(rp, dict): last_pages = rp
        if isinstance(rb, dict): last_books = rb
        if isinstance(rs, dict): user_status = rs
        if isinstance(ru, dict): users = ru
        if isinstance(ra, dict): attempts = ra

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

    # Streak logic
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
    save_users()

def is_blocked(user_id):
    u = users.get(str(user_id), {})
    return bool(isinstance(u, dict) and u.get("blocked"))

def set_blocked(user_id, value):
    key = str(user_id)
    u = users.get(key, {})
    if not isinstance(u, dict): u = {}
    u["blocked"] = bool(value)
    users[key] = u
    save_users()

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

HTML_PAGE = r'''<!DOCTYPE html>
<html lang="uz"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0,maximum-scale=1.0,user-scalable=no">
<title>TARIXON</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
<script>if(window.pdfjsLib){pdfjsLib.GlobalWorkerOptions.workerSrc='https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';}</script>
<style>
:root{--bg-dark:#0B0F19;--bg-card:#131A2A;--bg-card-light:#1B2338;--gold:#E5B84B;--text-white:#fff;--text-gray:#8A94A6;--history-gradient:linear-gradient(135deg,#1A2332 0%,#2A3448 100%);--green:#22C55E;--red:#EF4444;--purple:#6366F1;}
*{margin:0;padding:0;box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;-webkit-tap-highlight-color:transparent;user-select:none;-webkit-touch-callout:none;}
body{background:var(--bg-dark);color:var(--text-white);padding:20px 18px 100px;min-height:100vh;}
.page{display:none}.page.active{display:block}
.header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:25px}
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
.f-icon:empty{display:none}
#tests-grid{grid-template-columns:1fr 1fr;gap:10px}
#tests-grid .folder-card{padding:12px 10px;gap:8px;align-items:center}
#tests-grid .f-name{white-space:normal;overflow:hidden;text-overflow:ellipsis;flex:1;min-width:0;font-size:12px;line-height:1.25;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow-wrap:anywhere;}
#tests-grid .folder-card.locked .lock-ic{right:6px;top:6px;font-size:12px}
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

/* BUGUN TARIXDA CARD */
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

/* STREAK PILL */
.streak-pill{display:inline-flex;align-items:center;gap:6px;padding:8px 16px;border-radius:999px;background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35);font-size:13px;font-weight:800;margin-top:8px}

/* LEADERBOARD */
.leaderboard-card{background:linear-gradient(135deg,#2A2208 0%,#1A1405 100%);border:1px solid rgba(229,184,75,.45);border-radius:20px;padding:16px 18px;display:flex;align-items:center;gap:14px;cursor:pointer;margin-bottom:20px}
.lb-icon{font-size:28px}
.lb-text{flex:1}
.lb-text h4{font-size:16px;font-weight:800;color:var(--gold);margin-bottom:2px}
.lb-text p{font-size:12px;color:var(--text-gray)}
.lb-arrow{font-size:20px;color:var(--gold)}
.lb-item{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:14px 16px;display:flex;align-items:center;gap:14px;margin-bottom:10px}
.lb-item.me{background:linear-gradient(135deg,#2A2208 0%,#1A1405 100%);border-color:rgba(229,184,75,.5)}
.lb-rank{font-size:20px;font-weight:800;min-width:32px;text-align:center;color:var(--gold)}
.lb-info{flex:1;min-width:0}
.lb-name{font-size:15px;font-weight:700;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.lb-you{font-size:11px;color:var(--gold);font-weight:600}
.lb-stats{font-size:11px;color:var(--text-gray);margin-top:2px}
.lb-avg{font-size:18px;font-weight:800;color:var(--gold)}
</style></head><body>
<div id="page-home" class="page active">
<div class="header"><div class="header-left"><div class="brand">TARIXON · Buyuk o‘tmish, yorqin kelajak!</div><h1>Xush kelibsiz,<br><span id="username">Foydalanuvchi</span></h1></div><div class="avatar">🏛️</div></div>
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
<div id="home-average-box" class="average-box"><div class="average-left"><div class="average-label">Barcha testlar o‘rtacha natijasi</div><div class="average-value" id="home-average-pct">0%</div></div><div class="average-bar"><div class="average-bar-fill" id="home-average-bar"></div></div></div>
<div class="leaderboard-card" onclick="openLeaderboard()">
<div class="lb-icon">🏆</div>
<div class="lb-text"><h4>Reyting</h4><p>Eng faol o‘quvchilar bilan tanishing</p></div>
<div class="lb-arrow">›</div>
</div>
<div class="section-title"><h2>Tavsiya etilgan mavzular</h2></div>
<div class="recommended-scroll" id="home-recommended"></div>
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
<button class="back-btn" style="margin-bottom:14px" onclick="showPage('home', document.querySelectorAll('.nav-item')[0])">← Orqaga</button>
<div class="section-title"><h2>🏆 Reyting</h2><span id="lb-count"></span></div>
<div id="leaderboard-list"></div>
</div>
<div id="page-profile" class="page">
<div class="profile-hero"><div class="avatar-big">🏛️</div><h3 id="profile-name">Foydalanuvchi</h3><p>ID: <span id="profile-id">0</span></p><div id="profile-status-pill" class="status-pill free">STATUS: 🔓 FREE</div><div id="profile-sub-info" class="sub-info green" style="display:none"></div><div id="profile-streak" class="streak-pill" style="display:none">🔥 <span id="streak-count">0</span> kun ketma-ket</div></div>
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
<div class="tip-item"><div class="tip-icon">📖</div><div class="tip-text"><h4>Har bir mavzuni to‘liq o‘qing</h4><p>Qo‘llanmalar bo‘limidan mavzuni boshidan oxirigacha diqqat bilan o‘qing — bu test savollarini tushunishga yordam beradi.</p></div></div>
<div class="tip-item"><div class="tip-icon">✍️</div><div class="tip-text"><h4>Mavzudan keyin darhol test ishlang</h4><p>Har bir mavzuni o‘rganib bo‘lgach, o‘sha mavzuga oid testni yechib, bilimingizni mustahkamlang.</p></div></div>
<div class="tip-item"><div class="tip-icon">🎯</div><div class="tip-text"><h4>70% va undan yuqori natijaga intiling</h4><p>Testdan 70% yuqori ball olish — mavzuni yaxshi o‘zlashtirganingizni bildiradi. Pastroq natija bo‘lsa, mavzuni qayta o‘qing.</p></div></div>
<div class="tip-item"><div class="tip-icon">🔄</div><div class="tip-text"><h4>Xatolaringizni tahlil qiling</h4><p>Test yakunlangach, "Test tahlili" bo‘limini ochib, xato qilgan savollaringizni va izohlarni ko‘rib chiqing.</p></div></div>
<div class="tip-item"><div class="tip-icon">📅</div><div class="tip-text"><h4>Muntazam shug‘ullaning</h4><p>Har kuni 20-30 daqiqa vaqt ajratsangiz, tarixni tez va samarali o‘rganishingiz mumkin. Kunlik mashq — muvaffaqiyat kaliti.</p></div></div>
<div class="tip-item"><div class="tip-icon">🗺️</div><div class="tip-text"><h4>Mavzularni ketma-ket o‘rganing</h4><p>Tarixni davrlar bo‘yicha tartib bilan o‘rganish — bilimlarni mustahkamlashning eng samarali usuli.</p></div></div>
<div class="tip-item"><div class="tip-icon">📊</div><div class="tip-text"><h4>Natijalaringizni kuzatib boring</h4><p>Bosh sahifada o‘rtacha natijangizni ko‘rib turing. Past natijali mavzularni qayta o‘qib, testni takror ishlang.</p></div></div>
<div class="tip-item"><div class="tip-icon">🏆</div><div class="tip-text"><h4>GOLD statusga ega bo‘ling</h4><p>Barcha sinf qo‘llanmalari va testlariga cheklovsiz kirish uchun GOLD status oling — barcha mavzular to‘liq ochiladi.</p></div></div>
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
fetch('/register-user?user_id='+encodeURIComponent(ui)+'&name='+encodeURIComponent(un)).catch(()=>{});
var folderNames=["6-Qadimgi dunyo tarixi 2022","7-Jahon tarixi 2022","7-O'zbekiston tarixi 2022","8-Jahon tarixi 2024","8-O'zbekiston tarixi 2023","9-Jahon tarixi 2024","9-O'zbekiston tarixi 2024","10-Jahon tarixi 2022","10-O'zbekiston tarixi 2022","11-Jahon tarixi 2025","11-O'zbekiston tarixi 2025"];
var guidePdfs = ''' + json.dumps(guidePdfs, ensure_ascii=False) + r''';
function renderFolders(id,data,isTest){
  var grid=document.getElementById(id);if(!grid)return;
  grid.innerHTML='';
  data.forEach(item=>{
    var div=document.createElement('div');
    div.className='folder-card';
    var iconHtml=item.icon?'<span class="f-icon">'+item.icon+'</span>':'';
    div.innerHTML=iconHtml+'<span class="f-name">'+item.name+'</span>';
    if(!isGold&&item.name!==FREE_BOOK){div.classList.add('locked');var lock=document.createElement('span');lock.className='lock-ic';lock.textContent='🔒';div.appendChild(lock);}
    div.onclick=function(){
      if(!isGold&&item.name!==FREE_BOOK){showLockAlert();return;}
      if(isTest){openBook(item.name);}
      else{
        var pdfFile=guidePdfs[item.name];
        if(!pdfFile){alert(item.name+' qo‘llanmasi uchun PDF hali biriktirilmagan');return;}
        openPdfInApp(item.name,window.location.origin+'/pdf/'+encodeURIComponent(pdfFile));
      }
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
    var bookName=nameEl.textContent;
    var pct=getLastBookPct(bookName);
    var circ=2*Math.PI*16;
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
function saveLastPageToServer(url,idx){try{var payload=JSON.stringify({user_id:ui,url:url,page:idx});if(navigator.sendBeacon)navigator.sendBeacon('/save-page',new Blob([payload],{type:'application/json'}));else fetch('/save-page',{method:'POST',headers:{'Content-Type':'application/json'},body:payload}).catch(()=>{});}catch(e){}}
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
function downloadPdf(){
  if(!currentPdfUrl){return;}
  showCopyToast('⬇️ PDF yuklab olinmoqda...');
  var dlUrl=currentPdfUrl+(currentPdfUrl.indexOf('?')>=0?'&':'?')+'download=1';
  try{
    if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openLink){
      window.Telegram.WebApp.openLink(dlUrl);
    }else{
      window.open(dlUrl,'_blank');
    }
  }catch(e){}
}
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
    var dpr=window.devicePixelRatio||1;if(dpr<2)dpr=2;
    var first=await pdf.getPage(1);
    var bv=first.getViewport({scale:1});
    var cssScale=(cw-20)/bv.width,renderScale=cssScale*dpr;
    for(var n=1;n<=pdf.numPages;n++){
      var page=await pdf.getPage(n);
      var vp=page.getViewport({scale:renderScale});
      var canvas=document.createElement('canvas');canvas.className='pdf-canvas-el';
      canvas.width=vp.width;canvas.height=vp.height;
      canvas.style.width=(vp.width/dpr)+'px';canvas.style.height=(vp.height/dpr)+'px';
      canvas.setAttribute('data-base-width',vp.width/dpr);
      canvas.setAttribute('data-base-height',vp.height/dpr);
      wrap.appendChild(canvas);
      await page.render({canvasContext:canvas.getContext('2d'),viewport:vp}).promise;
    }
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
var testBooks = ''' + json.dumps(TEST_BOOKS, ensure_ascii=False) + r''';
var currentBook=null,currentTopicIndex=0,currentIndex=0,answers=[];
var attempts={};
try{attempts=JSON.parse(localStorage.getItem('tarxon_attempts')||'{}');}catch(e){attempts={};}
function loadAttemptsFromServer(){
  fetch('/get-attempts?user_id='+encodeURIComponent(ui))
    .then(r=>r.json())
    .then(d=>{
      var serverData=(d&&d.attempts)?d.attempts:null;
      var hasServer=serverData&&Object.keys(serverData).length>0;
      if(hasServer){
        attempts=serverData;
        try{localStorage.setItem('tarxon_attempts',JSON.stringify(attempts));}catch(e){}
      }else{
        var local={};
        try{local=JSON.parse(localStorage.getItem('tarxon_attempts')||'{}');}catch(e){}
        if(Object.keys(local).length>0){
          var now=Date.now();
          Object.keys(local).forEach(function(key){
            var lst=local[key];
            if(!Array.isArray(lst))return;
            lst.forEach(function(a){
              if(!a.ts)a.ts=now;
              fetch('/save-attempt',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({user_id:ui,key:key,attempt:a})}).catch(()=>{});
            });
          });
          attempts=local;
        }
      }
      if(document.getElementById('page-tests').classList.contains('active'))renderTestFolderStats();
      if(document.getElementById('page-home').classList.contains('active'))updateHomePage();
    }).catch(()=>{});
}
function shuffleArray(arr){var a=arr.slice();for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}
var currentQuestions=[];
function switchPage(id){document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));var p=document.getElementById('page-'+id);if(p)p.classList.add('active');window.scrollTo(0,0);}
function saveTestBookToServer(bookName){try{var payload=JSON.stringify({user_id:ui,book:bookName||''});if(navigator.sendBeacon)navigator.sendBeacon('/save-book',new Blob([payload],{type:'application/json'}));else fetch('/save-book',{method:'POST',headers:{'Content-Type':'application/json'},body:payload}).catch(()=>{});}catch(e){}try{localStorage.setItem('tarxon_lastbook_'+ui,bookName||'');}catch(e){}}
function restoreTestBookFromServer(cb){try{fetch('/get-book?user_id='+encodeURIComponent(ui)).then(r=>r.json()).then(d=>cb(d&&d.book?d.book:null)).catch(()=>{try{cb(localStorage.getItem('tarxon_lastbook_'+ui)||null);}catch(e){cb(null);}});}catch(e){try{cb(localStorage.getItem('tarxon_lastbook_'+ui)||null);}catch(err){cb(null);}}}
function openBook(bookName){
  if(!isGold&&bookName!==FREE_BOOK){showLockAlert();return;}
  currentBook=bookName;activeTestBook=bookName;testIsOpen=true;
  saveTestBookToServer(bookName);
  var topics=testBooks[bookName]||[];
  document.getElementById('topics-title').innerText=bookName;
  document.getElementById('topics-count').innerText=topics.length+' mavzu';
  var list=document.getElementById('topics-list');list.innerHTML='';
  if(!topics.length)list.innerHTML='<div style="color:#8A94A6;padding:20px;text-align:center">Bu kitob uchun testlar hali kiritilmagan.</div>';
  topics.forEach((topic,idx)=>{
    var list2=attempts[bookName+'_'+idx]||[];
    var pct=list2.length?list2[list2.length-1].pct:0;
    var color=pct>=70?'#22C55E':pct>=40?'#E5B84B':'#EF4444';
    var div=document.createElement('div');div.className='topic-item';
    div.innerHTML='<div class="topic-top"><span class="topic-icon">📝</span><div style="flex:1;min-width:0"><div class="topic-name">'+topic.title+'</div><div class="topic-count">'+topic.questions.length+' savol</div></div></div><div class="topic-progress"><div class="topic-progress-top"><div class="topic-progress-pct" style="color:'+color+'">'+pct+'%</div></div><div class="topic-progress-bar"><div class="topic-progress-fill" style="width:'+pct+'%;background:'+color+'"></div></div></div>';
    div.onclick=()=>openIntro(idx);
    list.appendChild(div);
  });
  switchPage('topics');
}
function openIntro(idx){
  currentTopicIndex=idx;
  var topic=testBooks[currentBook][idx];
  var prev=attempts[currentBook+'_'+idx]||[];
  document.getElementById('intro-title').innerText=topic.title;
  document.getElementById('intro-meta').innerText='📋 '+topic.questions.length+' savol · ⏱ Vaqtsiz';
  document.getElementById('start-btn').innerText=prev.length?'↻ Qayta ishlash':'▷ Boshlash';
  switchPage('test-intro');
}
function startTopic(){
  var qs=testBooks[currentBook][currentTopicIndex].questions;
  if(!qs||!qs.length){alert('Test savollari topilmadi');return;}
  var shuffled=shuffleArray(qs);
  currentQuestions=[];
  shuffled.forEach(q=>{
    var origCorrect=q.correct,indexed=q.options.map((t,i)=>({text:t,origIndex:i}));
    var shuf=shuffleArray(indexed),newOpts=[],newCorrect=-1;
    shuf.forEach((o,i)=>{newOpts.push(o.text);if(o.origIndex===origCorrect)newCorrect=i;});
    currentQuestions.push({q:q.q,options:newOpts,correct:newCorrect,explain:q.explain||''});
  });
  currentIndex=0;answers=currentQuestions.map(()=>null);
  switchPage('test-run');showQuestion();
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
    btn.innerHTML='<span class="opt-letter">'+letters[i]+'</span><span>'+opt+'</span>';
    btn.onclick=()=>{answers[currentIndex]=i;showQuestion();};
    opts.appendChild(btn);
  });
  var nb=document.getElementById('btn-next-q');
  if(nb)nb.style.display=(currentIndex>=total-1)?'none':'block';
}
function nextQuestion(){if(currentIndex<currentQuestions.length-1){currentIndex++;showQuestion();}else finishTest();}
function prevQuestion(){if(currentIndex>0){currentIndex--;showQuestion();}}
function askFinishTest(){document.getElementById('confirm-finish')?.classList.add('show');}
function cancelFinishTest(){document.getElementById('confirm-finish')?.classList.remove('show');}
function confirmFinishTest(){document.getElementById('confirm-finish')?.classList.remove('show');finishTest();}
function finishTest(){
  if(!currentQuestions.length)return;
  var correct=0,wrong=0,unanswered=0;
  currentQuestions.forEach((q,i)=>{if(answers[i]===null)unanswered++;else if(answers[i]===q.correct)correct++;else wrong++;});
  var pct=Math.round(correct/currentQuestions.length*100);
  var key=currentBook+'_'+currentTopicIndex;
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
  document.getElementById('res-correct').innerText=correct;
  document.getElementById('res-wrong').innerText=wrong;
  document.getElementById('res-unanswered').innerText=unanswered;
  document.getElementById('result-title').innerText=pct>=70?'Ajoyib natija! 🎉':pct>=40?'Yaxshi, davom eting 👍':'Yana mashq qilish kerak 💪';
}
function retryTest(){startTopic();}
function goBackToTests(){activeTestBook=null;testIsOpen=false;saveTestBookToServer('');switchPage('tests');}
function goBackToTopics(){switchPage('topics');}
function goBackToIntro(){switchPage('test-intro');}
function goBackToResult(){switchPage('result');}
function openResultsList(){
  var list=attempts[currentBook+'_'+currentTopicIndex]||[],box=document.getElementById('attempts-list');
  box.innerHTML='';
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
    var userAns=reviewAnswers?reviewAnswers[idx]:null;
    var isCorrect=userAns===q.correct,isUnanswered=userAns===null;
    var statusClass=isUnanswered?'unanswered':(isCorrect?'correct':'wrong');
    var statusText=isUnanswered?'Javobsiz':(isCorrect?'✓ To‘g‘ri':'✕ Xato');
    var card=document.createElement('div');card.className='review-card';
    card.innerHTML='<div class="review-q-num"><span>'+(idx+1)+'-savol</span><span class="review-status '+statusClass+'">'+statusText+'</span></div><div class="review-q-text"></div>';
    card.querySelector('.review-q-text').textContent=q.q;
    q.options.forEach((opt,oi)=>{
      var cls='';
      if(!isUnanswered)cls=oi===q.correct?'correct':(oi===userAns&&!isCorrect?'wrong':'');
      else cls=oi===q.correct?'correct':'';
      var row=document.createElement('div');row.className='review-opt '+cls;
      row.innerHTML='<span class="letter">'+letters[oi]+'</span><span></span>';
      row.querySelector('span:last-child').textContent=opt;
      card.appendChild(row);
    });
    var ex=document.createElement('div');ex.className='review-explain';
    ex.innerHTML='<b>Izoh: </b>'+(q.explain||'Izoh mavjud emas.');
    card.appendChild(ex);box.appendChild(card);
  });
  if(!box.innerHTML)box.innerHTML='<div style="color:#8A94A6;text-align:center;padding:30px">Savollar yo‘q!</div>';
}
var currentUserStatus={status:'FREE',expires:0,days_left:0,streak:0,best_streak:0};
function updateProfileStatus(){
  var pill=document.getElementById('profile-status-pill'),subInfo=document.getElementById('profile-sub-info');
  var st=currentUserStatus.status,days=currentUserStatus.days_left;
  isGold=(st==='GOLD');
  if(pill){if(st==='GOLD'){pill.className='status-pill gold';pill.textContent='STATUS: 👑 GOLD';}else{pill.className='status-pill free';pill.textContent='STATUS: 🔓 FREE';}}
  if(subInfo){if(st==='GOLD'&&days>0){subInfo.style.display='inline-flex';if(days>=30){subInfo.className='sub-info green';subInfo.textContent='📅 Obuna: '+days+' kun qoldi';}else if(days>3){subInfo.className='sub-info gold';subInfo.textContent='📅 Obuna: '+days+' kun qoldi';}else{subInfo.className='sub-info red';subInfo.textContent='⚠️ Obuna: '+days+' kun qoldi!';}}else subInfo.style.display='none';}
  var streakPill=document.getElementById('profile-streak');
  if(streakPill){var s=currentUserStatus.streak||0;if(s>0){streakPill.style.display='inline-flex';document.getElementById('streak-count').textContent=s;}else streakPill.style.display='none';}
  renderFolders('guides-grid',guidesData,false);
  renderFolders('tests-grid',testsData,true);
  renderTestFolderStats();
}
function updateExpireBanner(){var banner=document.getElementById('expire-banner'),text=document.getElementById('expire-banner-text');if(!banner)return;var st=currentUserStatus.status,days=currentUserStatus.days_left;if(st==='GOLD'&&days>0&&days<=3){banner.classList.add('show');if(text)text.textContent='Obunangiz tugashiga '+days+' kun qoldi! Statusni yangilang.';}else banner.classList.remove('show');}
function checkStreakMilestone(streak){
  if(!streak)return;
  var milestones=[3,7,14,30,60,100];
  if(milestones.indexOf(streak)===-1)return;
  var key='tarxon_streak_shown_'+streak;
  try{if(localStorage.getItem(key)==='1')return;localStorage.setItem(key,'1');}catch(e){return;}
  showCopyToast('🔥 '+streak+' kun ketma-ket o\'qidingiz!');
}
function refreshUserStatus(){
  fetch('/get-user-status?user_id='+encodeURIComponent(ui))
    .then(r=>r.json()).then(data=>{
      if(data){
        currentUserStatus={status:data.status||'FREE',expires:data.expires||0,days_left:data.days_left||0,streak:data.streak||0,best_streak:data.best_streak||0};
        updateProfileStatus();updateExpireBanner();checkStreakMilestone(currentUserStatus.streak);
      }
    }).catch(()=>{});
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden){refreshUserStatus();loadAttemptsFromServer();}});
window.addEventListener('focus',refreshUserStatus);
function openSupport(){try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openTelegramLink)window.Telegram.WebApp.openTelegramLink('https://t.me/TARIXON_BEK');else window.open('https://t.me/TARIXON_BEK','_blank');}catch(e){}}
function shareApp(){var url='https://t.me/tarixonbot';var text='Buyuk o‘tmish, yorqin kelajak!';var shareUrl='https://t.me/share/url?url='+encodeURIComponent(url)+'&text='+encodeURIComponent(text);try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openTelegramLink)window.Telegram.WebApp.openTelegramLink(shareUrl);else window.open(shareUrl,'_blank');}catch(e){}}
var copyToastTimer=null;
function showCopyToast(text){var toast=document.getElementById('copy-toast');if(!toast)return;toast.textContent=text||'✅ Nusxa olindi!';toast.classList.add('show');if(copyToastTimer)clearTimeout(copyToastTimer);copyToastTimer=setTimeout(()=>toast.classList.remove('show'),2200);}
function fallbackCopy(text,cb){try{var ta=document.createElement('textarea');ta.value=text;ta.style.position='fixed';ta.style.left='-9999px';ta.style.top='0';document.body.appendChild(ta);ta.focus();ta.select();var ok=document.execCommand('copy');document.body.removeChild(ta);if(cb)cb(ok);}catch(e){if(cb)cb(false);}}
function copyCardNumber(){var num='4073420083937080';function onCopied(){showCopyToast('✅ Nusxa olindi!');try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.HapticFeedback)window.Telegram.WebApp.HapticFeedback.notificationOccurred('success');}catch(e){}}try{if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(num).then(onCopied).catch(()=>fallbackCopy(num,onCopied));else fallbackCopy(num,onCopied);}catch(e){fallbackCopy(num,onCopied);}}
function openReceiptUpload(){var text=encodeURIComponent("Salom! 👑 GOLD status (100 000 so'm) uchun chek yubormoqchiman.\nID: "+ui+"\nIsm: "+un);var url="https://t.me/TARIXON_BEK?text="+text;try{if(window.Telegram&&window.Telegram.WebApp&&window.Telegram.WebApp.openTelegramLink)window.Telegram.WebApp.openTelegramLink(url);else window.open(url,'_blank');}catch(e){}}

/* BUGUN TARIXDA */
var todayHistoryCache=null;
function loadTodayHistory(){
  if(todayHistoryCache){renderTodayHistory(todayHistoryCache);return;}
  fetch('/today-history').then(r=>r.json()).then(d=>{todayHistoryCache=d;renderTodayHistory(d);}).catch(()=>{});
}
function renderTodayHistory(d){
  var card=document.getElementById('home-history-card');
  if(!card)return;
  var events=d&&d.events?d.events:[];
  var fact=d?d.fact:null;
  var quote=d?d.quote:null;
  if(!events.length&&!fact){card.style.display='none';return;}
  card.style.display='block';
  document.getElementById('hdc-date').textContent=formatDateUz(d.date||'');
  var box=document.getElementById('hdc-events');box.innerHTML='';
  if(events.length){
    events.forEach(e=>{
      var row=document.createElement('div');row.className='hdc-event';
      var y=document.createElement('span');y.className='year';y.textContent=e.year?e.year:'—';
      var t=document.createElement('span');t.textContent=e.text;
      row.appendChild(y);row.appendChild(t);box.appendChild(row);
    });
  }else if(fact){
    var f=document.createElement('div');f.className='hdc-fact';f.textContent='💡 '+fact;box.appendChild(f);
    if(quote){var q=document.createElement('div');q.className='hdc-quote';q.textContent='“'+quote+'”';box.appendChild(q);}
  }
}
function formatDateUz(md){
  if(!md)return '';
  var parts=md.split('-');if(parts.length!==2)return md;
  var m=parseInt(parts[0],10),d=parseInt(parts[1],10);
  var months=['yanvar','fevral','mart','aprel','may','iyun','iyul','avgust','sentabr','oktabr','noyabr','dekabr'];
  return d+' '+months[m-1];
}

/* LEADERBOARD */
function escapeHtml(text){if(!text)return '';var div=document.createElement('div');div.textContent=text;return div.innerHTML;}
function openLeaderboard(){
  showPage('leaderboard',document.querySelectorAll('.nav-item')[0]);
  var box=document.getElementById('leaderboard-list');
  box.innerHTML='<div style="text-align:center;padding:30px;color:var(--text-gray)">Yuklanmoqda...</div>';
  fetch('/get-leaderboard?user_id='+encodeURIComponent(ui))
    .then(r=>r.json()).then(d=>{renderLeaderboard(d.leaderboard||[],d.my_rank,d.my_score);})
    .catch(()=>{box.innerHTML='<div style="text-align:center;padding:30px;color:var(--text-gray)">Yuklab bo\'lmadi</div>';});
}
function renderLeaderboard(list,myRank,myScore){
  var box=document.getElementById('leaderboard-list');box.innerHTML='';
  if(!list.length){box.innerHTML='<div style="text-align:center;padding:30px;color:var(--text-gray)">Hozircha reyting bo\'sh. Kamida 3 ta test ishlang!</div>';return;}
  list.forEach((u,idx)=>{
    var isMe=String(u.uid)===String(ui);
    var medal=idx===0?'🥇':idx===1?'🥈':idx===2?'🥉':(idx+1)+'.';
    var div=document.createElement('div');
    div.className='lb-item'+(isMe?' me':'');
    div.innerHTML='<div class="lb-rank">'+medal+'</div>'+
      '<div class="lb-info"><div class="lb-name">'+escapeHtml(u.name)+(isMe?' <span class="lb-you">(siz)</span>':'')+'</div>'+
      '<div class="lb-stats">'+u.attempts+' ta test · o\'rtacha '+u.avg+'%</div></div>'+
      '<div class="lb-avg">'+u.avg+'%</div>';
    box.appendChild(div);
  });
  if(myRank&&myRank>10&&myScore){
    var sep=document.createElement('div');sep.style.cssText='text-align:center;color:var(--text-gray);font-size:12px;margin:10px 0';sep.textContent='...';box.appendChild(sep);
    var meDiv=document.createElement('div');meDiv.className='lb-item me';
    meDiv.innerHTML='<div class="lb-rank">'+myRank+'.</div>'+
      '<div class="lb-info"><div class="lb-name">'+escapeHtml(myScore.name)+' <span class="lb-you">(siz)</span></div>'+
      '<div class="lb-stats">'+myScore.attempts+' ta test · o\'rtacha '+myScore.avg+'%</div></div>'+
      '<div class="lb-avg">'+myScore.avg+'%</div>';
    box.appendChild(meDiv);
  }
  var countEl=document.getElementById('lb-count');if(countEl)countEl.textContent=list.length+' o\'quvchi';
}

function updateHomePage(){
  var lastPdfName=null;try{lastPdfName=localStorage.getItem('tarxon_lastpdf_name_'+ui);}catch(e){}
  var agt=document.getElementById('home-active-guide-title');
  if(agt)agt.innerText=(lastPdfName&&guidePdfs[lastPdfName])?lastPdfName:"6-Qadimgi dunyo tarixi 2022";
  var sum=0,count=0;
  for(var key in attempts){if(!attempts.hasOwnProperty(key))continue;var list=attempts[key];if(list&&list.length){var last=list[list.length-1];if(last&&typeof last.pct==='number'){sum+=last.pct;count++;}}}
  var avg=count>0?Math.round(sum/count):0;
  var avgPctEl=document.getElementById('home-average-pct'),avgBarEl=document.getElementById('home-average-bar');
  if(avgPctEl)avgPctEl.innerText=count>0?(avg+'%'):'0%';
  if(avgBarEl){avgBarEl.style.width=avg+'%';avgBarEl.style.background=avg>=70?'#22C55E':avg>=40?'#E5B84B':'#EF4444';}
  var recBox=document.getElementById('home-recommended');if(!recBox)return;
  recBox.innerHTML='';
  var items=[];
  for(var bk in testBooks){if(!testBooks.hasOwnProperty(bk))continue;var topics=testBooks[bk]||[];for(var ti=0;ti<topics.length;ti++){var list2=attempts[bk+'_'+ti]||[];items.push({book:bk,idx:ti,title:topics[ti].title,pct:list2.length?list2[list2.length-1].pct:0});}}
  items.sort((a,b)=>a.pct-b.pct);
  var selected=items.slice(0,3);
  if(!selected.length){var ft=testBooks["6-Qadimgi dunyo tarixi 2022"]||[];for(var fi=0;fi<Math.min(3,ft.length);fi++)selected.push({book:"6-Qadimgi dunyo tarixi 2022",idx:fi,title:ft[fi].title,pct:0});}
  selected.forEach(it=>{var card=document.createElement('div');card.className='rec-card';card.innerHTML='<div class="badge-open">'+it.pct+'%</div><div class="rec-title">'+it.title+'</div><div class="icon-big">📜</div>';card.onclick=()=>{currentBook=it.book;openIntro(it.idx);};recBox.appendChild(card);});
  if(!selected.length)recBox.innerHTML='<div style="color:#8A94A6;padding:12px">Hozircha mavzular yo‘q</div>';
  updateExpireBanner();
  loadTodayHistory();
}
function continueLastPdf(){
  var lastPdfName=null;try{lastPdfName=localStorage.getItem('tarxon_lastpdf_name_'+ui);}catch(e){}
  var name=(lastPdfName&&guidePdfs[lastPdfName])?lastPdfName:"6-Qadimgi dunyo tarixi 2022";
  var pdfFile=guidePdfs[name];
  if(!pdfFile){showPage('guides',document.querySelectorAll('.nav-item')[1]);return;}
  openPdfInApp(name,window.location.origin+'/pdf/'+encodeURIComponent(pdfFile));
}
renderFolders('guides-grid',guidesData,false);
renderFolders('tests-grid',testsData,true);
loadPdfMode();updateHomePage();renderTestFolderStats();updateProfileStatus();refreshUserStatus();loadAttemptsFromServer();
loadTodayHistory();
restoreTestBookFromServer(bookName=>{if(bookName&&testBooks[bookName]){activeTestBook=bookName;testIsOpen=true;}});
</script>
</body></html>
'''

BLOCKED_HTML = "<html><body style='background:#0B0F19;color:#fff;font-family:sans-serif;text-align:center;padding-top:80px'><h2>⛔ Siz TARIXON botidan chiqarilgansiz.</h2></body></html>"

async def handle_page(request: web.Request) -> web.Response:
    uid = request.query.get("id")
    if uid and is_blocked(uid):
        return web.Response(text=BLOCKED_HTML, content_type="text/html", charset="utf-8")
    return web.Response(text=HTML_PAGE, content_type="text/html", charset="utf-8")

async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="OK", content_type="text/plain")

async def handle_pdf(request: web.Request) -> web.Response:
    filename = request.match_info['filename']
    download = request.query.get("download") == "1"
    url = f"{GUIDES_BASE_URL}/{quote(filename)}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return web.Response(status=404, text="PDF topilmadi")
            data = await resp.read()
    disposition = "attachment" if download else "inline"
    return web.Response(
        body=data,
        content_type="application/pdf",
        headers={
            "Content-Disposition": f'{disposition}; filename="{filename}"',
            "Access-Control-Allow-Origin": "*",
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
            fact_idx = day_of_year % len(HISTORY_FACTS)
            quote_idx = day_of_year % len(HISTORY_QUOTES)
            return web.json_response({
                "date": key,
                "events": [],
                "fact": HISTORY_FACTS[fact_idx],
                "quote": HISTORY_QUOTES[quote_idx],
            })
        return web.json_response({"date": key, "events": events})
    except Exception as e:
        return web.json_response({"date": "", "events": [], "error": str(e)}, status=400)

async def handle_get_leaderboard(request: web.Request) -> web.Response:
    try:
        my_uid = str(request.query.get("user_id", "0"))
        now_ts = int(time.time())
        cutoff = now_ts - 30 * 86400
        scores = []
        for uid, u_att in attempts.items():
            if not isinstance(u_att, dict): continue
            u_info = users.get(str(uid), {})
            if not isinstance(u_info, dict): u_info = {}
            if u_info.get("blocked"): continue
            total = 0
            total_pct = 0
            for key, lst in u_att.items():
                if not isinstance(lst, list): continue
                for a in lst:
                    if not isinstance(a, dict): continue
                    ts = attempt_ts(a)
                    if ts < cutoff: continue
                    if isinstance(a.get("pct"), (int, float)):
                        total += 1
                        total_pct += a["pct"]
            if total < 3: continue
            avg = round(total_pct / total)
            scores.append({
                "uid": str(uid),
                "name": u_info.get("name", "Foydalanuvchi"),
                "attempts": total,
                "avg": avg,
            })
        scores.sort(key=lambda x: (-x["avg"], -x["attempts"]))
        my_rank = None
        my_score = None
        for i, s in enumerate(scores):
            if s["uid"] == my_uid:
                my_rank = i + 1
                my_score = s
                break
        top = scores[:10]
        return web.json_response({"leaderboard": top, "my_rank": my_rank, "my_score": my_score})
    except Exception as e:
        return web.json_response({"leaderboard": [], "error": str(e)}, status=400)

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_page)
    app.router.add_get("/health", handle_health)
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
    port = int(os.environ.get("PORT", "10000"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    return runner

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

def extract_user_id(text):
    if not text:
        return None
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
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status not in ("left", "kicked")
    except Exception as e:
        print(f"Subscription check error for {user_id}:", e)
        return True

async def notify_user_status(target_id, is_gold):
    try:
        if is_gold:
            text = ("🎉 <b>Tabriklaymiz!</b>\n\nSizning <b>TARIXON</b> botidagi statusingiz <b>👑 GOLD</b> ga o'tkazildi!\n📅 Muddat: <b>365 kun</b>\n\nEndi barcha qo'llanmalar va testlar to'liq ochiq!")
        else:
            text = "ℹ️ Sizning <b>TARIXON</b> botidagi statusingiz <b>🔓 FREE</b> ga o'zgartirildi."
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
            if changed:
                save_status()

            if uzb_now.hour == 8:
                for uid, data in list(user_status.items()):
                    if not isinstance(data, dict): continue
                    if data.get("status") != "GOLD": continue
                    exp = data.get("expires", 0)
                    if not exp: continue
                    days_left = (exp - now_ts) / 86400
                    if days_left <= 0: continue
                    days_ceil = math.ceil(days_left)
                    if days_ceil <= 3:
                        u = users.get(str(uid), {})
                        if not isinstance(u, dict): u = {}
                        if u.get("last_expire_warn") == today_str:
                            continue
                        try:
                            query = urlencode({"id": uid})
                            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=WebAppInfo(url=f"{WEBAPP_URL}?{query}"))]])
                            await bot.send_message(
                                int(uid),
                                f"⚠️ <b>Diqqat!</b>\n\nSizning 👑 GOLD obunangiz tugashiga <b>{days_ceil} kun</b> qoldi.\n\nIlovaga kirib obunani yangilang.",
                                reply_markup=kb
                            )
                            u["last_expire_warn"] = today_str
                            users[str(uid)] = u
                        except Exception as e:
                            print(f"Expire reminder error {uid}:", e)
                save_users()

            for check_hour, key in ((8, "morning"), (20, "evening")):
                if uzb_now.hour != check_hour:
                    continue
                tag_field = f"last_daily_{key}"
                sent = 0
                for uid, u in list(users.items()):
                    if not isinstance(u, dict): continue
                    if u.get("blocked"): continue
                    if u.get(tag_field) == today_str:
                        continue
                    try:
                        uid_int = int(uid)
                    except Exception:
                        continue
                    try:
                        slogan = random.choice(DAILY_REMINDERS)
                        query = urlencode({"id": uid})
                        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=WebAppInfo(url=f"{WEBAPP_URL}?{query}"))]])
                        await bot.send_message(
                            uid_int,
                            slogan + "\n\n<b>TARIXON</b> — Buyuk o'tmish, yorqin kelajak!",
                            reply_markup=kb
                        )
                        u[tag_field] = today_str
                        users[str(uid)] = u
                        sent += 1
                        await asyncio.sleep(0.05)
                    except Exception as e:
                        u[tag_field] = today_str
                        users[str(uid)] = u
                if sent > 0:
                    save_users()
                    print(f"Daily {key} reminder sent to {sent} users")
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
        await message.answer(
            "Botdan foydalanish uchun kanalimizga obuna bo'ling, so'ng tekshirish tugmasini bosing.",
            reply_markup=subscribe_kb()
        )
        return
    query = urlencode({"id": user_id, "name": username})
    web_app = WebAppInfo(url=f"{WEBAPP_URL}?{query}")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]])
    await message.answer(
        f"Salom, <b>{username}</b>!\n\n<b>TARIXON</b> — Buyuk o‘tmish, yorqin kelajak!\n\nID: <code>{user_id}</code>\nTarix kurslarini boshlash uchun pastdagi tugmani bosing:",
        reply_markup=keyboard
    )

@dp.callback_query(F.data == "check_sub")
async def check_sub_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if is_blocked(user_id):
        await callback.answer("⛔ Siz botdan chiqarilgansiz.", show_alert=True)
        return
    if await is_subscribed(user_id):
        username = callback.from_user.first_name or "Foydalanuvchi"
        register_user(user_id, username, callback.from_user.username)
        query = urlencode({"id": user_id, "name": username})
        web_app = WebAppInfo(url=f"{WEBAPP_URL}?{query}")
        keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]])
        try:
            await callback.message.delete()
        except Exception:
            pass
        await callback.message.answer(
            f"Salom, <b>{username}</b>!\n\n<b>TARIXON</b> — Buyuk o‘tmish, yorqin kelajak!\n\nID: <code>{user_id}</code>\nTarix kurslarini boshlash uchun pastdagi tugmani bosing:",
            reply_markup=keyboard
        )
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
        await message.answer("❌ Foydalanish: <code>/gold 1070302014</code> yoki ID bor xabarga javoban yozing.")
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
    streak = int(u_info.get("streak", 0))
    best = int(u_info.get("best_streak", 0))
    await message.answer(
        f"👤 ID: <code>{target_id}</code>\n"
        f"Status: <b>{st['status']}</b>\n"
        f"Qolgan kun: <b>{st['days_left']}</b>\n"
        f"🔥 Streak: <b>{streak} kun</b> (rekord: {best})\n"
        f"Test urinishlari: <b>{att_count}</b>{blocked}"
    )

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
        name = u.get("name", "Foydalanuvchi")
        att_count = user_attempts_count(uid)
        streak = int(u.get("streak", 0))
        streak_txt = f" — 🔥{streak}" if streak >= 2 else ""
        lines.append(f"{idx}. <code>{uid}</code> — {name} — {st_txt}{days} — 🎯{att_count}{streak_txt}{blk}")
    chunks, cur = [], ""
    for line in lines:
        if len(cur) + len(line) + 1 > 3500:
            chunks.append(cur); cur = line + "\n"
        else:
            cur += line + "\n"
    if cur: chunks.append(cur)
    for c in chunks:
        await message.answer("<b>👥 Foydalanuvchilar:</b>\n\n" + c)

@dp.message(Command("stats"))
async def stats_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    now = int(time.time())
    day_ago = now - 86400
    week_ago = now - 7 * 86400

    total_users = len(users)
    joined_today = sum(1 for u in users.values() if isinstance(u, dict) and u.get("joined", 0) >= day_ago)
    joined_week = sum(1 for u in users.values() if isinstance(u, dict) and u.get("joined", 0) >= week_ago)
    active_today = sum(1 for u in users.values() if isinstance(u, dict) and u.get("last_seen", 0) >= day_ago)
    active_week = sum(1 for u in users.values() if isinstance(u, dict) and u.get("last_seen", 0) >= week_ago)
    blocked_count = sum(1 for u in users.values() if isinstance(u, dict) and u.get("blocked"))

    active_streak = sum(1 for u in users.values() if isinstance(u, dict) and int(u.get("streak", 0)) >= 2)
    max_streak = max((int(u.get("streak", 0)) for u in users.values() if isinstance(u, dict)), default=0)

    gold_count = 0
    for uid in users:
        st = get_user_status_data(uid)
        if st["status"] == "GOLD": gold_count += 1
    free_count = total_users - gold_count

    total_attempts = 0
    today_attempts = 0
    week_attempts = 0
    today_scores = []
    week_scores = []

    for uid, u_att in attempts.items():
        if not isinstance(u_att, dict): continue
        for key, lst in u_att.items():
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

    text = (
        f"📊 <b>TARIXON statistikasi</b>\n\n"
        f"👥 <b>Foydalanuvchilar</b>\n"
        f"• Jami: <b>{total_users}</b>\n"
        f"• Bugun qo'shilgan: <b>{joined_today}</b>\n"
        f"• Bu hafta: <b>{joined_week}</b>\n"
        f"• Faol (bugun): <b>{active_today}</b>\n"
        f"• Faol (hafta): <b>{active_week}</b>\n\n"
        f"🔥 <b>Faollik</b>\n"
        f"• Streak ≥ 2 kun: <b>{active_streak}</b>\n"
        f"• Eng uzun streak: <b>{max_streak} kun</b>\n\n"
        f"👑 <b>Statuslar</b>\n"
        f"• GOLD: <b>{gold_count}</b>\n"
        f"• FREE: <b>{free_count}</b>\n"
        f"• Bloklangan: <b>{blocked_count}</b>\n\n"
        f"📝 <b>Test urinishlari</b>\n"
        f"• Jami: <b>{total_attempts}</b>\n"
        f"• Bugun: <b>{today_attempts}</b>\n"
        f"• Bu hafta: <b>{week_attempts}</b>\n"
        f"• O'rtacha ball (bugun): <b>{avg_today}%</b>\n"
        f"• O'rtacha ball (hafta): <b>{avg_week}%</b>"
    )
    await message.answer(text)

@dp.message(Command("remove"))
async def remove_cmd(message: types.Message):
    if message.from_user.id != ADMIN_ID: return
    target_id = extract_user_id(message.text or "")
    if not target_id:
        await message.answer("❌ Foydalanish: <code>/remove 1070302014</code>")
        return
    set_blocked(target_id, True)
    set_user_free(target_id)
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
        tid = data.split("_", 1)[1]
        set_user_gold(tid)
        await notify_user_status(tid, True)
        await query.message.edit_text(f"✅ <code>{tid}</code> foydalanuvchiga 👑 GOLD status berildi (365 kun).")
    elif data.startswith("free_"):
        tid = data.split("_", 1)[1]
        set_user_free(tid)
        await notify_user_status(tid, False)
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
            await message.answer(
                f"💳 Aniqlandi:\nID: <code>{tid}</code>\n\nStatusni o'zgartirish uchun tugmani bosing:",
                reply_markup=admin_confirm_kb(tid)
            )

async def main():
    await load_all_state()
    runner = await start_web_server()
    bg_task = asyncio.create_task(background_status_task())
    try:
        await dp.start_polling(bot)
    finally:
        bg_task.cancel()
        await runner.cleanup()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
