import os
import json
import asyncio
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

def load_state():
    global last_pages, last_books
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
.section-title{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px}.section-title h2{font-size:20px}.section-title span{color:var(--gold);font-size:14px}
.bottom-nav{position:fixed;bottom:0;left:0;right:0;background:#0E1320;display:flex;justify-content:space-around;padding:8px 6px 18px;border-top:1px solid #1B2338;z-index:100}.nav-item{display:flex;flex-direction:column;align-items:center;gap:4px;color:var(--text-gray);font-size:10px;cursor:pointer;padding:6px 12px;border-radius:12px;flex:1}.nav-item.active{color:var(--gold);background:#1B2338}.nav-icon{font-size:20px}
.folder-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:15px}.folder-card{background:#102A1A;border:1px solid #1F4A2D;border-radius:12px;padding:14px 12px;color:#D6F5DF;display:flex;align-items:center;gap:8px;cursor:pointer}.f-icon{font-size:20px}.f-name{font-size:13px;font-weight:600;line-height:1.3}
.topic-item{background:var(--bg-card);border-radius:14px;padding:14px;margin-bottom:10px;display:flex;align-items:center;gap:12px;cursor:pointer;border:1px solid #1B2338}.topic-icon{font-size:20px}.topic-name{font-size:14px;font-weight:600}.topic-count{font-size:11px;color:var(--text-gray);margin-top:2px}
.back-btn{background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35);padding:8px 16px;border-radius:12px;font-size:13px;font-weight:700;cursor:pointer}
.test-topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px}.test-finish{background:var(--green);color:#fff;border:none;padding:8px 16px;border-radius:12px;font-weight:700}.test-progress-bar{height:4px;background:#1B2338;border-radius:4px;margin-bottom:18px;overflow:hidden}.test-progress-fill{height:100%;background:var(--gold);width:0%;transition:.3s}.test-question-meta{display:flex;justify-content:space-between;margin-bottom:14px;font-size:13px;color:var(--text-gray)}.test-question-text{font-size:17px;line-height:1.5;margin-bottom:20px}.opt-btn{display:flex;align-items:center;gap:14px;width:100%;background:#131A2A;border:1px solid #2A3448;border-radius:16px;padding:14px;margin-bottom:12px;cursor:pointer;text-align:left;color:#fff}.opt-btn.selected{border-color:var(--gold);background:#1E2A1E}.opt-letter{width:34px;height:34px;border-radius:10px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--text-gray)}.opt-btn.selected .opt-letter{background:var(--gold);color:#0B0F19}.test-nav-row{display:flex;gap:10px;margin-top:20px}.btn-nav{flex:1;padding:14px;border-radius:14px;border:none;font-weight:700;cursor:pointer}.btn-prev{background:#1B2338;color:#fff}.btn-next{background:var(--purple);color:#fff}
.test-intro{background:var(--bg-card);border-radius:20px;padding:24px;text-align:center}.lock-icon{font-size:26px;margin-bottom:16px}.test-intro h2{font-size:20px;margin-bottom:8px}.meta{color:var(--text-gray);font-size:13px;margin-bottom:16px}.info-box,.warn-box{border-radius:14px;padding:12px;font-size:13px;margin-bottom:12px}.info-box{color:var(--green);background:rgba(34,197,94,.12)}.warn-box{color:var(--gold);background:rgba(229,184,75,.12);margin-bottom:18px}.action-row{display:flex;gap:10px}.btn-outline,.btn-start{flex:1;padding:14px;border-radius:14px;font-weight:700;cursor:pointer}.btn-outline{background:transparent;border:1px solid #2A3448;color:#fff}.btn-start{background:var(--gold);color:#0B0F19;border:none}
.result-wrap{display:flex;flex-direction:column;align-items:center;padding:20px 0}.result-circle{position:relative;width:160px;height:160px;margin-bottom:18px}.result-circle svg{transform:rotate(-90deg)}.result-circle .bg{fill:none;stroke:#1B2338;stroke-width:12}.result-circle .fill{fill:none;stroke:var(--gold);stroke-width:12;stroke-linecap:round}.result-pct{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:34px;font-weight:800}.result-title{font-size:22px;margin-bottom:6px;text-align:center}.result-sub{color:var(--text-gray);font-size:14px;margin-bottom:20px;text-align:center}.result-stats{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;width:100%;margin-bottom:20px}.res-box{background:var(--bg-card);border-radius:14px;padding:14px;text-align:center}.res-box .num{font-size:22px;font-weight:800}.res-box .lbl{font-size:12px;color:var(--text-gray);margin-top:4px}.btn-retry{width:100%;background:var(--gold);color:#0B0F19;border:none;padding:15px;border-radius:16px;font-weight:700;cursor:pointer}
.attempt-item,.review-card{background:var(--bg-card);border-radius:16px;padding:16px;margin-bottom:12px;border:1px solid #1B2338}.attempt-top{display:flex;justify-content:space-between;margin-bottom:8px}.attempt-badge{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700}.attempt-badge.low{color:var(--red)}.attempt-badge.mid{color:var(--gold)}.attempt-badge.high{color:var(--green)}.attempt-name{font-size:15px;font-weight:700}.attempt-meta{color:var(--text-gray);font-size:12px;margin-top:4px}.review-tabs{display:flex;gap:10px;margin-bottom:16px}.review-tab{flex:1;padding:10px;border-radius:12px;background:var(--bg-card);color:var(--text-gray);border:none;font-weight:600}.review-tab.active{background:var(--purple);color:#fff}.review-q-num{display:flex;justify-content:space-between;margin-bottom:10px;font-size:13px;color:var(--text-gray)}.review-status{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700}.review-status.wrong{color:var(--red)}.review-status.correct{color:var(--green)}.review-q-text{font-size:15px;line-height:1.5;margin-bottom:14px}.review-opt{display:flex;align-items:center;gap:12px;padding:12px;border-radius:12px;border:1px solid #2A3448;margin-bottom:10px;font-size:14px}.review-opt.correct{border-color:var(--green);background:rgba(34,197,94,.12)}.review-opt.wrong{border-color:var(--red);background:rgba(239,68,68,.12)}.letter{width:28px;height:28px;border-radius:8px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700}.review-explain{background:#1B2338;border-radius:12px;padding:12px;font-size:13px;color:var(--text-gray);line-height:1.5;margin-top:10px}.review-explain b{color:var(--gold)}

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
#pdf-pages-wrap{
  display:flex;
  flex-direction:column;
  align-items:center;
  width:max-content;
  min-width:100%;
  padding:10px 0;
  margin:0 auto;
}
.pdf-canvas-el{
  display:block;
  margin:0 auto 12px;
  background:#fff;
  transform-origin:top left;
}
body.pdf-fullscreen{padding:0 !important;overflow:hidden;}
body.pdf-fullscreen .bottom-nav{transform:translateY(120%);opacity:0;pointer-events:none;}
body.pdf-fullscreen #pdf-topbar{position:absolute;top:0;left:0;right:0;z-index:20;padding:10px 14px;background:rgba(11,15,25,.85);transform:translateY(-120%);opacity:0;pointer-events:none;}
body.pdf-fullscreen #pdf-container{position:fixed;top:0;left:0;right:0;bottom:0;height:100vh !important;border-radius:0 !important;padding:0 !important;z-index:10;}
body.pdf-landscape #pdf-container{padding:0 !important;}
.zoom-info{position:fixed;bottom:20px;left:50%;transform:translateX(-50%);background:rgba(11,15,25,.85);color:var(--gold);padding:6px 14px;border-radius:12px;font-size:13px;z-index:30;display:none;}

/* KUNDUZGI / TUNGI REJIM TUGMALARI */
#pdf-topbar .topbar-right{display:flex;align-items:center;gap:6px;}
.mode-btn{
  background:var(--bg-card-light);
  color:var(--text-white);
  border:1px solid #2A3448;
  width:36px;height:36px;
  border-radius:10px;
  display:flex;align-items:center;justify-content:center;
  font-size:17px;
  cursor:pointer;
  transition:all .2s;
}
.mode-btn.active{
  background:var(--gold);
  color:#0B0F19;
  border-color:var(--gold);
}
body.pdf-night .pdf-canvas-el{
  filter: invert(1) hue-rotate(180deg) contrast(0.95);
  background:#111;
}
body.pdf-night #pdf-container{
  background:#000;
}
body.pdf-night #pdf-pages-wrap{
  background:#000;
}
body.pdf-night #pdf-topbar{
  background:#0B0F19;
}

/* ================= YANGI: BOSH SAHIFA (1-rasm) ================= */
.hero-home{
  position:relative;
  margin:-20px -18px 18px -18px;
  padding:22px 18px 20px;
  background:
    linear-gradient(180deg, rgba(11,15,25,.55) 0%, rgba(11,15,25,.92) 100%),
    url('https://images.unsplash.com/photo-1590527397926-3e2c5c1f1c7c?auto=format&fit=crop&w=900&q=60') center/cover no-repeat;
  border-bottom:1px solid #1B2338;
}
.hero-pill{
  display:inline-flex;align-items:center;gap:8px;
  background:rgba(20,26,40,.75);
  border:1px solid rgba(229,184,75,.35);
  color:var(--gold);
  font-size:11px;font-weight:600;
  padding:7px 12px;border-radius:999px;
  margin-bottom:14px;
}
.hero-welcome{color:var(--text-gray);font-size:14px;margin-bottom:4px}
.hero-name{font-size:30px;font-weight:800;letter-spacing:-.5px;display:flex;align-items:center;gap:10px}
.hero-name .rings{color:var(--gold);font-size:22px;font-weight:700}
.hero-course-title{font-size:20px;font-weight:700;margin:10px 0 14px;color:#fff}

.home-block-title{font-size:17px;font-weight:800;margin:18px 0 12px;color:#fff}
.course-card{
  background:linear-gradient(180deg,#131A2A 0%,#0E1320 100%);
  border:1px solid #1F2A3D;
  border-radius:22px;
  padding:16px;
  margin-bottom:18px;
}
.badge-soft{
  display:inline-block;
  background:rgba(229,184,75,.15);
  color:var(--gold);
  border:1px solid rgba(229,184,75,.25);
  font-size:11px;font-weight:600;
  padding:5px 10px;border-radius:999px;
  margin-bottom:10px;
}
.course-card h3{font-size:20px;font-weight:800;margin-bottom:14px;line-height:1.25}
.btn-continue-big{
  width:100%;
  background:var(--gold);
  color:#0B0F19;
  border:none;
  border-radius:16px;
  padding:15px;
  font-size:16px;font-weight:800;
  display:flex;align-items:center;justify-content:center;gap:10px;
  cursor:pointer;
  margin-bottom:16px;
}
.last-test-row{
  display:flex;align-items:center;gap:14px;
  border-top:1px solid #1F2A3D;
  padding-top:14px;
}
.ring{
  width:64px;height:64px;position:relative;flex-shrink:0;
}
.ring svg{transform:rotate(-90deg)}
.ring .bg{fill:none;stroke:#1B2338;stroke-width:7}
.ring .fill{fill:none;stroke:var(--gold);stroke-width:7;stroke-linecap:round}
.ring .txt{
  position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);
  font-size:13px;font-weight:800;color:#fff;
}
.last-test-info{flex:1;min-width:0}
.last-test-label{
  display:inline-block;
  background:rgba(229,184,75,.12);
  color:var(--gold);
  font-size:10px;font-weight:600;
  padding:4px 8px;border-radius:8px;
  margin-bottom:6px;
}
.last-test-title{font-size:14px;font-weight:700;line-height:1.35}
.btn-retry-small{
  background:rgba(229,184,75,.12);
  color:var(--gold);
  border:1px solid rgba(229,184,75,.3);
  border-radius:12px;
  padding:10px 12px;
  font-size:12px;font-weight:700;
  display:flex;align-items:center;gap:6px;
  white-space:nowrap;
  cursor:pointer;
}
.recommend-card{
  background:#131A2A;
  border:1px solid #1F2A3D;
  border-radius:18px;
  padding:14px;
  display:flex;align-items:center;gap:14px;
  margin-bottom:12px;
  cursor:pointer;
}
.recommend-card .ring{width:54px;height:54px}
.recommend-card .ring .txt{font-size:11px}
.recommend-info{flex:1;min-width:0}
.recommend-info h4{font-size:15px;font-weight:700;margin-bottom:3px}
.recommend-info p{font-size:12px;color:var(--text-gray)}
.pill-open{
  background:rgba(229,184,75,.12);
  color:var(--gold);
  border:1px solid rgba(229,184,75,.25);
  font-size:11px;font-weight:600;
  padding:6px 10px;border-radius:999px;
  white-space:nowrap;
}

/* ================= YANGI: PROFIL SAHIFASI (2-rasm) ================= */
.profile-top-card{
  background:linear-gradient(180deg,#1A2332 0%,#131A2A 100%);
  border:1px solid #1F2A3D;
  border-radius:24px;
  padding:26px 18px 22px;
  text-align:center;
  margin-bottom:18px;
}
.profile-avatar-ring{
  width:96px;height:96px;
  margin:0 auto 14px;
  border-radius:50%;
  border:3px solid var(--gold);
  background:#1B2338;
  display:flex;align-items:center;justify-content:center;
  font-size:42px;
}
.profile-top-name{
  font-size:22px;font-weight:800;
  display:flex;align-items:center;justify-content:center;gap:6px;
  margin-bottom:6px;
}
.profile-top-name small{
  font-size:11px;font-weight:700;color:var(--text-gray);
  vertical-align:super;
}
.profile-top-id{font-size:13px;color:var(--text-gray)}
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
  font-size:22px;
  flex-shrink:0;
}
.profile-menu-text h4{font-size:16px;font-weight:700;margin-bottom:3px}
.profile-menu-text p{font-size:12px;color:var(--text-gray)}
</style>
</head>
<body>

<!-- ================= BOSH SAHIFA (1-rasm) ================= -->
<div id="page-home" class="page active">
  <div class="hero-home">
    <div class="hero-pill">✨ TARIXON · Buyuk o‘tmish, yorqin kelajak <span>▸</span></div>
    <div class="hero-welcome">Xush kelibsiz,</div>
    <div class="hero-name"><span id="username">Foydalanuvchi</span> <span class="rings">🪙</span></div>
  </div>

  <div class="home-block-title">Faol kurs</div>
  <div class="course-card">
    <div class="badge-soft">So‘nggi qo‘llanma</div>
    <h3 id="home-last-guide">7-sinf O‘zbekiston tarixi 2022</h3>
    <button class="btn-continue-big" onclick="showPage('guides',document.querySelectorAll('.nav-item')[1])">Davom ettirish <span>→</span></button>
    <div class="last-test-row">
      <div class="ring">
        <svg width="64" height="64"><circle class="bg" cx="32" cy="32" r="25"/><circle class="fill" id="home-test-ring" cx="32" cy="32" r="25"/></svg>
        <div class="txt" id="home-test-pct">78%</div>
      </div>
      <div class="last-test-info">
        <div class="last-test-label">So‘nggi test</div>
        <div class="last-test-title" id="home-last-test">15-m. QADIMGI HINDISTONDAGI ILK SIVILIZATSIYA</div>
      </div>
      <button class="btn-retry-small" onclick="homeRetryTest()">↻ Qayta ishlash</button>
    </div>
  </div>

  <div class="home-block-title">Tavsiya etilgan mavzular</div>
  <div id="home-recommended"></div>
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
<div id="page-test-intro" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToTopics()">← Orqaga</button><div class="test-intro"><div class="lock-icon">🔒</div><h2 id="intro-title">Test nomi</h2><div class="meta" id="intro-meta">0 savol · Vaqtsiz</div><div class="info-box">🔓 Bu test barcha foydalanuvchilar uchun ochiq.</div><div class="warn-box" id="intro-warn" style="display:none">Qayta urinishlar mashq uchun.</div><div class="action-row"><button class="btn-outline" onclick="openResultsList()">⏱ Natijalarim</button><button class="btn-start" id="start-btn" onclick="startTopic()">▷ Boshlash</button></div></div></div>
<div id="page-test-run" class="page"><div class="test-topbar"><button class="back-btn" onclick="goBackToIntro()">← Orqaga</button><button class="test-finish" onclick="finishTest()">✓ Tugatish</button></div><div class="test-progress-bar"><div class="test-progress-fill" id="test-progress-fill"></div></div><div class="test-question-meta"><span id="test-progress"></span><span id="test-marked"></span></div><div class="test-question-text" id="test-question"></div><div id="test-options"></div><div class="test-nav-row"><button class="btn-nav btn-prev" onclick="prevQuestion()">‹ Oldingi</button><button class="btn-nav btn-next" onclick="nextQuestion()">Keyingi ›</button></div></div>
<div id="page-result" class="page"><div class="result-wrap"><div class="result-circle"><svg width="160" height="160"><circle class="bg" cx="80" cy="80" r="68"/><circle class="fill" id="result-fill" cx="80" cy="80" r="68"/></svg><div class="result-pct" id="result-pct">0%</div></div><div class="result-title" id="result-title"></div><div class="result-sub" id="result-sub"></div><div class="result-stats"><div class="res-box"><div class="num" style="color:var(--green)" id="res-correct">0</div><div class="lbl">To'g'ri</div></div><div class="res-box"><div class="num" style="color:var(--red)" id="res-wrong">0</div><div class="lbl">Xato</div></div><div class="res-box"><div class="num" id="res-unanswered">0</div><div class="lbl">Javobsiz</div></div></div><button class="btn-retry" onclick="retryTest()">↻ Qayta ishlash</button><button class="back-btn" style="margin-top:12px;width:100%" onclick="openReview()">📋 Xatolarni ko'rish</button><button class="back-btn" style="margin-top:12px;width:100%" onclick="goBackToTopics()">← Orqaga</button></div></div>
<div id="page-attempts" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToIntro()">← Orqaga</button><div class="section-title"><h2>Natijalarim</h2></div><div id="attempts-list"></div></div>
<div id="page-review" class="page"><button class="back-btn" style="margin-bottom:14px" onclick="goBackToResult()">← Orqaga</button><div class="section-title"><h2>Xatolar tahlili</h2></div><div class="review-tabs"><button class="review-tab active" id="tab-wrong" onclick="showReview('wrong')">Xato</button><button class="review-tab" id="tab-all" onclick="showReview('all')">Hammasi</button></div><div id="review-list"></div></div>

<!-- ================= PROFIL SAHIFASI (2-rasm) ================= -->
<div id="page-profile" class="page">
  <div class="profile-top-card">
    <div class="profile-avatar-ring">🏛️</div>
    <div class="profile-top-name"><small>™</small> <span id="profile-name">Foydalanuvchi</span></div>
    <div class="profile-top-id">ID: <span id="profile-id">0</span></div>
  </div>

  <div class="profile-menu-card">
    <div class="profile-menu-icon">⚙️</div>
    <div class="profile-menu-text">
      <h4>Akkaunt ma'lumotlari</h4>
      <p>Ism, telefon</p>
    </div>
  </div>

  <div class="profile-menu-card">
    <div class="profile-menu-icon">👑</div>
    <div class="profile-menu-text">
      <h4>Obuna</h4>
      <p>Tariflar va imkoniyatlar</p>
    </div>
  </div>

  <div class="profile-menu-card">
    <div class="profile-menu-icon">💬</div>
    <div class="profile-menu-text">
      <h4>Yordam</h4>
      <p>Savollaringizga javob oling</p>
    </div>
  </div>

  <div class="profile-menu-card">
    <div class="profile-menu-icon">🔗</div>
    <div class="profile-menu-text">
      <h4>Ilovani ulashish</h4>
      <p>Ilovani do'stlaringizga yuboring</p>
    </div>
  </div>
</div>

<div class="bottom-nav"><div class="nav-item active" onclick="showPage('home',this)"><div class="nav-icon">🏠</div><span>Bosh sahifa</span></div><div class="nav-item" onclick="showPage('guides',this)"><div class="nav-icon">📖</div><span>Qo'llanmalar</span></div><div class="nav-item" onclick="showPage('tests',this)"><div class="nav-icon">📝</div><span>Testlar</span></div><div class="nav-item" onclick="showPage('profile',this)"><div class="nav-icon">👤</div><span>Profil</span></div></div>

<script>
document.addEventListener('contextmenu', function(e) { e.preventDefault(); return false; });
document.addEventListener('copy', function(e) { e.preventDefault(); return false; });
document.addEventListener('cut', function(e) { e.preventDefault(); return false; });
document.addEventListener('selectstart', function(e) { e.preventDefault(); return false; });
document.addEventListener('dragstart', function(e) { e.preventDefault(); return false; });
document.addEventListener('gesturestart', function(e) { e.preventDefault(); });
document.addEventListener('dblclick', function(e) { e.preventDefault(); });

var pdfIsOpen = false;
var testIsOpen = false;
var activeTestBook = null;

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
    }
  }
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

var pills = document.querySelectorAll('.cat-pill');
for (var pi = 0; pi < pills.length; pi++) {
  pills[pi].onclick = function() {
    var all = document.querySelectorAll('.cat-pill');
    for (var k = 0; k < all.length; k++) all[k].classList.remove('active');
    this.classList.add('active');
  };
}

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
      div.onclick = function() {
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
var testsData = folderNames.map(function(n) { return { name: n, icon: '🏆' }; });

var testBooks = ''' + json.dumps(TEST_BOOKS, ensure_ascii=False) + r''';

var currentBook = null;
var currentTopicIndex = 0;
var currentIndex = 0;
var answers = [];
var attempts = {};
try { attempts = JSON.parse(localStorage.getItem('tarxon_attempts') || '{}'); } catch(e) { attempts = {}; }

// ===== SAVOL VA JAVOBLARNI ARALASHTIRISH =====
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
      var div = document.createElement('div');
      div.className = 'topic-item';
      var icon = document.createElement('span');
      icon.className = 'topic-icon';
      icon.textContent = '📝';
      var content = document.createElement('div');
      var title = document.createElement('div');
      title.className = 'topic-name';
      title.textContent = topic.title;
      var count = document.createElement('div');
      count.className = 'topic-count';
      count.textContent = topic.questions.length + ' savol';
      content.appendChild(title);
      content.appendChild(count);
      div.appendChild(icon);
      div.appendChild(content);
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
  document.getElementById('intro-warn').style.display = prev.length ? 'block' : 'none';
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
}

function nextQuestion() {
  if (currentIndex < currentQuestions.length - 1) { currentIndex++; showQuestion(); }
  else finishTest();
}
function prevQuestion() { if (currentIndex > 0) { currentIndex--; showQuestion(); } }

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
  showReview('wrong'); switchPage('review');
}
function openReviewAttempt(attempt) { reviewAnswers = attempt.answers; showReview('wrong'); switchPage('review'); }

function showReview(filter) {
  var tw = document.getElementById('tab-wrong'), ta = document.getElementById('tab-all');
  if (tw) tw.classList.toggle('active', filter === 'wrong');
  if (ta) ta.classList.toggle('active', filter === 'all');
  var qs = currentQuestions;
  var box = document.getElementById('review-list');
  box.innerHTML = '';
  var letters = ['A', 'B', 'C', 'D'];
  for (var qi = 0; qi < qs.length; qi++) {
    (function(q, idx) {
      var userAns = reviewAnswers ? reviewAnswers[idx] : null;
      var isCorrect = userAns === q.correct;
      if (filter === 'wrong' && isCorrect) return;
      var card = document.createElement('div');
      card.className = 'review-card';
      card.innerHTML = '<div class="review-q-num"><span>' + (idx + 1) + '-savol</span><span class="review-status ' + (isCorrect ? 'correct' : 'wrong') + '">' + (isCorrect ? '✓ To‘g‘ri' : '✕ Xato') + '</span></div><div class="review-q-text"></div>';
      card.querySelector('.review-q-text').textContent = q.q;
      for (var oi = 0; oi < q.options.length; oi++) {
        var cls = oi === q.correct ? 'correct' : (oi === userAns && !isCorrect ? 'wrong' : '');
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
  if (!box.innerHTML) box.innerHTML = '<div style="color:#8A94A6;text-align:center;padding:30px">Xatolar yo‘q!</div>';
}

// ================= BOSH SAHIFA DINAMIK QISMI =================
function updateHomeStats() {
  // Oxirgi qo'llanma
  try {
    var lastGuide = localStorage.getItem('tarxon_lastguide') || '';
    var lgEl = document.getElementById('home-last-guide');
    if (lgEl && lastGuide) lgEl.innerText = lastGuide;
  } catch(e) {}

  // Oxirgi test natijasi
  var lastKey = null, lastAttempt = null;
  try {
    for (var k in attempts) {
      if (attempts.hasOwnProperty(k) && attempts[k] && attempts[k].length) {
        var a = attempts[k][attempts[k].length - 1];
        if (!lastAttempt || a.date > lastAttempt.date) {
          lastAttempt = a; lastKey = k;
        }
      }
    }
  } catch(e) {}
  if (lastAttempt) {
    var pct = lastAttempt.pct || 0;
    var ring = document.getElementById('home-test-ring');
    var circ = 2 * Math.PI * 25;
    if (ring) {
      ring.style.strokeDasharray = circ;
      ring.style.strokeDashoffset = circ * (1 - pct / 100);
      ring.style.stroke = pct >= 70 ? '#22C55E' : pct >= 40 ? '#E5B84B' : '#EF4444';
    }
    var pctEl = document.getElementById('home-test-pct');
    if (pctEl) pctEl.innerText = pct + '%';
    var titleEl = document.getElementById('home-last-test');
    if (titleEl) {
      var parts = (lastKey || '').split('_');
      var bName = parts[0];
      var tIdx = parseInt(parts[1], 10);
      var tb = testBooks[bName];
      if (tb && tb[tIdx]) titleEl.innerText = tb[tIdx].title;
    }
  }

  // Tavsiya etilgan mavzular
  var recBox = document.getElementById('home-recommended');
  if (!recBox) return;
  recBox.innerHTML = '';
  var count = 0;
  for (var bk in testBooks) {
    if (!testBooks.hasOwnProperty(bk)) continue;
    var topics = testBooks[bk] || [];
    for (var ti = 0; ti < topics.length && count < 3; ti++) {
      (function(bName, tIdx, topic) {
        var key = bName + '_' + tIdx;
        var list = attempts[key] || [];
        var pct = list.length ? list[list.length - 1].pct : 0;
        var circ = 2 * Math.PI * 21;
        var color = pct >= 70 ? '#22C55E' : pct >= 40 ? '#E5B84B' : '#EF4444';
        var card = document.createElement('div');
        card.className = 'recommend-card';
        card.innerHTML =
          '<div class="ring" style="width:54px;height:54px">' +
            '<svg width="54" height="54"><circle class="bg" cx="27" cy="27" r="21"/>' +
            '<circle class="fill" cx="27" cy="27" r="21" style="stroke:' + color + ';stroke-dasharray:' + circ + ';stroke-dashoffset:' + (circ * (1 - pct / 100)) + '"/></svg>' +
            '<div class="txt">' + pct + '%</div>' +
          '</div>' +
          '<div class="recommend-info">' +
            '<h4>' + (topic.title || 'Mavzu') + '</h4>' +
            '<p>Jami: ' + topic.questions.length + ' ta test</p>' +
          '</div>' +
          '<div class="pill-open">Ochish</div>';
        card.onclick = function() {
          currentBook = bName;
          openIntro(tIdx);
        };
        recBox.appendChild(card);
        count++;
      })(bk, ti, topics[ti]);
    }
    if (count >= 3) break;
  }
  if (!count) {
    recBox.innerHTML = '<div style="color:#8A94A6;text-align:center;padding:20px">Hozircha mavzular yo‘q</div>';
  }
}

function homeRetryTest() {
  // Eng oxirgi testni qayta boshlash
  var lastKey = null, lastAttempt = null;
  for (var k in attempts) {
    if (attempts.hasOwnProperty(k) && attempts[k] && attempts[k].length) {
      var a = attempts[k][attempts[k].length - 1];
      if (!lastAttempt || a.date > lastAttempt.date) { lastAttempt = a; lastKey = k; }
    }
  }
  if (!lastKey) { showPage('tests', document.querySelectorAll('.nav-item')[2]); return; }
  var parts = lastKey.split('_');
  currentBook = parts[0];
  currentTopicIndex = parseInt(parts[1], 10);
  startTopic();
}

renderFolders('guides-grid', guidesData, false);
renderFolders('tests-grid', testsData, true);
loadPdfMode();
updateHomeStats();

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

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_page)
    app.router.add_get("/health", handle_health)
    app.router.add_get("/pdf/{filename}", handle_pdf)
    app.router.add_post("/save-page", handle_save_page)
    app.router.add_get("/get-page", handle_get_page)
    app.router.add_post("/save-book", handle_save_book)
    app.router.add_get("/get-book", handle_get_book)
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
