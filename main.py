import os
import json
import asyncio
import time
from urllib.parse import urlencode, quote
import aiohttp
from aiogram import Bot, Dispatcher, types
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiohttp import web

from tests import TEST_BOOKS

BOT_TOKEN = os.environ.get("BOT_TOKEN")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://tarxon.onrender.com")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN Environment Variable belgilanmagan.")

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
last_pages = {}

LAST_BOOKS_FILE = "last_books.json"
last_books = {}

USER_STATUS_FILE = "user_status.json"
user_status = {}

SUB_DAYS = 365

# FREE foydalanuvchilar uchun bepul bo'lgan kitob
FREE_BOOK = "6-Qadimgi dunyo tarixi 2022"

def load_state():
    global last_pages, last_books, user_status
    try:
        if os.path.exists(LAST_PAGES_FILE):
            with open(LAST_PAGES_FILE, "r", encoding="utf-8") as f:
                last_pages = json.load(f)
    except Exception:
        last_pages = {}
    try:
        if os.path.exists(LAST_BOOKS_FILE):
            with open(LAST_BOOKS_FILE, "r", encoding="utf-8") as f:
                last_books = json.load(f)
    except Exception:
        last_books = {}
    try:
        if os.path.exists(USER_STATUS_FILE):
            with open(USER_STATUS_FILE, "r", encoding="utf-8") as f:
                user_status = json.load(f)
    except Exception:
        user_status = {}

def save_pages():
    try:
        with open(LAST_PAGES_FILE, "w", encoding="utf-8") as f:
            json.dump(last_pages, f, ensure_ascii=False)
    except Exception:
        pass

def save_books():
    try:
        with open(LAST_BOOKS_FILE, "w", encoding="utf-8") as f:
            json.dump(last_books, f, ensure_ascii=False)
    except Exception:
        pass

def save_user_status():
    try:
        with open(USER_STATUS_FILE, "w", encoding="utf-8") as f:
            json.dump(user_status, f, ensure_ascii=False)
    except Exception:
        pass

def get_user_status_data(user_id):
    key = str(user_id)
    data = user_status.get(key, {})
    if not isinstance(data, dict):
        data = {}
    status = data.get("status", "FREE")
    expires = data.get("expires", 0)
    if status == "GOLD":
        now = int(time.time())
        if expires and now >= expires:
            user_status[key] = {"status": "FREE", "expires": 0}
            save_user_status()
            return {"status": "FREE", "expires": 0, "days_left": 0}
        days_left = 0
        if expires:
            days_left = max(0, int((expires - now) / 86400))
        return {"status": "GOLD", "expires": expires, "days_left": days_left}
    return {"status": "FREE", "expires": 0, "days_left": 0}

def set_user_gold(user_id):
    key = str(user_id)
    now = int(time.time())
    user_status[key] = {"status": "GOLD", "expires": now + SUB_DAYS * 86400}
    save_user_status()

load_state()

HTML_PAGE = r'''
<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>TARIXON</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js"></script>
<script>
  if (window.pdfjsLib) {
    pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
  }
</script>
<style>
:root{--bg-dark:#0B0F19;--bg-card:#131A2A;--bg-card-light:#1B2338;--gold:#E5B84B;--text-white:#fff;--text-gray:#8A94A6;--history-gradient:linear-gradient(135deg,#1A2332 0%,#2A3448 100%);--green:#22C55E;--red:#EF4444;--purple:#6366F1;}
*{margin:0;padding:0;box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;-moz-user-select:none;-ms-user-select:none;user-select:none;-webkit-touch-callout:none;}
body{background:var(--bg-dark);color:var(--text-white);padding:20px 18px 100px;min-height:100vh;-webkit-user-select:none;user-select:none;}
.page{display:none;animation:fadeIn .25s ease-in-out}.page.active{display:block}
@keyframes fadeIn{from{opacity:0;transform:translateY(6px)}to{opacity:1;transform:translateY(0)}}
.header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:25px}.header-left .brand{color:var(--gold);font-size:13px;font-weight:600;margin-bottom:8px}.header-left h1{font-size:26px;line-height:1.2}.avatar{width:50px;height:50px;border-radius:50%;border:2px solid var(--gold);background:#1B2338;display:flex;align-items:center;justify-content:center;font-size:22px}
.section-title{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}.section-title h2{font-size:20px}.section-title span{color:var(--gold);font-size:14px}
.active-course-card{background:var(--history-gradient);border-radius:24px;padding:20px;margin-bottom:25px;position:relative;overflow:hidden;border:1px solid rgba(229,184,75,.15)}
.history-visual{height:150px;display:flex;align-items:center;justify-content:center;margin-bottom:8px;border-radius:16px;overflow:hidden;background:#0E1320}
.history-visual svg{width:220px;height:140px}
.course-info-row{display:flex;justify-content:space-between;align-items:flex-end}.course-info h3{font-size:20px;margin-bottom:4px}.course-info p{color:var(--text-gray);font-size:13px;margin-bottom:10px}.next-lesson{color:var(--text-gray);font-size:12px;line-height:1.4}.progress-circle{position:relative;width:60px;height:60px;margin-right:12px}.progress-circle svg{transform:rotate(-90deg)}.progress-circle .bg{fill:none;stroke:#1B2A40;stroke-width:6}.progress-circle .fill{fill:none;stroke:var(--gold);stroke-width:6;stroke-linecap:round;stroke-dasharray:150;stroke-dashoffset:75}.progress-text{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:12px}
.btn-continue{background:var(--gold);color:#0B0F19;border:none;padding:12px 20px;border-radius:14px;font-weight:700;margin-top:10px;cursor:pointer}
.categories{display:flex;gap:10px;overflow-x:auto;padding-bottom:5px;margin-bottom:25px;scrollbar-width:none}.cat-pill{padding:10px 20px;border-radius:20px;background:var(--bg-card);color:var(--text-gray);white-space:nowrap;cursor:pointer}.cat-pill.active{background:var(--gold);color:#0B0F19;font-weight:700}
.recommended-scroll{display:flex;gap:15px;overflow-x:auto;padding-bottom:10px}.rec-card{min-width:200px;height:150px;border-radius:20px;background:var(--history-gradient);padding:15px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer}.badge-open{align-self:flex-end;color:var(--gold);font-size:11px}.icon-big{font-size:55px;text-align:center}.rec-title{font-size:13px;font-weight:600}
.list-item{background:var(--bg-card);border-radius:18px;padding:16px;margin-bottom:12px;display:flex;align-items:center;gap:15px}.list-icon{width:46px;height:46px;background:var(--bg-card-light);border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px}.list-text h4{font-size:15px;margin-bottom:3px}.list-text p{font-size:12px;color:var(--text-gray)}
.profile-hero{background:var(--history-gradient);border-radius:24px;padding:25px;text-align:center;margin-bottom:20px}.avatar-big{width:80px;height:80px;border-radius:50%;background:var(--bg-card-light);margin:0 auto 12px;display:flex;align-items:center;justify-content:center;font-size:36px;border:3px solid var(--gold)}.profile-hero p{color:var(--text-gray);font-size:13px;margin-top:4px}
.bottom-nav{position:fixed;bottom:0;left:0;right:0;background:#0E1320;display:flex;justify-content:space-around;padding:8px 6px 18px;border-top:1px solid #1B2338;z-index:100}.nav-item{display:flex;flex-direction:column;align-items:center;gap:4px;color:var(--text-gray);font-size:10px;cursor:pointer;padding:6px 12px;border-radius:12px;flex:1}.nav-item.active{color:var(--gold);background:#1B2338}.nav-icon{font-size:20px}
.folder-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:15px}.folder-card{background:#102A1A;border:1px solid #1F4A2D;border-radius:12px;padding:14px 12px;color:#D6F5DF;display:flex;align-items:center;gap:8px;cursor:pointer;position:relative}.f-icon{font-size:20px}.f-name{font-size:13px;font-weight:600;line-height:1.3}
.folder-card.locked{background:#1A1A1A;border:1px solid #2A2A2A;color:#666;opacity:.75}
.folder-card.locked .f-name{color:#888}
.folder-card.locked .lock-ic{position:absolute;right:8px;top:8px;font-size:14px}
.topic-item{background:var(--bg-card);border-radius:14px;padding:14px;margin-bottom:10px;display:flex;align-items:center;gap:12px;cursor:pointer;border:1px solid #1B2338;flex-direction:column;align-items:stretch}
.topic-top{display:flex;align-items:center;gap:12px}
.topic-icon{font-size:20px}.topic-name{font-size:14px;font-weight:600}.topic-count{font-size:11px;color:var(--text-gray);margin-top:2px}
.back-btn{background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35);padding:8px 16px;border-radius:12px;font-size:13px;font-weight:700;cursor:pointer}
.test-topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}.test-finish{background:var(--green);color:#fff;border:none;padding:8px 16px;border-radius:12px;font-weight:700}.test-progress-bar{height:4px;background:#1B2338;border-radius:4px;margin-bottom:18px;overflow:hidden}.test-progress-fill{height:100%;background:var(--gold);width:0%;transition:.3s}.test-question-meta{display:flex;justify-content:space-between;margin-bottom:14px;font-size:13px;color:var(--text-gray)}.test-question-text{font-size:17px;line-height:1.5;margin-bottom:20px}.opt-btn{display:flex;align-items:center;gap:14px;width:100%;background:#131A2A;border:1px solid #2A3448;border-radius:16px;padding:14px;margin-bottom:12px;cursor:pointer;text-align:left;color:#fff}.opt-btn.selected{border-color:var(--gold);background:#1E2A1E}.opt-letter{width:34px;height:34px;border-radius:10px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--text-gray)}.opt-btn.selected .opt-letter{background:var(--gold);color:#0B0F19}.test-nav-row{display:flex;gap:10px;margin-top:20px}.btn-nav{flex:1;padding:14px;border-radius:14px;border:none;font-weight:700;cursor:pointer}.btn-prev{background:#1B2338;color:#fff}.btn-next{background:var(--purple);color:#fff}
.test-intro{background:var(--bg-card);border-radius:20px;padding:24px;text-align:center}.test-intro h2{font-size:20px;margin-bottom:8px}.meta{color:var(--text-gray);font-size:13px;margin-bottom:16px}.action-row{display:flex;gap:10px}.btn-outline,.btn-start{flex:1;padding:14px;border-radius:14px;font-weight:700;cursor:pointer}.btn-outline{background:transparent;border:1px solid #2A3448;color:#fff}.btn-start{background:var(--gold);color:#0B0F19;border:none}
.result-wrap{display:flex;flex-direction:column;align-items:center;padding:20px 0}.result-circle{position:relative;width:160px;height:160px;margin-bottom:18px}.result-circle svg{transform:rotate(-90deg)}.result-circle .bg{fill:none;stroke:#1B2338;stroke-width:12}.result-circle .fill{fill:none;stroke:var(--gold);stroke-width:12;stroke-linecap:round}.result-pct{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:34px;font-weight:800}.result-title{font-size:22px;margin-bottom:6px;text-align:center}.result-sub{color:var(--text-gray);font-size:14px;margin-bottom:20px;text-align:center}.result-stats{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;width:100%;margin-bottom:20px}.res-box{background:var(--bg-card);border-radius:14px;padding:14px;text-align:center}.res-box .num{font-size:22px;font-weight:800}.res-box .lbl{font-size:12px;color:var(--text-gray);margin-top:4px}.btn-retry{width:100%;background:var(--gold);color:#0B0F19;border:none;padding:15px;border-radius:16px;font-weight:700;cursor:pointer}
.attempt-item,.review-card{background:var(--bg-card);border-radius:16px;padding:16px;margin-bottom:12px;border:1px solid #1B2338}.attempt-top{display:flex;justify-content:space-between;margin-bottom:8px}.attempt-badge{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700}.attempt-badge.low{color:var(--red)}.attempt-badge.mid{color:var(--gold)}.attempt-badge.high{color:var(--green)}.attempt-name{font-size:15px;font-weight:700}.attempt-meta{color:var(--text-gray);font-size:12px;margin-top:4px}.review-q-num{display:flex;justify-content:space-between;margin-bottom:10px;font-size:13px;color:var(--text-gray)}.review-status{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700}.review-status.wrong{color:var(--red)}.review-status.correct{color:var(--green)}.review-status.unanswered{color:var(--gold)}.review-q-text{font-size:15px;line-height:1.5;margin-bottom:14px}.review-opt{display:flex;align-items:center;gap:12px;padding:12px;border-radius:12px;border:1px solid #2A3448;margin-bottom:10px;font-size:14px}.review-opt.correct{border-color:var(--green);background:rgba(34,197,94,.12)}.review-opt.wrong{border-color:var(--red);background:rgba(239,68,68,.12)}.letter{width:28px;height:28px;border-radius:8px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700}.review-explain{background:#1B2338;border-radius:12px;padding:12px;font-size:13px;color:var(--text-gray);line-height:1.5;margin-top:10px}.review-explain b{color:var(--gold)}

/* O'RTACHA NATIJA BLOKI */
.average-box{background:var(--bg-card);border:1px solid #1F2A3D;border-radius:16px;padding:14px;margin-bottom:16px;}
.average-left{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;}
.average-label{font-size:13px;color:var(--text-gray);font-weight:600;}
.average-value{font-size:20px;font-weight:800;color:var(--gold);}
.average-bar{height:8px;background:#1B2338;border-radius:999px;overflow:hidden;}
.average-bar-fill{height:100%;width:0%;background:var(--gold);border-radius:999px;transition:width .4s ease, background .3s ease;}

/* TEST PAPKALARIDAGI KICHIK RING */
.f-ring{position:relative;width:44px;height:44px;display:flex;align-items:center;justify-content:center;flex-shrink:0;}
.f-ring svg{display:block;}
.f-ring-txt{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:10px;font-weight:800;color:#fff;}

/* MAVZULAR RO'YXATIDAGI CHIZIQLI PROGRESS — PASTKI QISMDA */
.topic-progress{margin-top:10px;display:flex;flex-direction:column;gap:5px;}
.topic-progress-top{display:flex;justify-content:space-between;align-items:center;}
.topic-progress-pct{font-size:11px;font-weight:800;color:var(--gold);}
.topic-progress-bar{width:100%;height:6px;background:#1B2338;border-radius:999px;overflow:hidden;}
.topic-progress-fill{height:100%;width:0%;background:var(--gold);border-radius:999px;}

/* PDF VERTIKAL + ZOOM + SCROLL */
#page-pdf.active{padding:0;}
#pdf-topbar{transition:transform .25s ease, opacity .25s ease;}
#pdf-container{
  transition:height .25s ease;
  position:relative;
  touch-action:pan-x pan-y;
  -webkit-overflow-scrolling:touch;
  overflow:auto;
  overflow-x:auto;
  overflow-y:auto;
  background:#131A2A;
}
#pdf-pages-wrap{display:flex;flex-direction:column;align-items:center;width:max-content;min-width:100%;padding:10px 0;margin:0 auto;}
.pdf-canvas-el{display:block;margin:0 auto 12px;background:#fff;transform-origin:top left;}
body.pdf-fullscreen{padding:0 !important;overflow:hidden;}
body.pdf-fullscreen .bottom-nav{transform:translateY(120%);opacity:0;pointer-events:none;}
body.pdf-fullscreen #pdf-topbar{position:absolute;top:0;left:0;right:0;z-index:20;padding:10px 14px;background:rgba(11,15,25,.85);transform:translateY(-120%);opacity:0;pointer-events:none;}
body.pdf-fullscreen #pdf-container{position:fixed;top:0;left:0;right:0;bottom:0;height:100vh !important;border-radius:0 !important;padding:0 !important;z-index:10;}
body.pdf-landscape #pdf-container{padding:0 !important;}
.zoom-info{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:rgba(11,15,25,.85);color:var(--gold);padding:6px 14px;border-radius:12px;font-size:13px;z-index:30;display:none;}

/* KUNDUZGI / TUNGI REJIM TUGMALARI */
#pdf-topbar .topbar-right{display:flex;align-items:center;gap:6px;}
.mode-btn{background:var(--bg-card-light);color:var(--text-white);border:1px solid #2A3448;width:36px;height:36px;border-radius:10px;display:flex;align-items:center;justify-content:center;font-size:17px;cursor:pointer;transition:all .2s;}
.mode-btn.active{background:var(--gold);color:#0B0F19;border-color:var(--gold);}
body.pdf-night .pdf-canvas-el{filter: invert(1) hue-rotate(180deg) contrast(0.95);background:#111;}
body.pdf-night #pdf-container{background:#000;}
body.pdf-night #pdf-pages-wrap{background:#000;}
body.pdf-night #pdf-topbar{background:#0B0F19;}

/* TESTNI TUGATISH CONFIRM MODAL */
.confirm-overlay{
  position:fixed;top:0;left:0;right:0;bottom:0;
  background:rgba(0,0,0,.65);
  display:none;
  align-items:center;justify-content:center;
  z-index:200;
  padding:20px;
}
.confirm-overlay.show{display:flex;}
.confirm-box{
  background:#131A2A;
  border:1px solid #1F2A3D;
  border-radius:20px;
  padding:24px 20px;
  width:100%;
  max-width:340px;
  text-align:center;
}
.confirm-title{font-size:18px;font-weight:800;margin-bottom:8px;}
.confirm-sub{font-size:13px;color:var(--text-gray);margin-bottom:20px;}
.confirm-actions{display:flex;gap:12px;}
.confirm-no{
  flex:1;
  background:rgba(239,68,68,.15);
  color:#EF4444;
  border:1px solid rgba(239,68,68,.4);
  border-radius:14px;
  padding:14px;
  font-weight:700;
  cursor:pointer;
}
.confirm-yes{
  flex:1;
  background:var(--green);
  color:#fff;
  border:none;
  border-radius:14px;
  padding:14px;
  font-weight:700;
  cursor:pointer;
}

/* PROFIL — STATUS */
.status-pill{
  display:inline-flex;align-items:center;gap:8px;
  padding:10px 18px;border-radius:999px;
  font-size:14px;font-weight:800;
  margin:6px auto 0;
}
.status-pill.gold{
  background:rgba(229,184,75,.18);
  color:var(--gold);
  border:1px solid rgba(229,184,75,.45);
}
.status-pill.free{
  background:rgba(138,148,166,.15);
  color:var(--text-gray);
  border:1px solid rgba(138,148,166,.35);
}

/* OBUNA QOLGAN KUNLAR */
.sub-info{
  margin-top:10px;
  font-size:13px;
  font-weight:700;
  display:inline-flex;
  align-items:center;
  gap:6px;
  padding:6px 14px;
  border-radius:999px;
}
.sub-info.green{background:rgba(34,197,94,.15);color:#22C55E;border:1px solid rgba(34,197,94,.35);}
.sub-info.gold{background:rgba(229,184,75,.15);color:#E5B84B;border:1px solid rgba(229,184,75,.35);}
.sub-info.red{background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35);}

/* BOSH SAHIFA OGOHLANTIRISH BANNERI */
.expire-banner{
  display:none;
  background:rgba(239,68,68,.15);
  border:1px solid rgba(239,68,68,.45);
  color:#EF4444;
  border-radius:16px;
  padding:14px 16px;
  margin-bottom:16px;
  font-size:13px;
  font-weight:700;
  line-height:1.45;
  align-items:center;
  gap:10px;
}
.expire-banner.show{display:flex;}
.expire-banner .ic{font-size:20px;}

/* STATUS HARID QILISH SAHIFASI */
.buy-card{
  background:linear-gradient(180deg,#1A2332 0%,#131A2A 100%);
  border:1px solid #1F2A3D;
  border-radius:22px;
  padding:20px;
  margin-bottom:18px;
}
.buy-title{font-size:15px;color:var(--text-gray);font-weight:600;margin-bottom:14px}
.bank-card{
  background:linear-gradient(135deg,#0E2A47 0%,#0A1F36 100%);
  border-radius:18px;
  padding:20px;
  position:relative;
  overflow:hidden;
  border:1px solid rgba(255,255,255,.08);
}
.bank-card::after{
  content:'';
  position:absolute;right:-40px;top:-40px;
  width:150px;height:150px;border-radius:50%;
  background:rgba(255,255,255,.05);
}
.bank-chip{
  width:42px;height:32px;border-radius:8px;
  background:linear-gradient(135deg,#F5D061,#C99B2E);
  margin-bottom:18px;
  position:relative;
}
.bank-chip::after{
  content:'';position:absolute;left:6px;right:6px;top:50%;
  height:2px;background:rgba(0,0,0,.15);transform:translateY(-50%);
}
.bank-number{
  font-size:18px;font-weight:800;letter-spacing:1px;
  color:#fff;margin-bottom:10px;
  display:flex;align-items:center;gap:8px;
  white-space:nowrap;
}
.bank-owner{font-size:14px;color:rgba(255,255,255,.75);font-weight:600}
.copy-btn{
  background:rgba(255,255,255,.12);
  border:none;color:#fff;
  width:30px;height:30px;border-radius:8px;
  display:inline-flex;align-items:center;justify-content:center;
  font-size:14px;cursor:pointer;
  flex-shrink:0;
}
.receipt-card{
  background:#fff;
  border-radius:20px;
  padding:20px;
  color:#1F2937;
  margin-bottom:18px;
}
.receipt-row{
  display:flex;align-items:center;gap:12px;
  margin-bottom:14px;
}
.receipt-icon{
  width:44px;height:44px;border-radius:12px;
  background:#E8F0FE;
  display:flex;align-items:center;justify-content:center;
  font-size:20px;color:#1A73E8;flex-shrink:0;
}
.receipt-text{font-size:14px;line-height:1.45;color:#374151}
.receipt-text a{color:#1A73E8;font-weight:700;text-decoration:underline}
.btn-receipt{
  width:100%;
  background:#1FA463;
  color:#fff;
  border:none;
  border-radius:14px;
  padding:14px;
  font-size:15px;font-weight:700;
  display:flex;align-items:center;justify-content:center;gap:8px;
  cursor:pointer;
}
.profile-menu-card{
  background:#131A2A;
  border:1px solid #1F2A3D;
  border-radius:18px;
  padding:16px;
  display:flex;align-items:center;gap:14px;
  margin-bottom:12px;
  cursor:pointer;
}
.profile-menu-icon{
  width:50px;height:50px;border-radius:14px;
  background:#1B2338;
  display:flex;align-items:center;justify-content:center;
  font-size:22px;flex-shrink:0;
}
.profile-menu-text h4{font-size:16px;font-weight:700;margin-bottom:3px}
.profile-menu-text p{font-size:12px;color:var(--text-gray)}

/* GOLD NARX KARTASI */
.price-card{
  background:linear-gradient(135deg,#2A2208 0%,#1A1405 100%);
  border:1px solid rgba(229,184,75,.45);
  border-radius:22px;
  padding:22px 20px;
  margin-bottom:18px;
  text-align:center;
  position:relative;
  overflow:hidden;
}
.price-card::after{
  content:'';
  position:absolute;right:-50px;top:-50px;
  width:160px;height:160px;border-radius:50%;
  background:rgba(229,184,75,.08);
}
.price-label{
  font-size:13px;color:var(--gold);
  font-weight:700;letter-spacing:1px;
  text-transform:uppercase;
  margin-bottom:8px;
}
.price-value{
  font-size:38px;font-weight:900;
  color:var(--gold);
  letter-spacing:-1px;
  line-height:1.1;
  margin-bottom:6px;
}
.price-value small{font-size:16px;font-weight:700}
.price-desc{font-size:12px;color:var(--text-gray);}

/* NUSXA OLINDI TOAST */
.copy-toast{
  position:fixed;
  bottom:95px;
  left:50%;
  transform:translateX(-50%) translateY(20px);
  background:rgba(34,197,94,.95);
  color:#fff;
  padding:10px 20px;
  border-radius:999px;
  font-size:14px;
  font-weight:700;
  box-shadow:0 6px 20px rgba(0,0,0,.35);
  opacity:0;
  pointer-events:none;
  transition:all .25s ease;
  z-index:999;
  white-space:nowrap;
}
.copy-toast.show{
  opacity:1;
  transform:translateX(-50%) translateY(0);
}
</style>
</head>
<body>
<div id="page-home" class="page active">
 <div class="header"><div class="header-left"><div class="brand">TARIXON · Buyuk o‘tmish, yorqin kelajak!</div><h1>Xush kelibsiz,<br><span id="username">Foydalanuvchi</span></h1></div><div class="avatar">🏛️</div></div>

 <div id="expire-banner" class="expire-banner">
   <span class="ic">⚠️</span>
   <span id="expire-banner-text">Obunangiz tugashiga 3 kun qoldi!</span>
 </div>

 <div class="section-title"><h2>Faol kurs</h2></div>
 <div class="active-course-card">
   <div class="history-visual">
     <svg viewBox="0 0 220 140" fill="none" xmlns="http://www.w3.org/2000/svg">
       <circle cx="110" cy="70" r="62" stroke="#E5B84B" stroke-opacity=".18" stroke-width="2"/>
       <rect x="40" y="118" width="140" height="12" rx="4" fill="#0E1320"/>
       <path d="M86 96 Q110 42 134 96 Z" fill="#E5B84B"/>
       <path d="M98 96 Q110 62 122 96 Z" fill="#C99B2E"/>
       <rect x="92" y="96" width="36" height="22" fill="#E5B84B"/>
       <path d="M102 118 L102 100 Q110 90 118 100 L118 118 Z" fill="#0B0F19" stroke="#E5B84B" stroke-width="1.5"/>
       <rect x="58" y="62" width="12" height="56" rx="2" fill="#E5B84B"/>
       <path d="M58 62 Q64 46 70 62 Z" fill="#F5D061"/>
       <rect x="60" y="74" width="8" height="6" rx="1" fill="#0B0F19"/>
       <rect x="60" y="88" width="8" height="6" rx="1" fill="#0B0F19"/>
       <rect x="150" y="62" width="12" height="56" rx="2" fill="#E5B84B"/>
       <path d="M150 62 Q156 46 162 62 Z" fill="#F5D061"/>
       <rect x="152" y="74" width="8" height="6" rx="1" fill="#0B0F19"/>
       <rect x="152" y="88" width="8" height="6" rx="1" fill="#0B0F19"/>
       <path d="M72 100 Q82 80 92 100 Z" fill="#C99B2E"/>
       <path d="M128 100 Q138 80 148 100 Z" fill="#C99B2E"/>
       <circle cx="110" cy="30" r="4" fill="#F5D061"/>
     </svg>
   </div>
   <div class="course-info-row">
     <div class="course-info">
       <h3 id="home-active-guide-title">6-Qadimgi dunyo tarixi 2022</h3>
       <p>So‘nggi ochilgan qo‘llanma</p>
     </div>
   </div>
   <button class="btn-continue" onclick="continueLastPdf()">Davom ettirish ›</button>
 </div>

 <div id="home-average-box" class="average-box">
   <div class="average-left">
     <div class="average-label">Barcha testlar o‘rtacha natijasi</div>
     <div class="average-value" id="home-average-pct">0%</div>
   </div>
   <div class="average-bar"><div class="average-bar-fill" id="home-average-bar"></div></div>
 </div>

 <div class="section-title"><h2>Tavsiya etilgan mavzular</h2></div>
 <div class="recommended-scroll" id="home-recommended"></div>
</div>
<div id="page-guides" class="page"><div class="section-title"><h2>Qo'llanmalar</h2></div><div class="folder-grid" id="guides-grid"></div></div>

<div id="page-pdf" class="page">
  <div class="test-topbar" id="pdf-topbar">
    <button class="back-btn" onclick="closePdf()">← Orqaga</button>
    <div class="topbar-right">
      <span id="pdf-title" style="font-size:12px;color:var(--text-gray);margin-right:4px"></span>
      <button class="mode-btn" id="btn-day" onclick="setPdfMode('day')" title="Kunduzgi rejim">☀️</button>
      <button class="mode-btn" id="btn-night" onclick="setPdfMode('night')" title="Tungi rejim">🌙</button>
    </div>
  </div>
  <div id="pdf-container" style="height:75vh;">
    <div id="pdf-pages-wrap"></div>
  </div>
  <div id="zoom-info" class="zoom-info">100%</div>
</div>

<div id="page-tests" class="page"><div class="section-title"><h2>Testlar</h2></div><div class="folder-grid" id="tests-grid"></div></div>
<div id="page-topics" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToTests()">← Orqaga</button><div class="section-title"><h2 id="topics-title">Mavzular</h2><span id="topics-count"></span></div><div id="topics-list"></div></div>

<div id="page-test-intro" class="page">
  <button class="back-btn" style="margin-bottom:14px" onclick="goBackToTopics()">← Orqaga</button>
  <div class="test-intro">
    <h2 id="intro-title">Test nomi</h2>
    <div class="meta" id="intro-meta">0 savol · Vaqtsiz</div>
    <div class="action-row">
      <button class="btn-outline" onclick="openResultsList()">⏱ Natijalarim</button>
      <button class="btn-start" id="start-btn" onclick="startTopic()">▷ Boshlash</button>
    </div>
  </div>
</div>

<div id="page-test-run" class="page">
  <div class="test-topbar">
    <button class="back-btn" onclick="goBackToIntro()">← Orqaga</button>
    <button class="test-finish" onclick="askFinishTest()">✓ Tugatish</button>
  </div>
  <div class="test-progress-bar"><div class="test-progress-fill" id="test-progress-fill"></div></div>
  <div class="test-question-meta"><span id="test-progress"></span><span id="test-marked"></span></div>
  <div class="test-question-text" id="test-question"></div>
  <div id="test-options"></div>
  <div class="test-nav-row">
    <button class="btn-nav btn-prev" onclick="prevQuestion()">‹ Oldingi</button>
    <button class="btn-nav btn-next" id="btn-next-q" onclick="nextQuestion()">Keyingi ›</button>
  </div>
</div>

<div id="page-result" class="page">
  <div style="margin-bottom:14px">
    <button class="back-btn" onclick="goBackToIntro()">← Orqaga</button>
  </div>
  <div class="result-wrap">
    <div class="result-circle">
      <svg width="160" height="160"><circle class="bg" cx="80" cy="80" r="68"/><circle class="fill" id="result-fill" cx="80" cy="80" r="68"/></svg>
      <div class="result-pct" id="result-pct">0%</div>
    </div>
    <div class="result-title" id="result-title"></div>
    <div class="result-sub" id="result-sub"></div>
    <div class="result-stats">
      <div class="res-box"><div class="num" style="color:var(--green)" id="res-correct">0</div><div class="lbl">To'g'ri</div></div>
      <div class="res-box"><div class="num" style="color:var(--red)" id="res-wrong">0</div><div class="lbl">Xato</div></div>
      <div class="res-box"><div class="num" id="res-unanswered">0</div><div class="lbl">Javobsiz</div></div>
    </div>
    <button class="btn-retry" onclick="retryTest()">↻ Qayta ishlash</button>
    <button class="btn-nav btn-next" style="margin-top:12px;width:100%" onclick="openReview()">📋 Test tahlili</button>
  </div>
</div>

<div id="page-attempts" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToIntro()">← Orqaga</button><div class="section-title"><h2>Natijalarim</h2></div><div id="attempts-list"></div></div>

<div id="page-review" class="page">
  <button class="back-btn" style="margin-bottom:14px" onclick="goBackToResult()">← Orqaga</button>
  <div class="section-title"><h2>Test tahlili</h2></div>
  <div id="review-list"></div>
</div>

<div id="page-profile" class="page">
  <div class="profile-hero">
    <div class="avatar-big">🏛️</div>
    <h3 id="profile-name">Foydalanuvchi</h3>
    <p>ID: <span id="profile-id">0</span></p>
    <div id="profile-status-pill" class="status-pill free">STATUS: 🔓 FREE</div>
    <div id="profile-sub-info" class="sub-info green" style="display:none">📅 Obuna: 365 kun</div>
  </div>

  <div class="profile-menu-card" onclick="showPage('buy', document.querySelectorAll('.nav-item')[3])">
    <div class="profile-menu-icon">💎</div>
    <div class="profile-menu-text">
      <h4>Status harid qilish</h4>
      <p>GOLD statusga ega bo‘ling</p>
    </div>
  </div>

  <div class="profile-menu-card" onclick="openSupport()">
    <div class="profile-menu-icon">💬</div>
    <div class="profile-menu-text">
      <h4>Qo‘llab quvvatlash</h4>
      <p>Savollaringizga javob oling</p>
    </div>
  </div>

  <div class="profile-menu-card" onclick="shareApp()">
    <div class="profile-menu-icon">🔗</div>
    <div class="profile-menu-text">
      <h4>Ilovani ulashish</h4>
      <p>Botni do‘stlaringizga yuboring</p>
    </div>
  </div>
</div>

<div id="page-buy" class="page">
  <button class="back-btn" style="margin-bottom:14px" onclick="showPage('profile', document.querySelectorAll('.nav-item')[3])">← Orqaga</button>
  <div class="section-title"><h2>Status harid qilish</h2></div>

  <div class="price-card">
    <div class="price-label">👑 GOLD status</div>
    <div class="price-value">100 000 <small>so‘m</small></div>
    <div class="price-desc">365 kunlik to‘liq foydalanish huquqi</div>
  </div>

  <div class="buy-card">
    <div class="buy-title">Karta orqali to‘lov qilish:</div>
    <div class="bank-card">
      <div class="bank-chip"></div>
      <div class="bank-number">
        <span id="bank-card-number">4073420083937080</span>
        <button class="copy-btn" onclick="copyCardNumber()">⧉</button>
      </div>
      <div class="bank-owner">DAVRONBEK MADRAXIMOV</div>
    </div>
  </div>

  <div class="receipt-card">
    <div class="receipt-row">
      <div class="receipt-icon">✈️</div>
      <div class="receipt-text">
        Chekni <a href="https://t.me/TARIXON_BEK" target="_blank">@TARIXON_BEK</a> ga yuboring.
      </div>
    </div>
    <button class="btn-receipt" onclick="openReceiptUpload()">🧾 Chek yuklash</button>
  </div>
</div>

<div id="copy-toast" class="copy-toast">✅ Nusxa olindi!</div>

<div class="bottom-nav">
  <div class="nav-item active" onclick="showPage('home',this)"><div class="nav-icon">🏠</div><span>Bosh sahifa</span></div>
  <div class="nav-item" onclick="showPage('guides',this)"><div class="nav-icon">📖</div><span>Qo'llanmalar</span></div>
  <div class="nav-item" onclick="showPage('tests',this)"><div class="nav-icon">📝</div><span>Testlar</span></div>
  <div class="nav-item" onclick="showPage('profile',this)"><div class="nav-icon">👤</div><span>Profil</span></div>
</div>

<div id="confirm-finish" class="confirm-overlay">
  <div class="confirm-box">
    <div class="confirm-title">Testni yakunlamoqchimisiz?</div>
    <div class="confirm-sub">Belgilanmagan savollar hisobga olinmaydi.</div>
    <div class="confirm-actions">
      <button class="confirm-no" onclick="cancelFinishTest()">Yo'q</button>
      <button class="confirm-yes" onclick="confirmFinishTest()">Ha</button>
    </div>
  </div>
</div>

<script>
document.addEventListener('contextmenu', function(e) { e.preventDefault(); return false; });
document.addEventListener('copy', function(e) {
  if (e.target && e.target.tagName === 'TEXTAREA') return;
  e.preventDefault();
  return false;
});
document.addEventListener('cut', function(e) { e.preventDefault(); return false; });
document.addEventListener('selectstart', function(e) { e.preventDefault(); return false; });
document.addEventListener('dragstart', function(e) { e.preventDefault(); return false; });
document.addEventListener('gesturestart', function(e) { e.preventDefault(); });
document.addEventListener('dblclick', function(e) { e.preventDefault(); });

var pdfIsOpen = false;
var testIsOpen = false;
var activeTestBook = null;

var FREE_BOOK = "6-Qadimgi dunyo tarixi 2022";
var isGold = false;

function showPage(pg, el) {
  var pages = document.querySelectorAll('.page');
  for (var i = 0; i < pages.length; i++) pages[i].classList.remove('active');
  var target = document.getElementById('page-' + pg);
  if (target) target.classList.add('active');
  var navs = document.querySelectorAll('.nav-item');
  for (var j = 0; j < navs.length; j++) navs[j].classList.remove('active');
  if (el) el.classList.add('active');
  window.scrollTo(0, 0);

  if (pg !== 'pdf') {
    document.body.classList.remove('pdf-fullscreen');
    document.body.classList.remove('pdf-landscape');
    var pdfPage = document.getElementById('page-pdf');
    if (pdfPage && pdfPage.classList.contains('active')) pdfIsOpen = true;
  }

  if (pg === 'guides' && pdfIsOpen && currentPdfUrl) {
    var pdfPage = document.getElementById('page-pdf');
    if (pdfPage && pdfPage.querySelector('.pdf-canvas-el')) {
      var pages2 = document.querySelectorAll('.page');
      for (var i2 = 0; i2 < pages2.length; i2++) pages2[i2].classList.remove('active');
      pdfPage.classList.add('active');
      var navs2 = document.querySelectorAll('.nav-item');
      for (var j2 = 0; j2 < navs2.length; j2++) navs2[j2].classList.remove('active');
      if (navs2[1]) navs2[1].classList.add('active');
      window.scrollTo(0, 0);
      return;
    } else {
      pdfIsOpen = false;
    }
  }

  if (pg === 'tests') {
    if (activeTestBook && testIsOpen) {
      var topicsPage = document.getElementById('page-topics');
      if (topicsPage) {
        var pages3 = document.querySelectorAll('.page');
        for (var i3 = 0; i3 < pages3.length; i3++) pages3[i3].classList.remove('active');
        topicsPage.classList.add('active');
        var navs3 = document.querySelectorAll('.nav-item');
        for (var j3 = 0; j3 < navs3.length; j3++) navs3[j3].classList.remove('active');
        if (navs3[2]) navs3[2].classList.add('active');
        window.scrollTo(0, 0);
        return;
      }
    } else {
      renderTestFolderStats();
    }
  }

  if (pg === 'home') updateHomePage();
  if (pg === 'profile') updateProfileStatus();
}
try {
  if (window.Telegram && window.Telegram.WebApp) {
    var tg = window.Telegram.WebApp;
    if (tg.ready) tg.ready();
    if (tg.expand) tg.expand();
    if (tg.setHeaderColor) tg.setHeaderColor('#0B0F19');
    if (tg.setBackgroundColor) tg.setBackgroundColor('#0B0F19');
  }
} catch (e) {}

var params = new URLSearchParams(window.location.search);
var tgUser = null;
try {
  if (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.initDataUnsafe) {
    tgUser = window.Telegram.WebApp.initDataUnsafe.user || null;
  }
} catch (e) {}
var un = params.get('name') || (tgUser && tgUser.first_name) || 'Foydalanuvchi';
var ui = params.get('id') || (tgUser && tgUser.id) || '0';
document.getElementById('username').innerText = un;
document.getElementById('profile-name').innerText = un;
document.getElementById('profile-id').innerText = ui;

var folderNames = ["6-Qadimgi dunyo tarixi 2022","7-Jahon tarixi 2022","7-O'zbekiston tarixi 2022","8-Jahon tarixi 2024","8-O'zbekiston tarixi 2023","9-Jahon tarixi 2024","9-O'zbekiston tarixi 2024","10-Jahon tarixi 2022","10-O'zbekiston tarixi 2022","11-Jahon tarixi 2025","11-O'zbekiston tarixi 2025"];

var guidePdfs = ''' + json.dumps(guidePdfs, ensure_ascii=False) + r''';

function renderFolders(id, data, isTest) {
  var grid = document.getElementById(id);
  if (!grid) return;
  grid.innerHTML = '';
  for (var i = 0; i < data.length; i++) {
    (function(item) {
      var div = document.createElement('div');
      div.className = 'folder-card';
      var icon = document.createElement('span');
      icon.className = 'f-icon';
      icon.textContent = item.icon;
      var name = document.createElement('span');
      name.className = 'f-name';
      name.textContent = item.name;
      div.appendChild(icon);
      div.appendChild(name);
      if (!isGold && item.name !== FREE_BOOK) {
        div.classList.add('locked');
        var lock = document.createElement('span');
        lock.className = 'lock-ic';
        lock.textContent = '🔒';
        div.appendChild(lock);
      }
      div.onclick = function() {
        if (!isGold && item.name !== FREE_BOOK) {
          showLockAlert();
          return;
        }
        if (isTest) {
          openBook(item.name);
        } else {
          var pdfFile = guidePdfs[item.name];
          if (!pdfFile) {
            alert(item.name + ' qo‘llanmasi uchun PDF hali biriktirilmagan');
            return;
          }
          var fullUrl = window.location.origin + '/pdf/' + encodeURIComponent(pdfFile);
          openPdfInApp(item.name, fullUrl);
        }
      };
      grid.appendChild(div);
    })(data[i]);
  }
}

function showLockAlert() {
  alert('🔒 Bu bo‘lim GOLD status uchun. Statusni "Profil" → "Status harid qilish" orqali oling.');
}

function renderTestFolderStats() {
  var grid = document.getElementById('tests-grid');
  if (!grid) return;
  var cards = grid.querySelectorAll('.folder-card');
  if (!cards.length) return;
  for (var i = 0; i < cards.length; i++) {
    (function(card) {
      var nameEl = card.querySelector('.f-name');
      if (!nameEl) return;
      var bookName = nameEl.textContent;
      var pct = getLastBookPct(bookName);
      var circ = 2 * Math.PI * 16;
      var color = pct >= 70 ? '#22C55E' : pct >= 40 ? '#E5B84B' : '#EF4444';
      var existing = card.querySelector('.f-ring');
      if (existing) existing.remove();
      var ring = document.createElement('div');
      ring.className = 'f-ring';
      ring.innerHTML = '<svg width="44" height="44" viewBox="0 0 44 44">' +
        '<circle cx="22" cy="22" r="16" fill="none" stroke="#1B2338" stroke-width="5"/>' +
        '<circle cx="22" cy="22" r="16" fill="none" stroke="' + color + '" stroke-width="5" stroke-linecap="round" stroke-dasharray="' + circ + '" stroke-dashoffset="' + (circ * (1 - pct / 100)) + '" transform="rotate(-90 22 22)"/></svg>' +
        '<div class="f-ring-txt">' + pct + '%</div>';
      card.insertBefore(ring, card.firstChild);
    })(cards[i]);
  }
}

function getLastBookPct(bookName) {
  var topics = testBooks[bookName] || [];
  var sum = 0;
  var count = 0;
  for (var i = 0; i < topics.length; i++) {
    var key = bookName + '_' + i;
    var list = attempts[key] || [];
    if (list.length) {
      var last = list[list.length - 1];
      if (last && typeof last.pct === 'number') {
        sum += last.pct;
        count++;
      }
    }
  }
  return count > 0 ? Math.round(sum / count) : 0;
}

var currentPdfUrl = null;
var currentPdfKey = null;
var currentZoom = 1;
var currentVisiblePage = 0;
var pageObserver = null;

function getPdfPageKey(url) { return 'tarxon_lastpage_' + url; }

function saveLastPageToServer(url, idx) {
  try {
    var payload = JSON.stringify({ user_id: ui, url: url, page: idx });
    if (navigator.sendBeacon) {
      navigator.sendBeacon('/save-page', new Blob([payload], { type: 'application/json' }));
    } else {
      fetch('/save-page', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: payload }).catch(function(){});
    }
  } catch(e) {}
}
function saveLastPageLocal(url, idx) {
  try { localStorage.setItem('tarxon_lastpage_' + url, String(idx)); } catch(e) {}
}
function saveLastPage(idx) {
  currentVisiblePage = idx;
  if (currentPdfUrl) {
    saveLastPageLocal(currentPdfUrl, idx);
    saveLastPageToServer(currentPdfUrl, idx);
  }
}
function restoreLastPageFromServer(callback) {
  if (!currentPdfUrl) { callback(0); return; }
  try {
    fetch('/get-page?user_id=' + encodeURIComponent(ui) + '&url=' + encodeURIComponent(currentPdfUrl))
      .then(function(r) { return r.json(); })
      .then(function(data) { callback(data && typeof data.page === 'number' ? data.page : 0); })
      .catch(function() { callback(0); });
  } catch(e) { callback(0); }
}

function setupPageObserver() {
  var container = document.getElementById('pdf-container');
  var wrap = document.getElementById('pdf-pages-wrap');
  if (!container || !wrap) return;
  var canvases = wrap.querySelectorAll('.pdf-canvas-el');
  if (!canvases.length) return;
  if (pageObserver) { try { pageObserver.disconnect(); } catch(e) {} pageObserver = null; }
  pageObserver = new IntersectionObserver(function(entries) {
    var best = null, bestRatio = -1;
    for (var i = 0; i < entries.length; i++) {
      if (entries[i].isIntersecting && entries[i].intersectionRatio > bestRatio) {
        bestRatio = entries[i].intersectionRatio; best = entries[i].target;
      }
    }
    if (best) {
      var idx = parseInt(best.getAttribute('data-page-index'), 10);
      if (!isNaN(idx)) saveLastPage(idx);
    }
  }, { root: container, rootMargin: '0px', threshold: [0, 0.1, 0.5, 0.9, 1.0] });
  for (var i = 0; i < canvases.length; i++) {
    canvases[i].setAttribute('data-page-index', i);
    pageObserver.observe(canvases[i]);
  }
}

function scrollToPageIndex(pageIdx) {
  var wrap = document.getElementById('pdf-pages-wrap');
  var container = document.getElementById('pdf-container');
  if (!wrap || !container) return;
  var canvases = wrap.querySelectorAll('.pdf-canvas-el');
  if (!canvases.length) return;
  if (pageIdx >= canvases.length) pageIdx = canvases.length - 1;
  if (pageIdx < 0) pageIdx = 0;
  var target = canvases[pageIdx];
  if (!target) return;
  try { target.scrollIntoView({ block: 'start', behavior: 'auto' }); } catch(e) {}
  setTimeout(function() { try { container.scrollTop = target.offsetTop; } catch(e) {} }, 50);
  setTimeout(function() { try { container.scrollTop = target.offsetTop; } catch(e) {} }, 300);
  setTimeout(function() { try { container.scrollTop = target.offsetTop; } catch(e) {} }, 800);
}

function setPdfMode(mode) {
  if (mode === 'night') document.body.classList.add('pdf-night');
  else document.body.classList.remove('pdf-night');
  var bd = document.getElementById('btn-day'), bn = document.getElementById('btn-night');
  if (bd) bd.classList.toggle('active', mode !== 'night');
  if (bn) bn.classList.toggle('active', mode === 'night');
  try { localStorage.setItem('tarxon_pdf_mode', mode); } catch(e) {}
}
function loadPdfMode() {
  var m = 'day';
  try { m = localStorage.getItem('tarxon_pdf_mode') || 'day'; } catch(e) {}
  setPdfMode(m);
}

async function openPdfInApp(title, url) {
  currentPdfUrl = url; currentPdfKey = getPdfPageKey(url); currentZoom = 1; currentVisiblePage = 0; pdfIsOpen = true;
  try { localStorage.setItem('tarxon_lastpdf_name_' + ui, title); } catch(e) {}
  document.getElementById('pdf-title').innerText = title;
  switchPage('pdf');
  loadPdfMode();
  var container = document.getElementById('pdf-container');
  var wrap = document.getElementById('pdf-pages-wrap');
  if (wrap.querySelector('.pdf-canvas-el') && wrap.getAttribute('data-pdf-url') === url) {
    restoreLastPageFromServer(function(pageIdx) { if (pageIdx > 0) scrollToPageIndex(pageIdx); });
    return;
  }
  wrap.setAttribute('data-pdf-url', url);
  wrap.innerHTML = '<div style="color:#8A94A6;padding:20px;text-align:center">PDF yuklanmoqda...</div>';
  if (!window.pdfjsLib) { wrap.innerHTML = '<div style="color:#8A94A6;padding:20px;text-align:center">PDF.js kutubxonasi yuklanmadi</div>'; return; }
  try {
    var pdf = await pdfjsLib.getDocument(url).promise;
    wrap.innerHTML = '';
    var containerWidth = container.clientWidth || window.innerWidth;
    var dpr = window.devicePixelRatio || 1; if (dpr < 2) dpr = 2;
    var firstPage = await pdf.getPage(1);
    var baseViewport = firstPage.getViewport({ scale: 1 });
    var cssScale = (containerWidth - 20) / baseViewport.width;
    var renderScale = cssScale * dpr;
    for (var pageNum = 1; pageNum <= pdf.numPages; pageNum++) {
      var page = await pdf.getPage(pageNum);
      var viewport = page.getViewport({ scale: renderScale });
      var canvas = document.createElement('canvas');
      canvas.className = 'pdf-canvas-el';
      canvas.width = viewport.width; canvas.height = viewport.height;
      canvas.style.width = (viewport.width / dpr) + 'px';
      canvas.style.height = (viewport.height / dpr) + 'px';
      canvas.setAttribute('data-base-width', viewport.width / dpr);
      canvas.setAttribute('data-base-height', viewport.height / dpr);
      wrap.appendChild(canvas);
      var context = canvas.getContext('2d');
      await page.render({ canvasContext: context, viewport: viewport }).promise;
    }
    setupZoom(); setupPageObserver();
    restoreLastPageFromServer(function(pageIdx) { if (pageIdx > 0) scrollToPageIndex(pageIdx); });
  } catch (e) { wrap.innerHTML = '<div style="color:#8A94A6;padding:20px;text-align:center">PDF yuklab bo‘lmadi</div>'; }
}

function setupZoom() {
  var container = document.getElementById('pdf-container');
  var wrap = document.getElementById('pdf-pages-wrap');
  var canvases = wrap.querySelectorAll('.pdf-canvas-el');
  var zoomInfo = document.getElementById('zoom-info');
  var initialDistance = 0, initialZoom = 1, isPinching = false;
  var touchStartX = 0, touchStartY = 0, touchMoved = false;
  function getDistance(t1, t2) {
    var dx = t1.clientX - t2.clientX, dy = t1.clientY - t2.clientY;
    return Math.sqrt(dx * dx + dy * dy);
  }
  function applyZoom(z) {
    currentZoom = Math.max(0.5, Math.min(3, z));
    for (var i = 0; i < canvases.length; i++) {
      var c = canvases[i];
      var baseW = parseFloat(c.getAttribute('data-base-width')) || (c.width / (window.devicePixelRatio || 1));
      var baseH = parseFloat(c.getAttribute('data-base-height')) || (c.height / (window.devicePixelRatio || 1));
      c.style.width = (baseW * currentZoom) + 'px';
      c.style.height = (baseH * currentZoom) + 'px';
    }
    zoomInfo.style.display = 'block';
    zoomInfo.textContent = Math.round(currentZoom * 100) + '%';
  }
  container.addEventListener('touchstart', function(e) {
    if (e.touches.length === 2) {
      isPinching = true; touchMoved = true;
      initialDistance = getDistance(e.touches[0], e.touches[1]);
      initialZoom = currentZoom; e.preventDefault();
    } else if (e.touches.length === 1) {
      touchStartX = e.touches[0].clientX; touchStartY = e.touches[0].clientY; touchMoved = false;
    }
  }, { passive: false });
  container.addEventListener('touchmove', function(e) {
    if (e.touches.length === 2 && isPinching) {
      var newDist = getDistance(e.touches[0], e.touches[1]);
      applyZoom(initialZoom * (newDist / initialDistance)); e.preventDefault();
    } else if (e.touches.length === 1) {
      var dx = e.touches[0].clientX - touchStartX, dy = e.touches[0].clientY - touchStartY;
      if (Math.abs(dx) > 10 || Math.abs(dy) > 10) touchMoved = true;
    }
  }, { passive: false });
  container.addEventListener('touchend', function(e) {
    if (isPinching) { if (e.touches.length < 2) isPinching = false; return; }
    if (e.touches.length === 0) {
      if (!touchMoved) {
        if (e.target.closest && e.target.closest('.pdf-canvas-el')) togglePdfFullscreen();
      }
      setTimeout(function() { zoomInfo.style.display = 'none'; }, 1200);
    }
  }, { passive: true });
}

function togglePdfFullscreen() { document.body.classList.toggle('pdf-fullscreen'); }

function closePdf() {
  if (currentPdfUrl) {
    saveLastPageToServer(currentPdfUrl, currentVisiblePage);
    saveLastPageLocal(currentPdfUrl, currentVisiblePage);
  }
  if (pageObserver) { try { pageObserver.disconnect(); } catch(e) {} pageObserver = null; }
  var wrap = document.getElementById('pdf-pages-wrap');
  if (wrap) { wrap.innerHTML = ''; wrap.removeAttribute('data-pdf-url'); }
  currentPdfUrl = null; currentPdfKey = null; currentZoom = 1; pdfIsOpen = false;
  document.body.classList.remove('pdf-fullscreen');
  document.body.classList.remove('pdf-landscape');
  switchPage('guides');
}

var guidesData = folderNames.map(function(n) { return { name: n, icon: '📜' }; });
var testsData = folderNames.map(function(n) { return { name: n, icon: '' }; });

var testBooks = ''' + json.dumps(TEST_BOOKS, ensure_ascii=False) + r''';

var currentBook = null;
var currentTopicIndex = 0;
var currentIndex = 0;
var answers = [];
var attempts = {};
try { attempts = JSON.parse(localStorage.getItem('tarxon_attempts') || '{}'); } catch(e) { attempts = {}; }

function shuffleArray(arr) {
  var a = arr.slice();
  for (var i = a.length - 1; i > 0; i--) {
    var j = Math.floor(Math.random() * (i + 1));
    var tmp = a[i]; a[i] = a[j]; a[j] = tmp;
  }
  return a;
}

var currentQuestions = [];
var currentCorrectIndices = [];
var currentAnswerMap = [];

function switchPage(id) {
  var pages = document.querySelectorAll('.page');
  for (var i = 0; i < pages.length; i++) pages[i].classList.remove('active');
  var p = document.getElementById('page-' + id);
  if (p) p.classList.add('active');
  window.scrollTo(0, 0);
}

function saveTestBookToServer(bookName) {
  try {
    var payload = JSON.stringify({ user_id: ui, book: bookName || '' });
    if (navigator.sendBeacon) {
      navigator.sendBeacon('/save-book', new Blob([payload], { type: 'application/json' }));
    } else {
      fetch('/save-book', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: payload }).catch(function(){});
    }
  } catch(e) {}
  try { localStorage.setItem('tarxon_lastbook_' + ui, bookName || ''); } catch(e) {}
}

function restoreTestBookFromServer(callback) {
  try {
    fetch('/get-book?user_id=' + encodeURIComponent(ui))
      .then(function(r) { return r.json(); })
      .then(function(data) { callback(data && data.book ? data.book : null); })
      .catch(function() {
        try { callback(localStorage.getItem('tarxon_lastbook_' + ui) || null); } catch(e) { callback(null); }
      });
  } catch(e) {
    try { callback(localStorage.getItem('tarxon_lastbook_' + ui) || null); } catch(e) { callback(null); }
  }
}

function openBook(bookName) {
  if (!isGold && bookName !== FREE_BOOK) { showLockAlert(); return; }
  currentBook = bookName;
  activeTestBook = bookName;
  testIsOpen = true;
  saveTestBookToServer(bookName);
  var topics = testBooks[bookName] || [];
  document.getElementById('topics-title').innerText = bookName;
  document.getElementById('topics-count').innerText = topics.length + ' mavzu';
  var list = document.getElementById('topics-list');
  list.innerHTML = '';
  if (!topics.length) {
    list.innerHTML = '<div style="color:#8A94A6;padding:20px;text-align:center">Bu kitob uchun testlar hali kiritilmagan.</div>';
  }
  for (var i = 0; i < topics.length; i++) {
    (function(topic, idx) {
      var key = bookName + '_' + idx;
      var list2 = attempts[key] || [];
      var pct = list2.length ? list2[list2.length - 1].pct : 0;
      var color = pct >= 70 ? '#22C55E' : pct >= 40 ? '#E5B84B' : '#EF4444';
      var div = document.createElement('div');
      div.className = 'topic-item';
      var top = document.createElement('div');
      top.className = 'topic-top';
      var icon = document.createElement('span');
      icon.className = 'topic-icon';
      icon.textContent = '📝';
      var content = document.createElement('div');
      content.style.flex = '1';
      content.style.minWidth = '0';
      var title = document.createElement('div');
      title.className = 'topic-name';
      title.textContent = topic.title;
      var count = document.createElement('div');
      count.className = 'topic-count';
      count.textContent = topic.questions.length + ' savol';
      content.appendChild(title);
      content.appendChild(count);
      top.appendChild(icon);
      top.appendChild(content);
      div.appendChild(top);
      var progWrap = document.createElement('div');
      progWrap.className = 'topic-progress';
      var progTop = document.createElement('div');
      progTop.className = 'topic-progress-top';
      var progPct = document.createElement('div');
      progPct.className = 'topic-progress-pct';
      progPct.style.color = color;
      progPct.textContent = pct + '%';
      progTop.appendChild(progPct);
      var progBar = document.createElement('div');
      progBar.className = 'topic-progress-bar';
      var progFill = document.createElement('div');
      progFill.className = 'topic-progress-fill';
      progFill.style.width = pct + '%';
      progFill.style.background = color;
      progBar.appendChild(progFill);
      progWrap.appendChild(progTop);
      progWrap.appendChild(progBar);
      div.appendChild(progWrap);
      div.onclick = function() { openIntro(idx); };
      list.appendChild(div);
    })(topics[i], i);
  }
  switchPage('topics');
}

function openIntro(idx) {
  currentTopicIndex = idx;
  var topic = testBooks[currentBook][idx];
  var prev = attempts[currentBook + '_' + idx] || [];
  document.getElementById('intro-title').innerText = topic.title;
  document.getElementById('intro-meta').innerText = '📋 ' + topic.questions.length + ' savol · ⏱ Vaqtsiz';
  document.getElementById('start-btn').innerText = prev.length ? '↻ Qayta ishlash' : '▷ Boshlash';
  switchPage('test-intro');
}

function startTopic() {
  var qs = testBooks[currentBook][currentTopicIndex].questions;
  if (!qs || !qs.length) { alert('Test savollari topilmadi'); return; }
  var shuffledQuestions = shuffleArray(qs);
  currentQuestions = [];
  currentCorrectIndices = [];
  for (var i = 0; i < shuffledQuestions.length; i++) {
    var q = shuffledQuestions[i];
    var origCorrect = q.correct;
    var indexedOpts = [];
    for (var oi = 0; oi < q.options.length; oi++) {
      indexedOpts.push({ text: q.options[oi], origIndex: oi });
    }
    var shuffledOpts = shuffleArray(indexedOpts);
    var newCorrect = -1;
    var newOpts = [];
    for (var si = 0; si < shuffledOpts.length; si++) {
      newOpts.push(shuffledOpts[si].text);
      if (shuffledOpts[si].origIndex === origCorrect) newCorrect = si;
    }
    currentQuestions.push({
      q: q.q,
      options: newOpts,
      correct: newCorrect,
      explain: q.explain || ''
    });
    currentCorrectIndices.push(newCorrect);
  }
  currentIndex = 0;
  answers = [];
  for (var k = 0; k < currentQuestions.length; k++) answers.push(null);
  switchPage('test-run');
  showQuestion();
}

function showQuestion() {
  var q = currentQuestions[currentIndex];
  var total = currentQuestions.length;
  document.getElementById('test-progress').innerText = 'Savol ' + (currentIndex + 1) + ' / ' + total;
  var marked = 0;
  for (var m = 0; m < answers.length; m++) if (answers[m] !== null) marked++;
  document.getElementById('test-marked').innerText = marked + '/' + total + ' belgilandi';
  document.getElementById('test-progress-fill').style.width = ((currentIndex + 1) / total * 100) + '%';
  document.getElementById('test-question').innerText = q.q;
  var opts = document.getElementById('test-options');
  opts.innerHTML = '';
  var letters = ['A', 'B', 'C', 'D'];
  for (var i = 0; i < q.options.length; i++) {
    (function(optIndex) {
      var btn = document.createElement('button');
      btn.className = 'opt-btn' + (answers[currentIndex] === optIndex ? ' selected' : '');
      var lab = document.createElement('span');
      lab.className = 'opt-letter';
      lab.textContent = letters[optIndex];
      var txt = document.createElement('span');
      txt.textContent = q.options[optIndex];
      btn.appendChild(lab);
      btn.appendChild(txt);
      btn.onclick = function() { answers[currentIndex] = optIndex; showQuestion(); };
      opts.appendChild(btn);
    })(i);
  }
  var nextBtn = document.getElementById('btn-next-q');
  if (nextBtn) {
    if (currentIndex >= total - 1) {
      nextBtn.style.display = 'none';
    } else {
      nextBtn.style.display = 'block';
    }
  }
}

function nextQuestion() {
  if (currentIndex < currentQuestions.length - 1) { currentIndex++; showQuestion(); }
  else finishTest();
}
function prevQuestion() { if (currentIndex > 0) { currentIndex--; showQuestion(); } }

function askFinishTest() {
  var modal = document.getElementById('confirm-finish');
  if (modal) modal.classList.add('show');
}
function cancelFinishTest() {
  var modal = document.getElementById('confirm-finish');
  if (modal) modal.classList.remove('show');
}
function confirmFinishTest() {
  var modal = document.getElementById('confirm-finish');
  if (modal) modal.classList.remove('show');
  finishTest();
}

function finishTest() {
  if (!currentQuestions.length) return;
  var correct = 0, wrong = 0, unanswered = 0;
  for (var i = 0; i < currentQuestions.length; i++) {
    if (answers[i] === null) unanswered++;
    else if (answers[i] === currentQuestions[i].correct) correct++;
    else wrong++;
  }
  var pct = Math.round(correct / currentQuestions.length * 100);
  var key = currentBook + '_' + currentTopicIndex;
  if (!attempts[key]) attempts[key] = [];
  var ansCopy = [];
  for (var c = 0; c < answers.length; c++) ansCopy.push(answers[c]);
  attempts[key].push({
    date: new Date().toLocaleDateString('uz-UZ'),
    pct: pct, correct: correct, wrong: wrong, unanswered: unanswered,
    total: currentQuestions.length,
    answers: ansCopy
  });
  try { localStorage.setItem('tarxon_attempts', JSON.stringify(attempts)); } catch(e) {}
  switchPage('result');
  document.getElementById('result-pct').innerText = pct + '%';
  var circle = document.getElementById('result-fill');
  var circ = 2 * Math.PI * 68;
  circle.style.strokeDasharray = circ;
  circle.style.strokeDashoffset = circ * (1 - pct / 100);
  circle.style.stroke = pct >= 70 ? '#22C55E' : pct >= 40 ? '#E5B84B' : '#EF4444';
  document.getElementById('result-sub').innerText = testBooks[currentBook][currentTopicIndex].title;
  document.getElementById('res-correct').innerText = correct;
  document.getElementById('res-wrong').innerText = wrong;
  document.getElementById('res-unanswered').innerText = unanswered;
  document.getElementById('result-title').innerText = pct >= 70 ? 'Ajoyib natija! 🎉' : pct >= 40 ? 'Yaxshi, davom eting 👍' : 'Yana mashq qilish kerak 💪';
}

function retryTest() { startTopic(); }
function goBackToTests() { activeTestBook = null; testIsOpen = false; saveTestBookToServer(''); switchPage('tests'); }
function goBackToTopics() { switchPage('topics'); }
function goBackToIntro() { switchPage('test-intro'); }
function goBackToResult() { switchPage('result'); }

function openResultsList() {
  var list = attempts[currentBook + '_' + currentTopicIndex] || [];
  var box = document.getElementById('attempts-list');
  box.innerHTML = '';
  if (!list.length) box.innerHTML = '<div style="color:#8A94A6;text-align:center;padding:30px">Hali urinishlar yo‘q</div>';
  for (var i = list.length - 1; i >= 0; i--) {
    (function(a, idx) {
      var div = document.createElement('div');
      div.className = 'attempt-item';
      var cls = a.pct >= 70 ? 'high' : a.pct >= 40 ? 'mid' : 'low';
      div.innerHTML = '<div class="attempt-top"><span class="attempt-badge ' + cls + '">' + a.pct + '%</span><span>›</span></div><div class="attempt-name">' + (idx + 1) + '-urinish</div><div class="attempt-meta">📅 ' + a.date + ' · 🎯 ' + a.correct + '/' + a.total + ' ball</div>';
      div.onclick = function() { openReviewAttempt(a); };
      box.appendChild(div);
    })(list[i], i);
  }
  switchPage('attempts');
}

var reviewAnswers = null;
function openReview() {
  var list = attempts[currentBook + '_' + currentTopicIndex] || [];
  reviewAnswers = list.length ? list[list.length - 1].answers : answers;
  showReview();
  switchPage('review');
}
function openReviewAttempt(attempt) { reviewAnswers = attempt.answers; showReview(); switchPage('review'); }

function showReview() {
  var qs = currentQuestions;
  var box = document.getElementById('review-list');
  box.innerHTML = '';
  var letters = ['A', 'B', 'C', 'D'];
  for (var qi = 0; qi < qs.length; qi++) {
    (function(q, idx) {
      var userAns = reviewAnswers ? reviewAnswers[idx] : null;
      var isCorrect = userAns === q.correct;
      var isUnanswered = userAns === null;
      var statusClass = isUnanswered ? 'unanswered' : (isCorrect ? 'correct' : 'wrong');
      var statusText = isUnanswered ? 'Javobsiz' : (isCorrect ? '✓ To‘g‘ri' : '✕ Xato');
      var card = document.createElement('div');
      card.className = 'review-card';
      card.innerHTML = '<div class="review-q-num"><span>' + (idx + 1) + '-savol</span><span class="review-status ' + statusClass + '">' + statusText + '</span></div><div class="review-q-text"></div>';
      card.querySelector('.review-q-text').textContent = q.q;
      for (var oi = 0; oi < q.options.length; oi++) {
        var cls = '';
        if (!isUnanswered) {
          cls = oi === q.correct ? 'correct' : (oi === userAns && !isCorrect ? 'wrong' : '');
        } else {
          cls = oi === q.correct ? 'correct' : '';
        }
        var row = document.createElement('div');
        row.className = 'review-opt ' + cls;
        var letter = document.createElement('span');
        letter.className = 'letter'; letter.textContent = letters[oi];
        var text = document.createElement('span');
        text.textContent = q.options[oi];
        row.appendChild(letter); row.appendChild(text); card.appendChild(row);
      }
      var explain = document.createElement('div');
      explain.className = 'review-explain';
      var b = document.createElement('b'); b.textContent = 'Izoh: ';
      explain.appendChild(b);
      explain.appendChild(document.createTextNode(q.explain || 'Izoh mavjud emas.'));
      card.appendChild(explain); box.appendChild(card);
    })(qs[qi], qi);
  }
  if (!box.innerHTML) box.innerHTML = '<div style="color:#8A94A6;text-align:center;padding:30px">Savollar yo‘q!</div>';
}

var currentUserStatus = { status: 'FREE', expires: 0, days_left: 0 };

function updateProfileStatus() {
  var pill = document.getElementById('profile-status-pill');
  var subInfo = document.getElementById('profile-sub-info');
  var st = currentUserStatus.status;
  var days = currentUserStatus.days_left;
  isGold = (st === 'GOLD');
  if (pill) {
    if (st === 'GOLD') {
      pill.className = 'status-pill gold';
      pill.textContent = 'STATUS: 👑 GOLD';
    } else {
      pill.className = 'status-pill free';
      pill.textContent = 'STATUS: 🔓 FREE';
    }
  }
  if (subInfo) {
    if (st === 'GOLD' && days > 0) {
      subInfo.style.display = 'inline-flex';
      if (days >= 30) {
        subInfo.className = 'sub-info green';
        subInfo.textContent = '📅 Obuna: ' + days + ' kun qoldi';
      } else if (days > 3) {
        subInfo.className = 'sub-info gold';
        subInfo.textContent = '📅 Obuna: ' + days + ' kun qoldi';
      } else {
        subInfo.className = 'sub-info red';
        subInfo.textContent = '⚠️ Obuna: ' + days + ' kun qoldi!';
      }
    } else {
      subInfo.style.display = 'none';
    }
  }
  renderFolders('guides-grid', guidesData, false);
  renderFolders('tests-grid', testsData, true);
  renderTestFolderStats();
}

function updateExpireBanner() {
  var banner = document.getElementById('expire-banner');
  var text = document.getElementById('expire-banner-text');
  if (!banner) return;
  var st = currentUserStatus.status;
  var days = currentUserStatus.days_left;
  if (st === 'GOLD' && days > 0 && days <= 3) {
    banner.classList.add('show');
    if (text) text.textContent = 'Obunangiz tugashiga ' + days + ' kun qoldi! Statusni yangilang.';
  } else {
    banner.classList.remove('show');
  }
}

function openSupport() {
  try {
    if (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.openTelegramLink) {
      window.Telegram.WebApp.openTelegramLink('https://t.me/TARIXON_BEK');
    } else {
      window.open('https://t.me/TARIXON_BEK', '_blank');
    }
  } catch(e) {}
}

function shareApp() {
  var url = 'https://t.me/tarixonbot';
  var text = 'TARIXON — Tarix sari ishonchli qadam! Buyuk o‘tmish, yorqin kelajak!';
  var shareUrl = 'https://t.me/share/url?url=' + encodeURIComponent(url) + '&text=' + encodeURIComponent(text);
  try {
    if (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.openTelegramLink) {
      window.Telegram.WebApp.openTelegramLink(shareUrl);
    } else {
      window.open(shareUrl, '_blank');
    }
  } catch(e) {}
}

var copyToastTimer = null;
function showCopyToast(text) {
  var toast = document.getElementById('copy-toast');
  if (!toast) return;
  toast.textContent = text || '✅ Nusxa olindi!';
  toast.classList.add('show');
  if (copyToastTimer) clearTimeout(copyToastTimer);
  copyToastTimer = setTimeout(function() {
    toast.classList.remove('show');
  }, 1800);
}

function fallbackCopy(text, callback) {
  try {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.style.position = 'fixed';
    ta.style.left = '-9999px';
    ta.style.top = '0';
    document.body.appendChild(ta);
    ta.focus();
    ta.select();
    var ok = document.execCommand('copy');
    document.body.removeChild(ta);
    if (callback) callback(ok);
  } catch(e) {
    if (callback) callback(false);
  }
}

function copyCardNumber() {
  var num = '4073420083937080';
  function onCopied() {
    showCopyToast('✅ Nusxa olindi!');
    try {
      if (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.HapticFeedback) {
        window.Telegram.WebApp.HapticFeedback.notificationOccurred('success');
      }
    } catch(e) {}
  }
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(num).then(onCopied).catch(function() {
        fallbackCopy(num, onCopied);
      });
    } else {
      fallbackCopy(num, onCopied);
    }
  } catch(e) {
    fallbackCopy(num, onCopied);
  }
}

function openReceiptUpload() {
  try {
    if (window.Telegram && window.Telegram.WebApp && window.Telegram.WebApp.openTelegramLink) {
      window.Telegram.WebApp.openTelegramLink('https://t.me/TARIXON_BEK');
    } else {
      window.open('https://t.me/TARIXON_BEK', '_blank');
    }
  } catch(e) {}
}

function updateHomePage() {
  var lastPdfName = null;
  try { lastPdfName = localStorage.getItem('tarxon_lastpdf_name_' + ui); } catch(e) {}
  var activeGuideTitle = document.getElementById('home-active-guide-title');
  if (activeGuideTitle) {
    if (lastPdfName && guidePdfs[lastPdfName]) {
      activeGuideTitle.innerText = lastPdfName;
    } else {
      activeGuideTitle.innerText = "6-Qadimgi dunyo tarixi 2022";
    }
  }
  var sum = 0, count = 0;
  for (var key in attempts) {
    if (!attempts.hasOwnProperty(key)) continue;
    var list = attempts[key];
    if (list && list.length) {
      var last = list[list.length - 1];
      if (last && typeof last.pct === 'number') {
        sum += last.pct;
        count++;
      }
    }
  }
  var avg = count > 0 ? Math.round(sum / count) : 0;
  var avgPctEl = document.getElementById('home-average-pct');
  var avgBarEl = document.getElementById('home-average-bar');
  if (avgPctEl) avgPctEl.innerText = count > 0 ? (avg + '%') : '0%';
  if (avgBarEl) {
    avgBarEl.style.width = avg + '%';
    avgBarEl.style.background = avg >= 70 ? '#22C55E' : avg >= 40 ? '#E5B84B' : '#EF4444';
  }
  var recBox = document.getElementById('home-recommended');
  if (!recBox) return;
  recBox.innerHTML = '';
  var items = [];
  for (var bk in testBooks) {
    if (!testBooks.hasOwnProperty(bk)) continue;
    var topics = testBooks[bk] || [];
    for (var ti = 0; ti < topics.length; ti++) {
      var key2 = bk + '_' + ti;
      var list2 = attempts[key2] || [];
      var pct = list2.length ? list2[list2.length - 1].pct : 0;
      items.push({ book: bk, idx: ti, title: topics[ti].title, pct: pct });
    }
  }
  items.sort(function(a, b) { return a.pct - b.pct; });
  var selected = items.slice(0, 3);
  if (!selected.length) {
    var firstBook = "6-Qadimgi dunyo tarixi 2022";
    var firstTopics = testBooks[firstBook] || [];
    for (var fi = 0; fi < Math.min(3, firstTopics.length); fi++) {
      selected.push({ book: firstBook, idx: fi, title: firstTopics[fi].title, pct: 0 });
    }
  }
  for (var i = 0; i < selected.length; i++) {
    (function(it) {
      var card = document.createElement('div');
      card.className = 'rec-card';
      var badge = document.createElement('div');
      badge.className = 'badge-open';
      badge.textContent = it.pct + '%';
      var title = document.createElement('div');
      title.className = 'rec-title';
      title.textContent = it.title;
      var icon = document.createElement('div');
      icon.className = 'icon-big';
      icon.textContent = '📜';
      card.appendChild(badge);
      card.appendChild(title);
      card.appendChild(icon);
      card.onclick = function() {
        currentBook = it.book;
        openIntro(it.idx);
      };
      recBox.appendChild(card);
    })(selected[i]);
  }
  if (!selected.length) {
    recBox.innerHTML = '<div style="color:#8A94A6;padding:12px">Hozircha mavzular yo‘q</div>';
  }
  updateExpireBanner();
}

function continueLastPdf() {
  var lastPdfName = null;
  try { lastPdfName = localStorage.getItem('tarxon_lastpdf_name_' + ui); } catch(e) {}
  var name = (lastPdfName && guidePdfs[lastPdfName]) ? lastPdfName : "6-Qadimgi dunyo tarixi 2022";
  var pdfFile = guidePdfs[name];
  if (!pdfFile) { showPage('guides', document.querySelectorAll('.nav-item')[1]); return; }
  var fullUrl = window.location.origin + '/pdf/' + encodeURIComponent(pdfFile);
  openPdfInApp(name, fullUrl);
}

renderFolders('guides-grid', guidesData, false);
renderFolders('tests-grid', testsData, true);
loadPdfMode();
updateHomePage();
renderTestFolderStats();
updateProfileStatus();

fetch('/get-user-status?user_id=' + encodeURIComponent(ui))
  .then(function(r) { return r.json(); })
  .then(function(data) {
    if (data) {
      currentUserStatus = {
        status: data.status || 'FREE',
        expires: data.expires || 0,
        days_left: data.days_left || 0
      };
      updateProfileStatus();
      updateExpireBanner();
    }
  })
  .catch(function() {});

restoreTestBookFromServer(function(bookName) {
  if (bookName && testBooks[bookName]) {
    activeTestBook = bookName;
    testIsOpen = true;
  }
});

window.addEventListener('orientationchange', function() {
  if (currentPdfUrl && document.getElementById('page-pdf').classList.contains('active')) {
    var title = document.getElementById('pdf-title').innerText;
    openPdfInApp(title, currentPdfUrl);
  }
});
window.addEventListener('resize', function() {
  var isLandscape = window.innerWidth > window.innerHeight;
  if (isLandscape) document.body.classList.add('pdf-landscape');
  else document.body.classList.remove('pdf-landscape');
});
</script>
</body>
</html>
'''

async def handle_page(request: web.Request) -> web.Response:
    return web.Response(text=HTML_PAGE, content_type="text/html", charset="utf-8")

async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="OK", content_type="text/plain")

async def handle_pdf(request: web.Request) -> web.Response:
    filename = request.match_info['filename']
    url = f"{GUIDES_BASE_URL}/{quote(filename)}"
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as resp:
            if resp.status != 200:
                return web.Response(status=404, text="PDF topilmadi")
            data = await resp.read()
    return web.Response(
        body=data,
        content_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "Access-Control-Allow-Origin": "*",
        },
    )

async def handle_save_page(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        user_id = str(data.get("user_id", "0"))
        url = data.get("url", "")
        page = int(data.get("page", 0))
        last_pages[f"{user_id}::{url}"] = page
        save_pages()
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_get_page(request: web.Request) -> web.Response:
    try:
        user_id = request.query.get("user_id", "0")
        url = request.query.get("url", "")
        page = last_pages.get(f"{user_id}::{url}", 0)
        return web.json_response({"page": page})
    except Exception as e:
        return web.json_response({"page": 0}, status=400)

async def handle_save_book(request: web.Request) -> web.Response:
    try:
        data = await request.json()
        user_id = str(data.get("user_id", "0"))
        book = data.get("book", "")
        last_books[user_id] = book
        save_books()
        return web.json_response({"ok": True})
    except Exception as e:
        return web.json_response({"ok": False, "error": str(e)}, status=400)

async def handle_get_book(request: web.Request) -> web.Response:
    try:
        user_id = request.query.get("user_id", "0")
        book = last_books.get(user_id, "")
        return web.json_response({"book": book})
    except Exception as e:
        return web.json_response({"book": ""}, status=400)

async def handle_get_user_status(request: web.Request) -> web.Response:
    try:
        user_id = request.query.get("user_id", "0")
        data = get_user_status_data(user_id)
        return web.json_response(data)
    except Exception as e:
        return web.json_response({"status": "FREE", "expires": 0, "days_left": 0}, status=400)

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
    port = int(os.environ.get("PORT", "10000"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    return runner

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.first_name or "Foydalanuvchi"
    query = urlencode({"id": user_id, "name": username})
    web_app = WebAppInfo(url=f"{WEBAPP_URL}?{query}")
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]
        ]
    )
    await message.answer(
        f"Salom, <b>{username}</b>!\n\n"
        f"<b>TARIXON</b> — Tarix sari ishonchli qadam!\n\n"
        f"ID: <code>{user_id}</code>\n"
        "Tarix kurslarini boshlash uchun pastdagi tugmani bosing:",
        reply_markup=keyboard
    )

async def main():
    runner = await start_web_server()
    try:
        await dp.start_polling(bot)
    finally:
        await runner.cleanup()
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
