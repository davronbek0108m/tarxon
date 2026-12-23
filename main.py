import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, types
from aiogram.types import WebAppInfo, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
import asyncio
from aiohttp import web

BOT_TOKEN = os.environ.get("BOT_TOKEN", "9054114774:AAEMoWobSa0TxKWrxyMQxXm-Iwhsp7GHN30")
WEBAPP_URL = os.environ.get("WEBAPP_URL", "https://tarxon.onrender.com")

HTML_PAGE = """
<!DOCTYPE html>
<html lang="uz">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<title>TARIXON</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<style>
:root{--bg-dark:#0B0F19;--bg-card:#131A2A;--bg-card-light:#1B2338;--gold:#E5B84B;--text-white:#fff;--text-gray:#8A94A6;--history-gradient:linear-gradient(135deg,#1A2332 0%,#2A3448 100%);--green:#22C55E;--red:#EF4444;--purple:#6366F1;}
*{margin:0;padding:0;box-sizing:border-box;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;-webkit-tap-highlight-color:transparent;}
body{background:var(--bg-dark);color:var(--text-white);padding:20px 18px 100px 18px;min-height:100vh;}
.page{display:none;animation:fadeIn .25s ease-in-out;}
.page.active{display:block;}
@keyframes fadeIn{from{opacity:0;transform:translateY(6px);}to{opacity:1;transform:translateY(0);}}
.header{display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:25px;}
.header-left .brand{color:var(--gold);font-size:13px;font-weight:600;margin-bottom:8px;}
.header-left h1{font-size:26px;font-weight:700;line-height:1.2;}
.avatar{width:50px;height:50px;border-radius:50%;border:2px solid var(--gold);background:#1B2338;display:flex;align-items:center;justify-content:center;font-size:22px;}
.section-title{display:flex;justify-content:space-between;align-items:center;margin-bottom:15px;}
.section-title h2{font-size:20px;font-weight:700;}
.section-title span{color:var(--gold);font-size:14px;font-weight:500;}
.active-course-card{background:var(--history-gradient);border-radius:24px;padding:20px;margin-bottom:25px;position:relative;overflow:hidden;border:1px solid rgba(229,184,75,.15);}
.badge-top{position:absolute;top:15px;left:15px;background:rgba(0,0,0,.55);color:var(--gold);padding:6px 12px;border-radius:10px;font-size:12px;font-weight:600;z-index:2;}
.history-visual{height:150px;display:flex;align-items:center;justify-content:center;margin-bottom:8px;}
.history-visual svg{width:220px;height:140px;filter:drop-shadow(0 0 20px rgba(229,184,75,.35));}
.course-info-row{display:flex;justify-content:space-between;align-items:flex-end;}
.course-info h3{font-size:20px;font-weight:700;margin-bottom:4px;}
.course-info p{color:var(--text-gray);font-size:13px;margin-bottom:10px;}
.next-lesson{color:var(--text-gray);font-size:12px;line-height:1.4;}
.progress-circle{position:relative;width:60px;height:60px;margin-right:12px;}
.progress-circle svg{transform:rotate(-90deg);}
.progress-circle .bg{fill:none;stroke:#1B2A40;stroke-width:6;}
.progress-circle .fill{fill:none;stroke:var(--gold);stroke-width:6;stroke-linecap:round;stroke-dasharray:150;stroke-dashoffset:75;}
.progress-text{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:12px;font-weight:700;}
.btn-continue{background:var(--gold);color:#0B0F19;border:none;padding:12px 20px;border-radius:14px;font-size:14px;font-weight:700;display:flex;align-items:center;gap:8px;cursor:pointer;margin-top:10px;}
.categories{display:flex;gap:10px;overflow-x:auto;padding-bottom:5px;margin-bottom:25px;scrollbar-width:none;}
.categories::-webkit-scrollbar{display:none;}
.cat-pill{padding:10px 20px;border-radius:20px;background:var(--bg-card);color:var(--text-gray);font-size:14px;font-weight:500;white-space:nowrap;cursor:pointer;}
.cat-pill.active{background:var(--gold);color:#0B0F19;font-weight:700;}
.recommended-scroll{display:flex;gap:15px;overflow-x:auto;padding-bottom:10px;scrollbar-width:none;}
.recommended-scroll::-webkit-scrollbar{display:none;}
.rec-card{min-width:200px;height:150px;border-radius:20px;background:var(--history-gradient);position:relative;overflow:hidden;padding:15px;display:flex;flex-direction:column;justify-content:space-between;cursor:pointer;border:1px solid rgba(229,184,75,.12);}
.rec-card .badge-open{align-self:flex-end;background:rgba(0,0,0,.55);color:var(--gold);font-size:11px;padding:4px 10px;border-radius:8px;font-weight:600;}
.rec-card .icon-big{position:absolute;bottom:-5px;left:50%;transform:translateX(-50%);font-size:75px;opacity:.9;}
.rec-card .rec-title{font-size:13px;font-weight:600;z-index:1;}
.list-item{background:var(--bg-card);border-radius:18px;padding:16px;margin-bottom:12px;display:flex;align-items:center;gap:15px;cursor:pointer;transition:.2s;}
.list-item:active{border-color:var(--gold);transform:scale(.99);}
.list-icon{width:46px;height:46px;background:var(--bg-card-light);border-radius:12px;display:flex;align-items:center;justify-content:center;font-size:22px;color:var(--gold);flex-shrink:0;}
.list-text h4{font-size:15px;font-weight:600;margin-bottom:3px;}
.list-text p{font-size:12px;color:var(--text-gray);}
.profile-hero{background:var(--history-gradient);border-radius:24px;padding:25px;text-align:center;margin-bottom:20px;border:1px solid rgba(229,184,75,.15);}
.profile-hero .avatar-big{width:80px;height:80px;border-radius:50%;background:var(--bg-card-light);margin:0 auto 12px auto;display:flex;align-items:center;justify-content:center;font-size:36px;border:3px solid var(--gold);}
.profile-hero h3{font-size:20px;}
.profile-hero p{color:var(--text-gray);font-size:13px;margin-top:4px;}
.stats-grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;margin-bottom:20px;}
.stat-box{background:var(--bg-card);border-radius:16px;padding:14px 10px;text-align:center;}
.stat-box .num{color:var(--gold);font-size:20px;font-weight:800;}
.stat-box .lbl{color:var(--text-gray);font-size:11px;margin-top:4px;}
.bottom-nav{position:fixed;bottom:0;left:0;right:0;background:#0E1320;display:flex;justify-content:space-around;padding:8px 6px 18px 6px;border-top:1px solid #1B2338;z-index:100;}
.nav-item{display:flex;flex-direction:column;align-items:center;gap:4px;color:var(--text-gray);font-size:10px;cursor:pointer;padding:6px 12px;border-radius:12px;transition:.2s;flex:1;}
.nav-item.active{color:var(--gold);background:#1B2338;}
.nav-icon{font-size:20px;}

.folder-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:15px;}
.folder-card{background:#102A1A;border:1px solid #1F4A2D;border-radius:12px;padding:14px 12px;color:#D6F5DF;display:flex;flex-direction:row;align-items:center;gap:8px;cursor:pointer;transition:.2s;}
.folder-card:active{transform:scale(.98);border-color:var(--gold);}
.folder-card .f-icon{font-size:20px;flex-shrink:0;}
.folder-card .f-name{font-size:13px;font-weight:600;line-height:1.3;}

.topic-item{background:var(--bg-card);border-radius:14px;padding:14px;margin-bottom:10px;display:flex;align-items:center;gap:12px;cursor:pointer;border:1px solid #1B2338;}
.topic-item:active{transform:scale(.99);border-color:var(--gold);}
.topic-icon{font-size:20px;flex-shrink:0;}
.topic-name{font-size:14px;font-weight:600;color:#fff;}
.topic-count{font-size:11px;color:var(--text-gray);margin-top:2px;}
.back-btn{background:rgba(239,68,68,.15);color:#EF4444;border:1px solid rgba(239,68,68,.35);padding:8px 16px;border-radius:12px;font-size:13px;font-weight:700;cursor:pointer;transition:.2s;}
.back-btn:active{transform:scale(.96);background:rgba(239,68,68,.25);}

.test-topbar{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;}
.test-badge{background:#1B2338;color:var(--text-gray);padding:6px 12px;border-radius:10px;font-size:12px;font-weight:600;}
.test-finish{background:var(--green);color:#fff;border:none;padding:8px 16px;border-radius:12px;font-size:13px;font-weight:700;cursor:pointer;}
.test-progress-bar{height:4px;background:#1B2338;border-radius:4px;margin-bottom:18px;overflow:hidden;}
.test-progress-fill{height:100%;background:var(--gold);width:0%;transition:.3s;}
.test-question-meta{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;font-size:13px;color:var(--text-gray);}
.test-question-text{font-size:17px;line-height:1.5;font-weight:500;margin-bottom:20px;}
.opt-btn{display:flex;align-items:center;gap:14px;width:100%;background:#131A2A;border:1px solid #2A3448;border-radius:16px;padding:14px;margin-bottom:12px;cursor:pointer;transition:.2s;text-align:left;color:#fff;}
.opt-btn:active{transform:scale(.99);}
.opt-btn.selected{border-color:var(--gold);background:#1E2A1E;}
.opt-letter{width:34px;height:34px;border-radius:10px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700;color:var(--text-gray);flex-shrink:0;}
.opt-btn.selected .opt-letter{background:var(--gold);color:#0B0F19;}
.test-nav-row{display:flex;gap:10px;margin-top:20px;}
.btn-nav{flex:1;padding:14px;border-radius:14px;border:none;font-size:14px;font-weight:700;cursor:pointer;}
.btn-prev{background:#1B2338;color:#fff;}
.btn-next{background:var(--purple);color:#fff;}

.test-intro{background:var(--bg-card);border-radius:20px;padding:24px;text-align:center;}
.test-intro .lock-icon{width:56px;height:56px;border-radius:16px;background:rgba(34,197,94,.15);display:flex;align-items:center;justify-content:center;font-size:26px;margin:0 auto 16px auto;}
.test-intro h2{font-size:20px;font-weight:700;margin-bottom:8px;}
.test-intro .meta{color:var(--text-gray);font-size:13px;margin-bottom:16px;}
.test-intro .info-box{background:rgba(34,197,94,.12);border:1px solid rgba(34,197,94,.3);color:var(--green);border-radius:14px;padding:12px;font-size:13px;margin-bottom:12px;}
.test-intro .warn-box{background:rgba(229,184,75,.12);border:1px solid rgba(229,184,75,.3);color:var(--gold);border-radius:14px;padding:12px;font-size:13px;margin-bottom:18px;}
.test-intro .action-row{display:flex;gap:10px;}
.btn-outline{flex:1;background:transparent;border:1px solid #2A3448;color:#fff;padding:14px;border-radius:14px;font-size:14px;font-weight:700;cursor:pointer;}
.btn-start{flex:1;background:var(--gold);color:#0B0F19;border:none;padding:14px;border-radius:14px;font-size:14px;font-weight:700;cursor:pointer;}

.result-wrap{display:flex;flex-direction:column;align-items:center;padding:20px 0;}
.result-circle{position:relative;width:160px;height:160px;margin-bottom:18px;}
.result-circle svg{transform:rotate(-90deg);}
.result-circle .bg{fill:none;stroke:#1B2338;stroke-width:12;}
.result-circle .fill{fill:none;stroke:var(--gold);stroke-width:12;stroke-linecap:round;transition:.5s;}
.result-pct{position:absolute;top:50%;left:50%;transform:translate(-50%,-50%);font-size:34px;font-weight:800;}
.result-title{font-size:22px;font-weight:700;margin-bottom:6px;text-align:center;}
.result-sub{color:var(--text-gray);font-size:14px;margin-bottom:20px;text-align:center;}
.result-stats{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px;width:100%;margin-bottom:20px;}
.res-box{background:var(--bg-card);border-radius:14px;padding:14px;text-align:center;}
.res-box .num{font-size:22px;font-weight:800;}
.res-box .lbl{font-size:12px;color:var(--text-gray);margin-top:4px;}
.btn-retry{width:100%;background:var(--gold);color:#0B0F19;border:none;padding:15px;border-radius:16px;font-size:15px;font-weight:700;cursor:pointer;display:flex;align-items:center;justify-content:center;gap:8px;}

.attempt-item{background:var(--bg-card);border-radius:16px;padding:16px;margin-bottom:12px;border:1px solid #1B2338;cursor:pointer;}
.attempt-item:active{border-color:var(--gold);}
.attempt-top{display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;}
.attempt-badge{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700;}
.attempt-badge.low{background:rgba(239,68,68,.15);color:var(--red);}
.attempt-badge.mid{background:rgba(229,184,75,.15);color:var(--gold);}
.attempt-badge.high{background:rgba(34,197,94,.15);color:var(--green);}
.attempt-name{font-size:15px;font-weight:700;}
.attempt-meta{color:var(--text-gray);font-size:12px;margin-top:4px;}

.review-tabs{display:flex;gap:10px;margin-bottom:16px;}
.review-tab{flex:1;padding:10px;border-radius:12px;background:var(--bg-card);color:var(--text-gray);border:none;font-size:13px;font-weight:600;cursor:pointer;}
.review-tab.active{background:var(--purple);color:#fff;}
.review-card{background:var(--bg-card);border-radius:18px;padding:18px;margin-bottom:14px;border:1px solid #1B2338;}
.review-q-num{display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;font-size:13px;color:var(--text-gray);}
.review-status{padding:4px 10px;border-radius:8px;font-size:12px;font-weight:700;}
.review-status.wrong{background:rgba(239,68,68,.15);color:var(--red);}
.review-status.correct{background:rgba(34,197,94,.15);color:var(--green);}
.review-q-text{font-size:15px;line-height:1.5;margin-bottom:14px;font-weight:500;}
.review-opt{display:flex;align-items:center;gap:12px;padding:12px;border-radius:12px;border:1px solid #2A3448;margin-bottom:10px;font-size:14px;}
.review-opt.correct{border-color:var(--green);background:rgba(34,197,94,.12);}
.review-opt.wrong{border-color:var(--red);background:rgba(239,68,68,.12);}
.review-opt .letter{width:28px;height:28px;border-radius:8px;background:#1B2338;display:flex;align-items:center;justify-content:center;font-weight:700;font-size:12px;flex-shrink:0;}
.review-opt.correct .letter{background:var(--green);color:#fff;}
.review-opt.wrong .letter{background:var(--red);color:#fff;}
.review-explain{background:#1B2338;border-radius:12px;padding:12px;font-size:13px;color:var(--text-gray);line-height:1.5;margin-top:10px;}
.review-explain b{color:var(--gold);}
</style>
</head>
<body>

<div id="page-home" class="page active">
  <div class="header">
    <div class="header-left">
      <div class="brand">TARIXON · Tarix sari ishonchli qadam!</div>
      <h1>Xush kelibsiz,<br><span id="username">Sardorbek</span></h1>
    </div>
    <div class="avatar">🏛️</div>
  </div>
  <div class="section-title"><h2>Faol kurs</h2><span>4 / 8 mavzu</span></div>
  <div class="active-course-card">
    <div class="badge-top">Tarix · Bepul</div>
    <div class="history-visual">
      <svg viewBox="0 0 220 140" fill="none" xmlns="http://www.w3.org/2000/svg">
        <circle cx="110" cy="70" r="60" stroke="#E5B84B" stroke-opacity="0.15" stroke-width="1.5"/>
        <circle cx="110" cy="70" r="45" stroke="#E5B84B" stroke-opacity="0.25" stroke-width="1"/>
        <rect x="85" y="110" width="50" height="14" rx="3" fill="#C08457"/>
        <rect x="90" y="102" width="40" height="10" rx="2" fill="#E5B84B"/>
        <rect x="98" y="50" width="24" height="54" rx="3" fill="#E5B84B"/>
        <rect x="102" y="55" width="6" height="44" fill="#0B0F19" opacity="0.25"/>
        <rect x="112" y="55" width="6" height="44" fill="#0B0F19" opacity="0.25"/>
        <path d="M98 50 Q110 18 122 50 Z" fill="#E5B84B"/>
        <circle cx="110" cy="22" r="5" fill="#F5D061"/>
        <rect x="72" y="80" width="12" height="32" rx="2" fill="#C08457" opacity="0.8"/>
        <path d="M72 80 Q78 62 84 80 Z" fill="#C08457" opacity="0.8"/>
        <rect x="136" y="80" width="12" height="32" rx="2" fill="#C08457" opacity="0.8"/>
        <path d="M136 80 Q142 62 148 80 Z" fill="#C08457" opacity="0.8"/>
        <path d="M145 95 L165 90 L165 110 L145 115 Z" fill="#E5B84B" opacity="0.7"/>
        <path d="M165 90 L185 95 L185 115 L165 110 Z" fill="#C08457" opacity="0.7"/>
      </svg>
    </div>
    <div class="course-info-row">
      <div class="course-info">
        <h3>O'zbekiston tarixi</h3>
        <p>Qadimgi davrdan hozirgacha · 8 mavzu</p>
        <div class="next-lesson">Keyingi: 5-mavzu ·<br>Amir Temur davri</div>
      </div>
      <div class="progress-circle">
        <svg width="60" height="60"><circle class="bg" cx="30" cy="30" r="24"/><circle class="fill" cx="30" cy="30" r="24"/></svg>
        <div class="progress-text">50%</div>
      </div>
    </div>
    <button class="btn-continue" onclick="alert('Tarix kursi davom ettirilmoqda...')">Davom ettirish ›</button>
  </div>
  <h2 style="font-size:20px;margin-bottom:12px;">Davrlar</h2>
  <div class="categories">
    <div class="cat-pill active">Barchasi</div>
    <div class="cat-pill">Qadimgi tarix</div>
    <div class="cat-pill">O'rta asrlar</div>
    <div class="cat-pill">Yangi davr</div>
    <div class="cat-pill">Mustaqillik</div>
    <div class="cat-pill">Jahon tarixi</div>
  </div>
  <div class="section-title"><h2>Tavsiya etilgan mavzular</h2><span>Barchasi</span></div>
  <div class="recommended-scroll">
    <div class="rec-card"><div class="badge-open">Ochilgan</div><div class="rec-title">Buyuk Ipak yo'li</div><div class="icon-big">🗺️</div></div>
    <div class="rec-card"><div class="badge-open">Ochilgan</div><div class="rec-title">Somoniylar davri</div><div class="icon-big">📜</div></div>
    <div class="rec-card"><div class="badge-open">Yangi</div><div class="rec-title">Temuriylar saltanati</div><div class="icon-big">🏯</div></div>
  </div>
</div>

<div id="page-guides" class="page">
  <div class="section-title" style="margin-top:5px;"><h2>Qo'llanmalar</h2></div>
  <div class="folder-grid" id="guides-grid"></div>
</div>

<div id="page-tests" class="page">
  <div class="section-title" style="margin-top:5px;"><h2>Testlar</h2></div>
  <div class="folder-grid" id="tests-grid"></div>
</div>

<div id="page-topics" class="page">
  <div style="display:flex;align-items:center;margin-bottom:14px;">
    <button class="back-btn" onclick="goBackToTests()">← Orqaga</button>
  </div>
  <div class="section-title" style="margin-top:5px;">
    <h2 id="topics-title">Mavzular</h2>
    <span id="topics-count"></span>
  </div>
  <div id="topics-list"></div>
</div>

<div id="page-test-intro" class="page">
  <button class="back-btn" style="margin-bottom:14px;" onclick="goBackToTopics()">← Orqaga</button>
  <div class="test-intro">
    <div class="lock-icon">🔒</div>
    <h2 id="intro-title">Test nomi</h2>
    <div class="meta" id="intro-meta">📋 0 savol · ⏱ Vaqtsiz</div>
    <div class="info-box">🔓 Bu test barcha foydalanuvchilar uchun ochiq.</div>
    <div class="warn-box" id="intro-warn" style="display:none;">Siz bu testni avval ishlagansiz. Qayta urinishlar mashq uchun — reytingga ta'sir qilmaydi.</div>
    <div class="action-row">
      <button class="btn-outline" onclick="openResultsList()">⏱ Natijalarim</button>
      <button class="btn-start" id="start-btn" onclick="startTopic()">▷ Boshlash</button>
    </div>
  </div>
</div>

<div id="page-test-run" class="page">
  <div class="test-topbar">
    <button class="back-btn" onclick="goBackToIntro()">← Orqaga</button>
    <button class="test-finish" onclick="finishTest()">✓ Tugatish</button>
  </div>
  <div class="test-progress-bar"><div class="test-progress-fill" id="test-progress-fill"></div></div>
  <div class="test-question-meta">
    <span id="test-progress">Savol 1 / 3</span>
    <span id="test-marked">0/3 belgilandi</span>
  </div>
  <div class="test-question-text" id="test-question"></div>
  <div id="test-options"></div>
  <div class="test-nav-row">
    <button class="btn-nav btn-prev" onclick="prevQuestion()">‹ Oldingi</button>
    <button class="btn-nav btn-next" onclick="nextQuestion()">Keyingi ›</button>
  </div>
</div>

<div id="page-result" class="page">
  <div class="result-wrap">
    <div class="result-circle">
      <svg width="160" height="160"><circle class="bg" cx="80" cy="80" r="68"/><circle class="fill" id="result-fill" cx="80" cy="80" r="68"/></svg>
      <div class="result-pct" id="result-pct">0%</div>
    </div>
    <div class="result-title" id="result-title">Yana mashq qilish kerak 💪</div>
    <div class="result-sub" id="result-sub">Test nomi</div>
    <div class="result-stats">
      <div class="res-box"><div class="num" style="color:var(--green);" id="res-correct">0</div><div class="lbl">To'g'ri</div></div>
      <div class="res-box"><div class="num" style="color:var(--red);" id="res-wrong">0</div><div class="lbl">Xato</div></div>
      <div class="res-box"><div class="num" style="color:var(--text-gray);" id="res-unanswered">0</div><div class="lbl">Javobsiz</div></div>
    </div>
    <button class="btn-retry" onclick="retryTest()">↻ Qayta ishlash</button>
    <button class="back-btn" style="margin-top:12px;width:100%;" onclick="openReview()">📋 Xatolarni ko'rish</button>
    <button class="back-btn" style="margin-top:12px;width:100%;" onclick="goBackToTopics()">← Orqaga</button>
  </div>
</div>

<div id="page-attempts" class="page">
  <button class="back-btn" style="margin-bottom:14px;" onclick="goBackToIntro()">← Orqaga</button>
  <div class="section-title"><h2>Natijalarim</h2></div>
  <div id="attempts-list"></div>
</div>

<div id="page-review" class="page">
  <button class="back-btn" style="margin-bottom:14px;" onclick="goBackToResult()">← Orqaga</button>
  <div class="section-title"><h2>Xatolar tahlili</h2></div>
  <div class="review-tabs">
    <button class="review-tab active" id="tab-wrong" onclick="showReview('wrong')">Xato</button>
    <button class="review-tab" id="tab-all" onclick="showReview('all')">Hammasi</button>
  </div>
  <div id="review-list"></div>
</div>

<div id="page-profile" class="page">
  <div class="profile-hero"><div class="avatar-big">🏛️</div><h3 id="profile-name">Sardorbek</h3><p>ID: <span id="profile-id">0</span></p></div>
  <div class="stats-grid">
    <div class="stat-box"><div class="num">4</div><div class="lbl">O'rganilgan mavzu</div></div>
    <div class="stat-box"><div class="num">230</div><div class="lbl">Jami ball</div></div>
    <div class="stat-box"><div class="num">3</div><div class="lbl">Topshirilgan test</div></div>
  </div>
  <div class="list-item"><div class="list-icon">⚙️</div><div class="list-text"><h4>Akkaunt ma'lumotlari</h4><p>Ism, telefon, tilni o'zgartirish</p></div></div>
  <div class="list-item"><div class="list-icon">🔗</div><div class="list-text"><h4>Ilovani ulashish</h4><p>Do'stlaringizga tavsiya qiling</p></div></div>
  <div class="list-item"><div class="list-icon">💬</div><div class="list-text"><h4>Yordam va qo'llab-quvvatlash</h4><p>Savollaringizga javob oling</p></div></div>
</div>

<div class="bottom-nav">
  <div class="nav-item active" onclick="showPage('home')"><div class="nav-icon">🏠</div><span>Bosh sahifa</span></div>
  <div class="nav-item" onclick="showPage('guides')"><div class="nav-icon">📖</div><span>Qo'llanmalar</span></div>
  <div class="nav-item" onclick="showPage('tests')"><div class="nav-icon">📝</div><span>Testlar</span></div>
  <div class="nav-item" onclick="showPage('profile')"><div class="nav-icon">👤</div><span>Profil</span></div>
</div>

<script>
function showPage(pg) {
  var pages = document.querySelectorAll('.page');
  for (var i = 0; i < pages.length; i++) { pages[i].classList.remove('active'); }
  var target = document.getElementById('page-' + pg);
  if (target) target.classList.add('active');
  var navs = document.querySelectorAll('.nav-item');
  for (var j = 0; j < navs.length; j++) { navs[j].classList.remove('active'); }
  if (event && event.currentTarget) event.currentTarget.classList.add('active');
  window.scrollTo(0, 0);
}

try {
  if (window.Telegram && window.Telegram.WebApp) {
    var tg = window.Telegram.WebApp;
    tg.expand();
    if (tg.setHeaderColor) tg.setHeaderColor('#0B0F19');
    if (tg.setBackgroundColor) tg.setBackgroundColor('#0B0F19');
  }
} catch (e) {}

var params = new URLSearchParams(window.location.search);
var un = params.get('name');
if (!un) {
  try { un = window.Telegram.WebApp.initDataUnsafe.user.first_name; } catch (e) {}
}
if (!un) un = 'Sardorbek';
var ui = params.get('id');
if (!ui) {
  try { ui = window.Telegram.WebApp.initDataUnsafe.user.id; } catch (e) {}
}
if (!ui) ui = '0';

var unEl = document.getElementById('username');
if (unEl) unEl.innerText = un;
var pnEl = document.getElementById('profile-name');
if (pnEl) pnEl.innerText = un;
var pidEl = document.getElementById('profile-id');
if (pidEl) pidEl.innerText = ui;

var pills = document.querySelectorAll('.cat-pill');
for (var i = 0; i < pills.length; i++) {
  pills[i].onclick = function() {
    var all = document.querySelectorAll('.cat-pill');
    for (var k = 0; k < all.length; k++) all[k].classList.remove('active');
    this.classList.add('active');
  };
}

var folderNames = [
  "6-Qadimgi dunyo tarixi 2022",
  "7-Jahon tarixi 2022",
  "7-O'zbekiston tarixi 2022",
  "8-Jahon tarixi 2024",
  "8-O'zbekiston tarixi 2023",
  "9-Jahon tarixi 2024",
  "9-O'zbekiston tarixi 2024",
  "10-Jahon tarixi 2022",
  "10-O'zbekiston tarixi 2022",
  "11-Jahon tarixi 2025",
  "11-O'zbekiston tarixi 2025"
];

function renderFolders(containerId, data, isTest) {
  var grid = document.getElementById(containerId);
  if (!grid) return;
  grid.innerHTML = '';
  for (var i = 0; i < data.length; i++) {
    (function(item) {
      var div = document.createElement('div');
      div.className = 'folder-card';
      div.innerHTML = '<span class="f-icon">' + item.icon + '</span><span class="f-name">' + item.name + '</span>';
      div.onclick = function() {
        if (isTest) openBook(item.name);
        else alert(item.name + ' ochildi');
      };
      grid.appendChild(div);
    })(data[i]);
  }
}

var guidesData = [];
var testsData = [];
for (var g = 0; g < folderNames.length; g++) {
  guidesData.push({ name: folderNames[g], icon: "📜" });
  testsData.push({ name: folderNames[g], icon: "🏆" });
}

var testBooks = {
  "6-Qadimgi dunyo tarixi 2022": [
    {
      title: "1-mavzu: Ibtidoiy jamoa tuzumi",
      questions: [
        { q: "Ibtidoiy jamoa tuzumi qachon boshlangan?", options: ["Mil. avv. 2 mln yil", "Mil. avv. 100 ming yil", "Mil. avv. 10 ming yil", "Milodiy 100-yil"], correct: 0, explain: "Ibtidoiy jamoa tuzumi taxminan mil. avv. 2 million yil avval boshlangan." },
        { q: "Ibtidoiy odamlar qanday yashagan?", options: ["Alohida", "Jamoa bo'lib", "Shaharlarda", "Qal'alarda"], correct: 1, explain: "Ibtidoiy odamlar oziq-ovqat izlab birgalikda, jamoa bo'lib yashagan." }
      ]
    },
    {
      title: "2-mavzu: Qadimgi Misr",
      questions: [
        { q: "Qadimgi Misr qaysi daryo bo'yida shakllangan?", options: ["Nil", "Tigr", "Frot", "Amudaryo"], correct: 0, explain: "Qadimgi Misr sivilizatsiyasi Nil daryosi bo'yida shakllangan." },
        { q: "Misrda birinchi faraon kim bo'lgan?", options: ["Tutmos", "Narmer", "Ramzes", "Xeops"], correct: 1, explain: "Misrning birinchi faraoni Narmer hisoblanadi." }
      ]
    }
  ],
  "7-Jahon tarixi 2022": [
    {
      title: "1-mavzu: O'rta asrlar boshlanishi",
      questions: [
        { q: "O'rta asrlar qaysi davrni qamrab oladi?", options: ["V–XV asrlar", "III–VII asrlar", "XV–XVIII asrlar", "I–V asrlar"], correct: 0, explain: "O'rta asrlar V asrdan XV asrgacha bo'lgan davrni qamrab oladi." }
      ]
    }
  ]
};

var currentBook = null;
var currentTopicIndex = 0;
var currentIndex = 0;
var answers = [];
var attempts = {};

function openBook(bookName) {
  currentBook = bookName;
  var topics = testBooks[bookName] || [];
  document.getElementById('topics-title').innerText = bookName;
  document.getElementById('topics-count').innerText = topics.length + " mavzu";
  var list = document.getElementById('topics-list');
  list.innerHTML = '';
  for (var i = 0; i < topics.length; i++) {
    (function(idx, topic) {
      var div = document.createElement('div');
      div.className = 'topic-item';
      div.innerHTML = '<span class="topic-icon">📝</span><div><div class="topic-name">' + topic.title + '</div><div class="topic-count">' + topic.questions.length + ' savol</div></div>';
      div.onclick = function() { openIntro(idx); };
      list.appendChild(div);
    })(i, topics[i]);
  }
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-topics').classList.add('active');
  window.scrollTo(0, 0);
}

function openIntro(idx) {
  currentTopicIndex = idx;
  var topic = testBooks[currentBook][idx];
  var key = currentBook + '_' + idx;
  var prev = attempts[key] || [];
  document.getElementById('intro-title').innerText = topic.title;
  document.getElementById('intro-meta').innerText = '📋 ' + topic.questions.length + ' savol · ⏱ Vaqtsiz';
  var warn = document.getElementById('intro-warn');
  var btn = document.getElementById('start-btn');
  if (prev.length === 0) {
    warn.style.display = 'none';
    btn.innerText = '▷ Boshlash';
  } else {
    warn.style.display = 'block';
    btn.innerText = '↻ Qayta ishlash';
  }
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-test-intro').classList.add('active');
  window.scrollTo(0, 0);
}

function startTopic() {
  currentIndex = 0;
  var qs = testBooks[currentBook][currentTopicIndex].questions;
  answers = [];
  for (var i = 0; i < qs.length; i++) answers.push(null);
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-test-run').classList.add('active');
  showQuestion();
  window.scrollTo(0, 0);
}

function showQuestion() {
  var qs = testBooks[currentBook][currentTopicIndex].questions;
  var q = qs[currentIndex];
  var total = qs.length;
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
      btn.innerHTML = '<span class="opt-letter">' + letters[optIndex] + '</span><span>' + q.options[optIndex] + '</span>';
      btn.onclick = function() { selectAnswer(optIndex); };
      opts.appendChild(btn);
    })(i);
  }
}

function selectAnswer(i) { answers[currentIndex] = i; showQuestion(); }

function nextQuestion() {
  var qs = testBooks[currentBook][currentTopicIndex].questions;
  if (currentIndex < qs.length - 1) { currentIndex++; showQuestion(); }
  else { finishTest(); }
}

function prevQuestion() { if (currentIndex > 0) { currentIndex--; showQuestion(); } }

function finishTest() {
  var qs = testBooks[currentBook][currentTopicIndex].questions;
  var correct = 0, wrong = 0, unanswered = 0;
  for (var i = 0; i < qs.length; i++) {
    if (answers[i] === null) unanswered++;
    else if (answers[i] === qs[i].correct) correct++;
    else wrong++;
  }
  var pct = Math.round((correct / qs.length) * 100);
  var key = currentBook + '_' + currentTopicIndex;
  if (!attempts[key]) attempts[key] = [];
  var ansCopy = [];
  for (var c = 0; c < answers.length; c++) ansCopy.push(answers[c]);
  attempts[key].push({ date: new Date().toLocaleDateString('uz-UZ'), pct: pct, correct: correct, wrong: wrong, unanswered: unanswered, total: qs.length, answers: ansCopy });

  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-result').classList.add('active');
  document.getElementById('result-pct').innerText = pct + '%';
  var circle = document.getElementById('result-fill');
  var circumference = 2 * Math.PI * 68;
  circle.style.strokeDasharray = circumference;
  circle.style.strokeDashoffset = circumference * (1 - pct / 100);
  circle.style.stroke = pct >= 70 ? '#22C55E' : (pct >= 40 ? '#E5B84B' : '#EF4444');
  document.getElementById('result-sub').innerText = testBooks[currentBook][currentTopicIndex].title;
  document.getElementById('res-correct').innerText = correct;
  document.getElementById('res-wrong').innerText = wrong;
  document.getElementById('res-unanswered').innerText = unanswered;
  document.getElementById('result-title').innerText = pct >= 70 ? "Ajoyib natija! 🎉" : (pct >= 40 ? "Yaxshi, davom eting 👍" : "Yana mashq qilish kerak 💪");
  window.scrollTo(0, 0);
}

function retryTest() { startTopic(); }

function goBackToTests() {
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-tests').classList.add('active');
  window.scrollTo(0, 0);
}

function goBackToTopics() {
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-topics').classList.add('active');
  window.scrollTo(0, 0);
}

function goBackToIntro() {
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-test-intro').classList.add('active');
  window.scrollTo(0, 0);
}

function goBackToResult() {
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-result').classList.add('active');
  window.scrollTo(0, 0);
}

function openResultsList() {
  var key = currentBook + '_' + currentTopicIndex;
  var list = attempts[key] || [];
  var box = document.getElementById('attempts-list');
  box.innerHTML = '';
  if (list.length === 0) {
    box.innerHTML = '<div style="color:#8A94A6;text-align:center;padding:30px;">Hali urinishlar yo\'q</div>';
  } else {
    for (var i = list.length - 1; i >= 0; i--) {
      (function(a, idx) {
        var div = document.createElement('div');
        div.className = 'attempt-item';
        var cls = a.pct >= 70 ? 'high' : (a.pct >= 40 ? 'mid' : 'low');
        div.innerHTML = '<div class="attempt-top"><span class="attempt-badge ' + cls + '">' + a.pct + '%</span><span style="color:#8A94A6;">›</span></div>' +
          '<div class="attempt-name">' + (idx + 1) + '-urinish</div>' +
          '<div class="attempt-meta">📅 ' + a.date + ' · 🎯 ' + a.correct + '/' + a.total + ' ball</div>';
        div.onclick = function() { openReviewAttempt(a); };
        box.appendChild(div);
      })(list[i], i);
    }
  }
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-attempts').classList.add('active');
  window.scrollTo(0, 0);
}

var reviewAnswers = null;

function openReview() {
  var key = currentBook + '_' + currentTopicIndex;
  var list = attempts[key] || [];
  reviewAnswers = list.length > 0 ? list[list.length - 1].answers : answers;
  document.getElementById('tab-wrong').classList.add('active');
  document.getElementById('tab-all').classList.remove('active');
  showReview('wrong');
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-review').classList.add('active');
  window.scrollTo(0, 0);
}

function openReviewAttempt(attempt) {
  reviewAnswers = attempt.answers;
  document.getElementById('tab-wrong').classList.add('active');
  document.getElementById('tab-all').classList.remove('active');
  showReview('wrong');
  var pages = document.querySelectorAll('.page');
  for (var k = 0; k < pages.length; k++) pages[k].classList.remove('active');
  document.getElementById('page-review').classList.add('active');
  window.scrollTo(0, 0);
}

function showReview(filter) {
  document.getElementById('tab-wrong').classList.toggle('active', filter === 'wrong');
  document.getElementById('tab-all').classList.toggle('active', filter === 'all');
  var qs = testBooks[currentBook][currentTopicIndex].questions;
  var box = document.getElementById('review-list');
  box.innerHTML = '';
  var letters = ['A', 'B', 'C', 'D'];
  for (var i = 0; i < qs.length; i++) {
    (function(q, qi) {
      var userAns = reviewAnswers ? reviewAnswers[qi] : null;
      var isCorrect = userAns === q.correct;
      if (filter === 'wrong' && isCorrect) return;
      var card = document.createElement('div');
      card.className = 'review-card';
      var optsHtml = '';
      for (var oi = 0; oi < q.options.length; oi++) {
        var cls = '';
        if (oi === q.correct) cls = 'correct';
        else if (oi === userAns && !isCorrect) cls = 'wrong';
        optsHtml += '<div class="review-opt ' + cls + '"><span class="letter">' + letters[oi] + '</span><span>' + q.options[oi] + '</span></div>';
      }
      card.innerHTML = '<div class="review-q-num"><span>' + (qi + 1) + '-savol</span><span class="review-status ' + (isCorrect ? 'correct' : 'wrong') + '">' + (isCorrect ? '✓ To\'g\'ri' : '✕ Xato') + '</span></div>' +
        '<div class="review-q-text">' + q.q + '</div>' + optsHtml +
        '<div class="review-explain"><b>Izoh:</b> ' + (q.explain || 'Izoh mavjud emas.') + '</div>';
      box.appendChild(card);
    })(qs[i], i);
  }
  if (box.innerHTML === '') box.innerHTML = '<div style="color:#8A94A6;text-align:center;padding:30px;">Xatolar yo\'q!</div>';
}

renderFolders('guides-grid', guidesData, false);
renderFolders('tests-grid', testsData, true);
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode("utf-8"))
    def log_message(self, format, *args):
        pass

async def handle_ping(request):
    return web.Response(text=HTML_PAGE, content_type="text/html")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", handle_ping)
    app.router.add_get("/health", handle_ping)
    port = int(os.environ.get("PORT", 10000))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    user_id = message.from_user.id
    username = message.from_user.first_name or "Foydalanuvchi"
    web_app = WebAppInfo(url=f"{WEBAPP_URL}?id={user_id}&name={username}")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🏛️ TARIXON ilovasini ochish", web_app=web_app)]])
    await message.answer(
        f"Salom, <b>{username}</b>!\n\n<b>TARIXON</b> — Tarix sari ishonchli qadam!\n\nID: <code>{user_id}</code>\nTarix kurslarini boshlash uchun pastdagi tugmani bosing:",
        reply_markup=keyboard
    )

async def main():
    await start_web_server()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
