# -*- coding: utf-8 -*-
# VoltNet Self — نسخه جامع یکپارچه (کاربر نامحدود + مینی‌اپ داخلی)

import asyncio
import ast
import base64
import contextvars
import copy
import hashlib
import hmac
import io
import json
import operator
import os
import random
import re
import secrets
import shutil
import string
import sys
import time
import uuid
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from telethon import Button, TelegramClient, events, functions, utils
from telethon.errors import (
    ChatAdminRequiredError,
    FloodWaitError,
    RPCError,
    SessionPasswordNeededError,
)
from telethon.sessions import StringSession

try:
    import qrcode
except ImportError:
    qrcode = None

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

try:
    import edge_tts
except ImportError:
    edge_tts = None

try:
    from aiohttp import web
except ImportError:
    web = None

import urllib.parse
import urllib.request

try:
    import jdatetime
except ImportError:
    jdatetime = None



def norm_digits(s):
    return (s or "").translate(FA_DIGITS)


def translate_text_sync(text, target_lang="fa"):
    q = urllib.parse.quote((text or "").strip()[:1500])
    tl = urllib.parse.quote((target_lang or "fa").strip()[:10])
    url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={tl}&dt=t&q={q}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return "".join(part[0] for part in data[0] if part and part[0])

# ============ تنظیمات اصلی ============
API_ID = int(os.environ.get("API_ID", "123456"))
API_HASH = os.environ.get("API_HASH", "put_your_api_hash_here")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "put_bot_token_here")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
LOG_CHANNEL_ENV = os.environ.get("LOG_CHANNEL", "").strip()
MAIN_BOT_USERNAME_ENV = os.environ.get("MAIN_BOT_USERNAME", "").strip().lstrip("@")

CARD_NUMBER = os.environ.get("CARD_NUMBER", "6037-0000-0000-0000")
CARD_OWNER = os.environ.get("CARD_OWNER", "نام صاحب کارت")
TRIAL_DAYS = int(os.environ.get("TRIAL_DAYS", "1"))
DEFAULT_INITIAL_COINS = int(os.environ.get("INITIAL_COINS", "20"))

DAILY_COINS = int(os.environ.get("DAILY_COINS", "3"))
REF_COINS = int(os.environ.get("REF_COINS", "5"))
REF_NEW_COINS = int(os.environ.get("REF_NEW_COINS", "2"))
AUTO_BACKUP_HOURS = int(os.environ.get("AUTO_BACKUP_HOURS", "24"))

DEFAULT_COIN_PACKS = [
    {"id": "cp1", "name": "۱۰۰ سکه", "coins": 100, "price": 25000},
    {"id": "cp2", "name": "۳۰۰ سکه", "coins": 300, "price": 65000},
    {"id": "cp3", "name": "۱,۰۰۰ سکه", "coins": 1000, "price": 180000},
]

DEFAULT_SHOP_PRODUCTS = [
    {"id": "sp1", "name": "اشتراک ۷ روزه سلف", "coins": 60, "days": 7, "desc": "فعال‌سازی یا تمدید ۷ روز سلف"},
    {"id": "sp2", "name": "اشتراک ۳۰ روزه سلف", "coins": 180, "days": 30, "desc": "فعال‌سازی یا تمدید ۳۰ روز سلف"},
    {"id": "sp3", "name": "اشتراک ۹۰ روزه سلف", "coins": 450, "days": 90, "desc": "فعال‌سازی یا تمدید ۹۰ روز سلف"},
]

HTTP_PORT = int(os.environ.get("PORT", "8080"))
MINI_APP_URL = os.environ.get("MINI_APP_URL", "").strip()
MINIAPP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "miniapp.html")

EMBEDDED_MINIAPP_HTML = r"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>VoltNet Self</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: #02050c; --card: rgba(8, 16, 34, 0.72); --border: rgba(0, 150, 255, 0.28);
      --text: #eaf4ff; --muted: #7f9bbd; --accent: #19a7ff; --accent2: #0057ff; --glow: 0 0 18px rgba(0,150,255,.55);
      --ok: #22d3ee; --err: #ff4d6d;
    }
    * { box-sizing: border-box; font-family: Vazirmatn, system-ui, -apple-system, sans-serif; -webkit-tap-highlight-color: transparent; }
    html, body { background: var(--bg); overflow-x: hidden; max-width: 100vw; }
    body { margin: 0; padding: 16px; color: var(--text); min-height: 100vh; overflow-x: hidden; position: relative; }
    body::before { content: ""; position: fixed; inset: 0; z-index: 0; pointer-events: none;
      background: radial-gradient(60% 40% at 85% -5%, rgba(0,87,255,.35), transparent 70%),
                  radial-gradient(50% 40% at 0% 10%, rgba(0,190,255,.22), transparent 70%),
                  radial-gradient(70% 50% at 50% 110%, rgba(0,60,200,.30), transparent 70%); animation: breathe 7s ease-in-out infinite alternate; }
    body::after { content: ""; position: fixed; inset: 0; z-index: 0; pointer-events: none; opacity: .35;
      background-image: linear-gradient(rgba(0,150,255,.07) 1px, transparent 1px), linear-gradient(90deg, rgba(0,150,255,.07) 1px, transparent 1px);
      background-size: 38px 38px; -webkit-mask-image: radial-gradient(circle at 50% 30%, #000, transparent 75%); mask-image: radial-gradient(circle at 50% 30%, #000, transparent 75%);
      animation: gridmove 14s linear infinite; }
    @keyframes breathe { from { opacity: .65; transform: scale(1); } to { opacity: 1; transform: scale(1.08); } }
    @keyframes gridmove { from { background-position: 0 0, 0 0; } to { background-position: 0 38px, 38px 0; } }
    #bg { position: fixed; inset: 0; z-index: 0; pointer-events: none; }
    .wrap { max-width: 680px; margin: 0 auto; position: relative; z-index: 1; }

    /* ---- splash ---- */
    #splash { position: fixed; inset: 0; z-index: 200; background: #01030a; display: flex; flex-direction: column; align-items: center; justify-content: center; transition: opacity .7s ease, transform .7s ease, visibility .7s; overflow: hidden; }
    #splash.hide { opacity: 0; transform: scale(1.15); visibility: hidden; }
    #splash::before { content: ""; position: absolute; width: 140vmax; height: 140vmax; background: conic-gradient(from 0deg, transparent 0 70%, rgba(0,120,255,.18) 85%, transparent 100%); animation: spin 5s linear infinite; }
    #splash::after { content: ""; position: absolute; inset: 0; background: radial-gradient(circle at 50% 45%, rgba(0,100,255,.28), transparent 55%); animation: breathe 2.2s ease-in-out infinite alternate; }
    .logo-wrap { position: relative; width: 170px; height: 170px; z-index: 2; display: flex; align-items: center; justify-content: center; }
    .ring { position: absolute; inset: 0; border-radius: 50%; border: 2px solid transparent; border-top-color: #19a7ff; border-right-color: rgba(25,167,255,.25); animation: spin 1.6s linear infinite; filter: drop-shadow(0 0 8px #19a7ff); }
    .ring.r2 { inset: 14px; border-top-color: #0057ff; border-left-color: rgba(0,87,255,.3); animation-duration: 2.4s; animation-direction: reverse; }
    .ring.r3 { inset: -14px; border-color: rgba(25,167,255,.12); border-top-color: rgba(120,210,255,.9); animation-duration: 3.4s; }
    @keyframes spin { to { transform: rotate(360deg); } }
    .vlogo { width: 104px; height: 104px; overflow: visible; filter: drop-shadow(0 0 14px rgba(0,150,255,.9)); animation: vpulse 1.8s ease-in-out 1.6s infinite alternate; }
    .vpath { fill: none; stroke: url(#vg); stroke-width: 13; stroke-linecap: round; stroke-linejoin: round; stroke-dasharray: 290; stroke-dashoffset: 290; animation: draw 1.3s cubic-bezier(.6,.05,.2,1) .3s forwards; }
    .bolt { fill: #fff; opacity: 0; transform-origin: 60px 50px; animation: boltin .5s ease-out 1.3s forwards, bolt 2.2s ease-in-out 2s infinite; filter: drop-shadow(0 0 6px #7fd0ff); }
    @keyframes draw { to { stroke-dashoffset: 0; } }
    @keyframes boltin { from { opacity: 0; transform: scale(.2) rotate(-25deg); } to { opacity: 1; transform: scale(1) rotate(0); } }
    @keyframes bolt { 0%, 100% { opacity: 1; } 45% { opacity: .55; } 50% { opacity: 1; } }
    @keyframes vpulse { from { filter: drop-shadow(0 0 10px rgba(0,150,255,.7)); } to { filter: drop-shadow(0 0 26px rgba(60,190,255,1)); } }
    .brand { z-index: 2; margin-top: 30px; font-size: 34px; font-weight: 900; letter-spacing: 7px; direction: ltr; display: flex; }
    .brand span { opacity: 0; transform: translateY(18px) scale(.7); background: linear-gradient(180deg, #fff, #4cb8ff); -webkit-background-clip: text; background-clip: text; color: transparent; animation: letter .5s cubic-bezier(.2,1.4,.4,1) forwards; }
    @keyframes letter { to { opacity: 1; transform: none; } }
    .selfsub { z-index: 2; margin-top: 6px; font-size: 15px; letter-spacing: 14px; color: var(--accent); direction: ltr; opacity: 0; animation: fadein 1s ease 1.6s forwards; text-shadow: 0 0 12px rgba(0,150,255,.9); }
    @keyframes fadein { to { opacity: 1; } }
    .loadbar { z-index: 2; margin-top: 34px; width: 190px; height: 4px; border-radius: 4px; background: rgba(0,150,255,.15); overflow: hidden; }
    .loadbar i { display: block; height: 100%; width: 0; background: linear-gradient(90deg, #0057ff, #5fd0ff); box-shadow: 0 0 12px #19a7ff; animation: load 2.5s cubic-bezier(.4,.1,.2,1) forwards; }
    @keyframes load { to { width: 100%; } }
    .skiphint { z-index: 2; position: absolute; bottom: 26px; font-size: 11px; color: var(--muted); opacity: .6; }

    /* ---- hero ---- */
    .hero { position: relative; background: var(--card); border-radius: 22px; padding: 16px; margin-bottom: 14px; backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); border: 1px solid var(--border); overflow: hidden; animation: rise .7s cubic-bezier(.2,.9,.3,1) both; }
    .hero::before { content: ""; position: absolute; inset: -1px; border-radius: 22px; padding: 1.5px; background: conic-gradient(from var(--ang, 0deg), transparent 0 55%, #19a7ff 75%, transparent 90%); -webkit-mask: linear-gradient(#000 0 0) content-box, linear-gradient(#000 0 0); -webkit-mask-composite: xor; mask-composite: exclude; animation: rot 4s linear infinite; pointer-events: none; }
    @property --ang { syntax: "<angle>"; initial-value: 0deg; inherits: false; }
    @keyframes rot { to { --ang: 360deg; } }
    .hero-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
    .title { display: flex; align-items: center; gap: 10px; }
    .mini-v { width: 40px; height: 40px; border-radius: 13px; background: linear-gradient(145deg, #00122e, #003a99); border: 1px solid rgba(60,170,255,.55); display: flex; align-items: center; justify-content: center; box-shadow: var(--glow); animation: vpulse 2.2s ease-in-out infinite alternate; }
    .mini-v svg { width: 22px; height: 22px; }
    .title strong { font-size: 18px; background: linear-gradient(90deg, #fff, #5fc4ff); -webkit-background-clip: text; background-clip: text; color: transparent; }
    .badge { background: rgba(0,150,255,0.12); color: #6cc8ff; border: 1px solid rgba(0,150,255,0.4); padding: 4px 11px; border-radius: 999px; font-size: 12px; position: relative; }
    .badge::before { content: ""; display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: #22d3ee; margin-left: 6px; box-shadow: 0 0 8px #22d3ee; animation: blink 1.4s ease-in-out infinite; }
    @keyframes blink { 50% { opacity: .25; } }
    .grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 14px; }
    .stat { background: linear-gradient(160deg, rgba(0,40,100,.45), rgba(2,8,20,.75)); border: 1px solid rgba(0,150,255,.18); border-radius: 15px; padding: 12px; transition: transform .25s, border-color .25s, box-shadow .25s; animation: rise .6s cubic-bezier(.2,.9,.3,1) both; }
    .stat:nth-child(2) { animation-delay: .07s; } .stat:nth-child(3) { animation-delay: .14s; } .stat:nth-child(4) { animation-delay: .21s; }
    .stat:active { transform: scale(.97); border-color: var(--accent); box-shadow: var(--glow); }
    .stat .k { color: var(--muted); font-size: 12px; }
    .stat .v { font-size: 17px; font-weight: 800; margin-top: 4px; color: #fff; text-shadow: 0 0 14px rgba(0,150,255,.5); }
    @keyframes rise { from { opacity: 0; transform: translateY(18px); } to { opacity: 1; transform: none; } }

    /* ---- tabs ---- */
    .tabs { display: flex; gap: 8px; overflow-x: auto; padding: 4px 2px 8px; margin-bottom: 8px; scrollbar-width: none; }
    .tabs::-webkit-scrollbar { display: none; }
    .tab { flex-shrink: 0; border: 1px solid rgba(0,150,255,.22); background: rgba(4,12,28,.8); color: var(--muted); padding: 9px 15px; border-radius: 13px; cursor: pointer; white-space: nowrap; font-size: 13px; transition: all .25s; position: relative; overflow: hidden; }
    .tab.active { background: linear-gradient(135deg, #0057ff, #0aa5ff); color: #fff; border-color: #5fd0ff; box-shadow: 0 0 18px rgba(0,140,255,.65); transform: translateY(-1px); }

    .card { background: var(--card); border: 1px solid var(--border); border-radius: 20px; padding: 16px; margin-bottom: 12px; display: none; backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px); }
    .card.active { overflow-x: clip; display: block; animation: rise .5s cubic-bezier(.2,.9,.3,1) both; }
    .card h3 { margin: 4px 0 8px; font-size: 15px; color: #cfe8ff; display: flex; align-items: center; gap: 8px; }
    .card h3::before { content: ""; width: 4px; height: 16px; border-radius: 4px; background: linear-gradient(180deg, #5fd0ff, #0057ff); box-shadow: 0 0 10px #19a7ff; }
    input, textarea, select { width: 100%; background: rgba(1, 6, 18, 0.85); color: var(--text); border: 1px solid rgba(0,150,255,.25); border-radius: 12px; padding: 10px 12px; margin-top: 6px; margin-bottom: 10px; font-size: 14px; outline: none; transition: border-color .25s, box-shadow .25s; }
    input:focus, textarea:focus, select:focus { border-color: #19a7ff; box-shadow: 0 0 0 3px rgba(25,167,255,.18), 0 0 14px rgba(25,167,255,.35); }
    button { position: relative; overflow: hidden; background: linear-gradient(135deg, #0057ff, #0aa5ff); color: #fff; border: 0; border-radius: 12px; padding: 10px 15px; cursor: pointer; font-weight: 700; font-size: 13px; box-shadow: 0 4px 16px rgba(0,100,255,.4); transition: transform .15s, box-shadow .25s, filter .25s; }
    button::after { content: ""; position: absolute; top: 0; left: -80%; width: 50%; height: 100%; background: linear-gradient(100deg, transparent, rgba(255,255,255,.35), transparent); transform: skewX(-20deg); animation: shine 3.6s ease-in-out infinite; }
    @keyframes shine { 0%, 60% { left: -80%; } 100% { left: 160%; } }
    button:active { transform: scale(.94); }
    button.sec { background: rgba(5, 16, 38, 0.95); border: 1px solid rgba(0,150,255,.3); box-shadow: none; color: #bcdcff; }
    button.sec::after { display: none; }
    button.sec.tg.on { background: linear-gradient(135deg, rgba(0,87,255,.55), rgba(10,165,255,.4)); border-color: #5fd0ff; color: #fff; box-shadow: 0 0 16px rgba(0,150,255,.55), inset 0 0 12px rgba(95,208,255,.25); }
    button.danger { background: linear-gradient(135deg, #b00a3a, #ff2d6f); box-shadow: 0 4px 14px rgba(255,45,111,.35); }
    .ripple { position: absolute; border-radius: 50%; background: rgba(255,255,255,.45); transform: scale(0); animation: rip .6s ease-out forwards; pointer-events: none; }
    @keyframes rip { to { transform: scale(4); opacity: 0; } }
    .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .item { background: rgba(2,10,26,.8); border: 1px solid rgba(0,150,255,.18); border-radius: 13px; padding: 10px 12px; margin-top: 8px; display: flex; justify-content: space-between; align-items: center; gap: 8px; animation: rise .4s ease both; }
    .out { background: rgba(1,6,18,.9); border: 1px solid rgba(0,150,255,.25); border-radius: 13px; padding: 12px; margin-top: 10px; white-space: pre-wrap; font-size: 13px; line-height: 1.8; }

    /* ---- wheel ---- */
    .wheelbox { position: relative; width: 270px; height: 270px; margin: 20px auto 14px; }
    .wheelbox::before { content: ""; position: absolute; inset: -14px; border-radius: 50%; background: repeating-conic-gradient(#19a7ff 0 3deg, transparent 3deg 15deg); -webkit-mask: radial-gradient(circle, transparent 62%, #000 63%, #000 68%, transparent 69%); mask: radial-gradient(circle, transparent 62%, #000 63%, #000 68%, transparent 69%); animation: spin 14s linear infinite; filter: drop-shadow(0 0 6px #19a7ff); }
    .wheelbox::after { content: ""; position: absolute; inset: -22px; border-radius: 50%; box-shadow: 0 0 50px rgba(0,120,255,.45), inset 0 0 40px rgba(0,120,255,.25); animation: breathe 2.4s ease-in-out infinite alternate; pointer-events: none; }
    .wheel { width: 100%; height: 100%; border-radius: 50%; border: 5px solid #19a7ff; position: relative; transition: transform 4.4s cubic-bezier(.08,.75,.12,1); box-shadow: 0 0 30px rgba(0,140,255,.6), inset 0 0 30px rgba(0,0,0,.6); }
    .wlabel { position: absolute; left: 50%; top: 50%; width: 0; height: 0; }
    .wlabel span { position: absolute; left: -22px; top: -122px; width: 44px; text-align: center; font-weight: 900; font-size: 16px; color: #fff; text-shadow: 0 0 8px #000, 0 0 10px rgba(95,208,255,.9); }
    .pointer { position: absolute; top: -20px; left: 50%; transform: translateX(-50%); font-size: 34px; z-index: 3; color: #fff; text-shadow: 0 0 14px #19a7ff; animation: tick 1.2s ease-in-out infinite; }
    @keyframes tick { 50% { transform: translateX(-50%) translateY(4px); } }
    .hub { position: absolute; left: 50%; top: 50%; width: 54px; height: 54px; margin: -27px; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #0a3a99, #010612); border: 3px solid #5fd0ff; z-index: 2; box-shadow: 0 0 20px #19a7ff; display: flex; align-items: center; justify-content: center; font-weight: 900; color: #fff; font-size: 20px; }
    #spinBtn { font-size: 16px; padding: 13px 34px; border-radius: 16px; animation: glowbtn 1.8s ease-in-out infinite alternate; }
    @keyframes glowbtn { from { box-shadow: 0 0 10px rgba(0,120,255,.5); } to { box-shadow: 0 0 30px rgba(60,190,255,.95); } }
    #fx2 { position: fixed; inset: 0; z-index: 150; pointer-events: none; }
    .toast { position: fixed; bottom: 18px; left: 50%; transform: translateX(-50%); background: rgba(2,10,26,.96); border: 1px solid #19a7ff; box-shadow: var(--glow); color: #fff; padding: 11px 18px; border-radius: 14px; font-size: 13px; display: none; z-index: 99; animation: rise .3s ease both; }
    @media (prefers-reduced-motion: reduce) { * { animation-duration: .01s !important; animation-iteration-count: 1 !important; transition-duration: .01s !important; } }
  </style>
</head>
<body>
  <div id="splash" onclick="endSplash()">
    <div class="logo-wrap"><div class="ring r3"></div><div class="ring"></div><div class="ring r2"></div><svg class="vlogo" viewBox="0 0 120 120"><defs><linearGradient id="vg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#9fe0ff"/><stop offset=".5" stop-color="#19a7ff"/><stop offset="1" stop-color="#0057ff"/></linearGradient></defs><path class="vpath" d="M18 22 L60 100 L102 22"/><path class="bolt" d="M67 10 L47 56 H62 L53 92 L80 44 H65 Z"/></svg></div>
    <div class="brand" id="brandTxt"></div>
    <div class="selfsub">SELF</div>
    <div class="loadbar"><i></i></div>
    <div class="skiphint">برای رد شدن بزن</div>
  </div>
  <canvas id="bg"></canvas>
  <canvas id="fx2"></canvas>

  <div class="wrap">
    <div class="hero">
      <div class="hero-top">
        <div>
          <div class="title"><div class="mini-v"><svg viewBox="0 0 120 120"><path d="M18 22 L60 100 L102 22" fill="none" stroke="#7fd0ff" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/><path d="M67 10 L47 56 H62 L53 92 L80 44 H65 Z" fill="#fff"/></svg></div><strong>VoltNet Self</strong></div>
          <div style="color:var(--muted);font-size:12px;" id="uidLabel">شناسه: در حال دریافت...</div>
        </div>
        <span class="badge" id="subBadge">نامحدود کاربران</span>
      </div>
      <div class="grid">
        <div class="stat"><div class="k">موجودی سکه</div><div class="v" id="coinsVal">-</div></div>
        <div class="stat"><div class="k">وضعیت سلف</div><div class="v" id="selfVal">-</div></div>
        <div class="stat"><div class="k">اشتراک باقی‌مانده</div><div class="v" id="leftVal">-</div></div>
        <div class="stat"><div class="k">سلف‌های فعال کل</div><div class="v" id="activeVal">-</div></div>
      </div>
    </div>

    <div class="tabs">
      <button class="tab active" onclick="openTab('ctrl', this)">🎛 کنترل</button>
      <button class="tab" onclick="openTab('auto', this)">⚙️ خودکار</button>
      <button class="tab" onclick="openTab('notes', this)">📝 یادداشت</button>
      <button class="tab" onclick="openTab('tools', this)">🧰 ابزار</button>
      <button class="tab" onclick="openTab('game', this)">🎲 بازی</button>
      <button class="tab" onclick="openTab('wheel', this)">🎡 گردونه</button>
    </div>

    <div class="card active" id="tab-ctrl">
      <h3>ساعت کنار فامیلی</h3>
      <div class="row">
        <button onclick="setClock(true)">روشن کردن ساعت</button>
        <button class="sec" onclick="setClock(false)">خاموش کردن ساعت</button>
        <select id="clockFont" style="width:auto;margin:0;">
          <option value="1">فونت 1</option><option value="2">فونت 2</option><option value="3">فونت 3</option>
          <option value="4">فونت 4</option><option value="5">فونت 5</option><option value="6">فونت 6</option>
          <option value="7">فونت 7</option><option value="8">فونت 8</option><option value="9">فونت 9</option>
        </select>
      </div>
      <h3 style="margin-top:18px;">منشی خودکار (AFK)</h3>
      <input id="afkText" placeholder="مثلاً: الان خوابم، بعداً جواب می‌دم" />
      <div class="row">
        <button onclick="setAfk(true)">روشن کردن AFK</button>
        <button class="sec" onclick="setAfk(false)">خاموش کردن AFK</button>
      </div>
      <h3 style="margin-top:18px;">قابلیت‌های هوشمند سلف</h3>
      <div class="row" style="margin-top:8px;">
        <button class="sec" id="btnGhost" onclick="toggleFeature('ghost')">👻 حالت روح: -</button>
        <button class="sec" id="btnSpam" onclick="toggleFeature('antispam_pv')">🛡 ضداسپم پیوی: -</button>
        <button class="sec" id="btnNight" onclick="toggleFeature('night_mode')">🌙 حالت شب: -</button>
        <button class="sec" id="btnSelfDestruct" onclick="toggleFeature('save_sd')">🔥 ذخیره بمبی: -</button>
        <button class="sec" id="btnAD" onclick="toggleFeature('antidel_media')">🗑 ضدحذف کامل (فایل): -</button>
        <button class="sec" id="btnTR" onclick="toggleFeature('autotr')">🌐 ترجمه خودکار: -</button>
      </div>
      <div class="row" style="margin-top:8px;">
        <span style="color:var(--muted);font-size:12px;">زبان ترجمه خودکار:</span>
        <select id="trLang" style="width:auto;margin:0;" onchange="setTrLang(this.value)">
          <option value="fa">فارسی</option><option value="en">English</option><option value="ar">العربية</option>
          <option value="tr">Türkçe</option><option value="ru">Русский</option><option value="de">Deutsch</option>
          <option value="fr">Français</option><option value="es">Español</option>
        </select>
      </div>
    </div>

    <div class="card" id="tab-auto">
      <h3>افزودن / ویرایش کار خودکار</h3>
      <input id="autoName" placeholder="نام کوتاه (مثلاً fish)" />
      <input id="autoCmd" placeholder="متن یا دستور (مثلاً /fish)" />
      <input id="autoEvery" type="number" value="600" placeholder="بازه به ثانیه (حداقل ۶۰)" />
      <input id="autoChat" placeholder="آیدی یا @یوزرنیم گروه/چت" />
      <button onclick="saveAutoTask()">ذخیره و فعال‌سازی</button>
      <div id="autoList" style="margin-top:12px;"></div>
      <h3 style="margin-top:22px;">📅 پیام روزانه تکرارشونده</h3>
      <div style="color:var(--muted);font-size:12px;">هر روز در ساعت مشخص (وقت تهران) به Saved Messages خودت می‌فرسته.</div>
      <input id="dailyTime" type="time" value="09:00" />
      <input id="dailyText" placeholder="متن پیام روزانه" />
      <button onclick="addDaily()">➕ افزودن</button>
      <div id="dailyList" style="margin-top:8px;"></div>
    </div>

    <div class="card" id="tab-notes">
      <h3>یادداشت‌ها</h3>
      <input id="noteInput" placeholder="متن یادداشت جدید..." />
      <button onclick="addNote()">ثبت یادداشت</button>
      <div id="notesList"></div>
    </div>

    <div class="card" id="tab-tools">
      <h3>ابزارهای سریع</h3>
      <div class="row">
        <button class="sec" onclick="runSimpleTool('dice')">🎲 تاس</button>
        <button class="sec" onclick="runSimpleTool('roll')">🎯 شانس ۱-۱۰۰</button>
        <button class="sec" onclick="runSimpleTool('flip')">🪙 شیر یا خط</button>
      </div>
      <input id="toolInput" placeholder="عبارت ریاضی، متن انگلیسی یا تبدیل واحد (مثل 10 km mile)" />
      <div class="row">
        <button onclick="runInputTool('calc')">🧮 محاسبه</button>
        <button class="sec" onclick="runInputTool('font')">🔤 فونت</button>
        <button class="sec" onclick="runInputTool('unit')">📐 تبدیل واحد</button>
        <button class="sec" onclick="runInputTool('tr')">🌐 ترجمه به فارسی</button>
      </div>
      <div class="out" id="toolOut">نتیجه اینجا نمایش داده می‌شود.</div>
    </div>

    <div class="card" id="tab-game">
      <h3>شانس سریع و جدول</h3>
      <div class="row">
        <button onclick="playGame('dice')">🎲 تاس</button>
        <button class="sec" onclick="playGame('roll')">🎯 شانس</button>
        <button class="sec" onclick="playGame('flip')">🪙 شیر/خط</button>
        <button class="sec" onclick="loadLeader()">🏆 جدول</button>
      </div>
      <div class="out" id="gameOut">یک بازی را انتخاب کنید.</div>
    </div>

    <div class="card" id="tab-wheel">
      <h3>🎡 گردونه شانس</h3>
      <div style="color:var(--muted);font-size:13px;" id="wheelInfo">هر چرخش سکه می‌خواد.</div>
      <div class="wheelbox">
        <div class="pointer">▼</div>
        <div class="wheel" id="wheelEl"></div>
        <div class="hub">V</div>
      </div>
      <div class="row" style="justify-content:center;">
        <button id="spinBtn" onclick="spinWheel()">🎰 بچرخون!</button>
      </div>
      <div class="out" id="wheelOut">اگه موجودی داری بچرخون و شانستو امتحان کن.</div>
    </div>
  </div>

  <div class="toast" id="toast"></div>

  <script>

    /* ===== افکت‌ها ===== */
    (function () {
      const bt = document.getElementById("brandTxt");
      "VOLTNET".split("").forEach((c, i) => { const sp = document.createElement("span"); sp.textContent = c; sp.style.animationDelay = (0.9 + i * 0.08) + "s"; bt.appendChild(sp); });
      window.endSplash = function () { const s = document.getElementById("splash"); if (!s || s.dataset.done) return; s.dataset.done = 1; s.classList.add("hide"); setTimeout(() => s.remove(), 900); };
      setTimeout(window.endSplash, 3200);

      const cv = document.getElementById("bg"), cx = cv.getContext("2d");
      let W, H, ps = [];
      function size() { W = cv.width = innerWidth; H = cv.height = innerHeight; }
      size(); addEventListener("resize", size);
      for (let i = 0; i < 46; i++) ps.push({ x: Math.random() * 1000, y: Math.random() * 1000, r: Math.random() * 1.8 + .4, v: Math.random() * .5 + .15, a: Math.random() * .6 + .2 });
      (function loop() {
        cx.clearRect(0, 0, W, H);
        ps.forEach(p => {
          p.y -= p.v; if (p.y < -5) { p.y = H + 5; p.x = Math.random() * W; }
          cx.beginPath(); cx.arc(p.x % W, p.y, p.r, 0, 6.283);
          cx.fillStyle = "rgba(60,180,255," + p.a + ")"; cx.shadowColor = "#19a7ff"; cx.shadowBlur = 8; cx.fill();
        });
        requestAnimationFrame(loop);
      })();

      document.addEventListener("click", function (e) {
        const b = e.target.closest("button"); if (!b) return;
        const r = b.getBoundingClientRect(), d = Math.max(r.width, r.height), sp = document.createElement("span");
        sp.className = "ripple"; sp.style.width = sp.style.height = d + "px";
        sp.style.left = (e.clientX - r.left - d / 2) + "px"; sp.style.top = (e.clientY - r.top - d / 2) + "px";
        b.appendChild(sp); setTimeout(() => sp.remove(), 650);
      });

      function paint() {
        document.querySelectorAll('#tab-ctrl button.sec[id^="btn"]').forEach(b => { b.classList.add("tg"); b.classList.toggle("on", /روشن\s*$/.test(b.textContent)); });
      }
      new MutationObserver(paint).observe(document.getElementById("tab-ctrl"), { subtree: true, childList: true, characterData: true });
      paint();

      window.burst = function () {
        const c = document.getElementById("fx2"), x = c.getContext("2d"); c.width = innerWidth; c.height = innerHeight;
        const ar = [], cols = ["#19a7ff", "#5fd0ff", "#ffffff", "#0057ff"];
        for (let i = 0; i < 90; i++) { const a = Math.random() * 6.283, v = Math.random() * 9 + 3; ar.push({ x: c.width / 2, y: c.height * .45, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 4, s: Math.random() * 5 + 2, c: cols[i % 4], l: 1 }); }
        (function f() {
          x.clearRect(0, 0, c.width, c.height); let alive = 0;
          ar.forEach(p => { p.x += p.vx; p.y += p.vy; p.vy += .28; p.l -= .014; if (p.l > 0) { alive++; x.globalAlpha = p.l; x.fillStyle = p.c; x.shadowColor = p.c; x.shadowBlur = 10; x.fillRect(p.x, p.y, p.s, p.s); } });
          if (alive) requestAnimationFrame(f); else x.clearRect(0, 0, c.width, c.height);
        })();
      };
    })();
    const tg = window.Telegram && window.Telegram.WebApp ? window.Telegram.WebApp : null;
    if (tg) { tg.ready(); tg.expand(); }
    const params = new URLSearchParams(location.search);
    const uid = Number(params.get("uid") || (tg && tg.initDataUnsafe && tg.initDataUnsafe.user && tg.initDataUnsafe.user.id) || 0);
    const userName = (tg && tg.initDataUnsafe && tg.initDataUnsafe.user && tg.initDataUnsafe.user.first_name) || String(uid || "کاربر");
    document.getElementById("uidLabel").textContent = "شناسه: " + (uid || "نامشخص");

    function toast(msg) {
      const el = document.getElementById("toast");
      el.textContent = msg; el.style.display = "block";
      clearTimeout(window._tt);
      window._tt = setTimeout(() => el.style.display = "none", 2600);
    }

    function openTab(name, btn) {
      document.querySelectorAll(".tab").forEach(b => b.classList.remove("active"));
      document.querySelectorAll(".card").forEach(c => c.classList.remove("active"));
      btn.classList.add("active");
      document.getElementById("tab-" + name).classList.add("active");
    }

    async function refreshStatus() {
      if (!uid) return;
      try {
        const r = await fetch(`/api/miniapp/status?uid=${uid}`);
        const d = await r.json();
        document.getElementById("coinsVal").textContent = (d.coins ?? 0).toLocaleString() + " سکه";
        document.getElementById("selfVal").textContent = d.logged_in ? "🟢 روشن" : "⚪ خاموش";
        document.getElementById("leftVal").textContent = d.sub_left || "-";
        document.getElementById("activeVal").textContent = String(d.active_users ?? 0);
        if (d.clock && d.clock.font) document.getElementById("clockFont").value = String(d.clock.font);
        if (d.afk_text && !document.getElementById("afkText").value) document.getElementById("afkText").value = d.afk_text;
        if (document.getElementById("btnGhost")) {
          document.getElementById("btnGhost").textContent = "👻 حالت روح: " + (d.ghost_mode ? "روشن" : "خاموش");
          document.getElementById("btnSpam").textContent = "🛡 ضداسپم پیوی: " + (d.antispam_pv ? "روشن" : "خاموش");
          document.getElementById("btnNight").textContent = "🌙 حالت شب: " + (d.night_mode && d.night_mode.enabled ? "روشن" : "خاموش");
          document.getElementById("btnSelfDestruct").textContent = "🔥 ذخیره بمبی: " + (d.save_sd !== false ? "روشن" : "خاموش");
        }
        if (document.getElementById("btnAD")) {
          document.getElementById("btnAD").textContent = "🗑 ضدحذف کامل (فایل): " + (d.antidel_media ? "روشن" : "خاموش");
          document.getElementById("btnTR").textContent = "🌐 ترجمه خودکار: " + (d.autotr && d.autotr.enabled ? "روشن" : "خاموش");
          if (d.autotr && d.autotr.lang) document.getElementById("trLang").value = d.autotr.lang;
        }
        renderAuto(d.tasks || {});
        renderNotes(d.notes || []);
        renderDaily(d.daily || []);
        if (d.wheel) updateWheel(d.wheel);
      } catch (e) { console.error(e); }
    }

    function esc(v) {
      return String(v).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
    }

    function renderAuto(tasks) {
      const box = document.getElementById("autoList");
      const keys = Object.keys(tasks);
      if (!keys.length) { box.innerHTML = "<div style='color:var(--muted)'>کاری ثبت نشده.</div>"; return; }
      box.innerHTML = keys.map(k => {
        const t = tasks[k];
        return `<div class="item">
          <div><b>${esc(k)}</b> → <code>${esc(t.text)}</code> (${t.every}s) ${t.enabled ? "🟢" : "⚪"}</div>
          <div class="row">
            <button class="sec" onclick="toggleAuto('${k}', ${!t.enabled})">${t.enabled ? "خاموش" : "روشن"}</button>
            <button class="danger" onclick="delAuto('${k}')">حذف</button>
          </div>
        </div>`;
      }).join("");
    }

    function renderNotes(notes) {
      const box = document.getElementById("notesList");
      if (!notes.length) { box.innerHTML = "<div style='color:var(--muted);margin-top:8px;'>یادداشتی نیست.</div>"; return; }
      box.innerHTML = notes.map((n, i) => `
        <div class="item">
          <span>${i + 1}. ${esc(n)}</span>
          <button class="danger" onclick="delNote(${i + 1})">حذف</button>
        </div>`).join("");
    }

    async function setClock(enabled) {
      const font = Number(document.getElementById("clockFont").value || 1);
      const r = await fetch("/api/clock", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, enabled, font }) });
      const d = await r.json();
      toast(d.ok ? "ساعت به‌روزرسانی شد" : (d.error || "خطا"));
      refreshStatus();
    }

    async function setAfk(enabled) {
      const text = document.getElementById("afkText").value;
      const r = await fetch("/api/afk", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, enabled, text }) });
      const d = await r.json();
      toast(d.ok ? "منشی به‌روزرسانی شد" : (d.error || "خطا"));
      refreshStatus();
    }

    async function toggleFeature(feat) {
      const r = await fetch("/api/miniapp/feature", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, feature: feat }) });
      const d = await r.json();
      toast(d.ok ? "وضعیت تغییر کرد ✅" : (d.error || "خطا"));
      refreshStatus();
    }

    async function setTrLang(lang) {
      const r = await fetch("/api/miniapp/feature", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, feature: "autotr_lang", lang }) });
      const d = await r.json();
      toast(d.ok ? "زبان ترجمه عوض شد ✅" : (d.error || "خطا"));
      refreshStatus();
    }

    function renderDaily(list) {
      const box = document.getElementById("dailyList");
      if (!box) return;
      if (!list.length) { box.innerHTML = "<div style='color:var(--muted)'>پیام روزانه‌ای نیست.</div>"; return; }
      box.innerHTML = list.map((d, i) => `<div class="item"><span>🕒 ${esc(d.time)} ← ${esc(d.text)}</span><button class="danger" onclick="delDaily(${i})">حذف</button></div>`).join("");
    }

    async function addDaily() {
      const time = document.getElementById("dailyTime").value;
      const text = document.getElementById("dailyText").value;
      const r = await fetch("/api/miniapp/daily", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, action: "add", time, text }) });
      const d = await r.json();
      toast(d.ok ? "اضافه شد ✅" : (d.message || d.error || "خطا"));
      if (d.ok) document.getElementById("dailyText").value = "";
      refreshStatus();
    }

    async function delDaily(index) {
      const r = await fetch("/api/miniapp/daily", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, action: "del", index }) });
      const d = await r.json();
      toast(d.ok ? "حذف شد" : (d.error || "خطا"));
      refreshStatus();
    }

    let wheelRot = 0, wheelBusy = false, wheelBuilt = false;
    function updateWheel(w) {
      document.getElementById("wheelInfo").textContent = "هزینه هر چرخش: " + w.cost + " سکه";
      if (wheelBuilt) return;
      wheelBuilt = true;
      const el = document.getElementById("wheelEl");
      const cols = ["#03102a", "#0a62ff"];
      const n = w.slots.length, step = 360 / n;
      let stops = [];
      for (let i = 0; i < n; i++) stops.push(cols[i % 2] + " " + (i * step) + "deg " + ((i + 1) * step) + "deg");
      el.style.background = "conic-gradient(" + stops.join(",") + ")";
      el.innerHTML = w.slots.map((v, i) => `<div class="wlabel" style="transform:rotate(${i * step + step / 2}deg)"><span>${v === 0 ? "💀" : v}</span></div>`).join("");
    }

    async function spinWheel() {
      if (wheelBusy) return;
      wheelBusy = true;
      const out = document.getElementById("wheelOut");
      try {
        const r = await fetch("/api/miniapp/wheel", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid }) });
        const d = await r.json();
        if (!d.ok) { out.textContent = d.message || d.error || "خطا"; toast(d.message || "خطا"); wheelBusy = false; return; }
        const step = 360 / d.slots.length;
        const target = (360 - (d.index * step + step / 2)) % 360;
        const cur = ((wheelRot % 360) + 360) % 360;
        wheelRot += 360 * 5 + ((target - cur + 360) % 360);
        document.getElementById("wheelEl").style.transform = "rotate(" + wheelRot + "deg)";
        out.textContent = "در حال چرخش...";
        setTimeout(() => {
          out.textContent = d.prize > 0 ? ("🎉 برنده " + d.prize + " سکه شدی!\nموجودی: " + Number(d.coins).toLocaleString()) : ("💀 این بار پوچ بود!\nموجودی: " + Number(d.coins).toLocaleString());
          document.getElementById("coinsVal").textContent = Number(d.coins).toLocaleString() + " سکه";
          if (d.prize > 0 && window.burst) window.burst();
          wheelBusy = false;
        }, 4400);
      } catch (e) { out.textContent = "خطای شبکه"; wheelBusy = false; }
    }

    async function saveAutoTask() {
      const body = {
        uid, action: "set",
        name: document.getElementById("autoName").value,
        text: document.getElementById("autoCmd").value,
        every: Number(document.getElementById("autoEvery").value || 600),
        chat: document.getElementById("autoChat").value,
        enabled: true
      };
      const r = await fetch("/api/miniapp/auto", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body) });
      const d = await r.json();
      toast(d.ok ? "ذخیره شد" : (d.message || d.error || "خطا"));
      refreshStatus();
    }

    async function toggleAuto(name, enabled) {
      const r = await fetch("/api/miniapp/auto", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, action: "toggle", name, enabled }) });
      const d = await r.json();
      toast(d.ok ? "تغییر کرد" : (d.message || d.error || "خطا"));
      refreshStatus();
    }

    async function delAuto(name) {
      const r = await fetch("/api/miniapp/auto", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, action: "del", name }) });
      const d = await r.json();
      toast(d.ok ? "حذف شد" : "خطا");
      refreshStatus();
    }

    async function addNote() {
      const payload = document.getElementById("noteInput").value;
      const r = await fetch("/api/miniapp/tool", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, tool: "note_add", payload }) });
      const d = await r.json();
      if (d.ok) { document.getElementById("noteInput").value = ""; renderNotes(d.notes || []); toast("ثبت شد"); }
      else toast(d.error || "خطا");
    }

    async function delNote(idx) {
      const r = await fetch("/api/miniapp/tool", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, tool: "note_del", payload: idx }) });
      const d = await r.json();
      if (d.ok) { renderNotes(d.notes || []); toast("حذف شد"); }
    }

    async function runSimpleTool(tool) {
      const r = await fetch("/api/miniapp/tool", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, tool }) });
      const d = await r.json();
      document.getElementById("toolOut").textContent = d.result || d.error || "خطا";
    }

    async function runInputTool(tool) {
      const payload = document.getElementById("toolInput").value;
      const r = await fetch("/api/miniapp/tool", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, tool, payload }) });
      const d = await r.json();
      if (d.variants) document.getElementById("toolOut").textContent = d.variants.join("\n");
      else document.getElementById("toolOut").textContent = d.result || d.error || "خطا";
    }

    async function playGame(game) {
      const r = await fetch("/api/game/play", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ uid, game, name: userName }) });
      const d = await r.json();
      document.getElementById("gameOut").textContent = `نتیجه: ${d.val} | ${d.win ? "برد 🎉" : "باخت"}\nبردها: ${d.stats.wins} از ${d.stats.plays}`;
    }

    async function loadLeader() {
      const r = await fetch("/api/leaderboard");
      const d = await r.json();
      const lines = (d.top || []).map((x, i) => `${i + 1}. ${x.name} — ${x.wins} برد از ${x.plays}`);
      document.getElementById("gameOut").textContent = lines.length ? lines.join("\n") : "هنوز امتیازی ثبت نشده.";
    }

    refreshStatus();
  </script>
</body>
</html>
"""

TEHRAN = timezone(timedelta(hours=3, minutes=30))
# مسیر ذخیره داده‌ها (روی Railway یک Volume وصل کن و DATA_DIR=/data بگذار)
DATA_DIR = (os.environ.get("DATA_DIR") or os.environ.get("RAILWAY_VOLUME_MOUNT_PATH") or ".").strip() or "."
NO_VOLUME = DATA_DIR == "." and bool(os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("RAILWAY_PROJECT_ID"))
os.makedirs(DATA_DIR, exist_ok=True)
bot = TelegramClient(os.path.join(DATA_DIR, "voltnet_manager"), API_ID, API_HASH)

selves = {}
sessions = {}
subs = {}
auto_cfg = {}
clock_cfg = {}
extra_cfg = {}
sys_cfg = {}
logging_in = set()
phone_login_state = {}
pending_pass = {}
pending_coin_receipt = {}
admin_shop_prompts = {}
panel_prompts = {}
file_lock = asyncio.Lock()

agents_cfg = {}
agent_clients = {}
agent_pending_receipt = {}
leaderboard = {}
appkeys = {}
game_coins = {}
active_coin_games = {}

plus_users = {}
plus_daily = {}
plus_ref_done = {}

SESSIONS_FILE = os.path.join(DATA_DIR, "sessions.json")
SUBS_FILE = os.path.join(DATA_DIR, "subs.json")
AUTO_FILE = os.path.join(DATA_DIR, "auto.json")
CLOCK_FILE = os.path.join(DATA_DIR, "clock.json")
AGENTS_FILE = os.path.join(DATA_DIR, "agents.json")
LEADER_FILE = os.path.join(DATA_DIR, "leaderboard.json")
APPKEYS_FILE = os.path.join(DATA_DIR, "appkeys.json")
EXTRA_FILE = os.path.join(DATA_DIR, "extra.json")
SYS_FILE = os.path.join(DATA_DIR, "sys_cfg.json")
GAME_COINS_FILE = os.path.join(DATA_DIR, "game_coins.json")
PLUS_FILE = os.path.join(DATA_DIR, "plus_data.json")


async def synth_tts_audio(text, mp3_path):
    clean_text = (text or "").strip()[:500]
    if not clean_text:
        raise ValueError("متن خالی است.")
    errors = []

    if edge_tts is not None:
        try:
            voice = "fa-IR-DilaraNeural" if re.search(r"[\u0600-\u06FF]", clean_text) else "en-US-AriaNeural"
            communicate = edge_tts.Communicate(clean_text, voice)
            await communicate.save(mp3_path)
            if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0:
                return mp3_path
        except Exception as e:
            errors.append(f"edge-tts: {e}")

    if gTTS is not None:
        langs = ["ar", "en"] if re.search(r"[\u0600-\u06FF]", clean_text) else ["en", "ar"]
        for lang in langs:
            try:
                def _save_gtts(l=lang):
                    gTTS(text=clean_text, lang=l).save(mp3_path)
                await asyncio.to_thread(_save_gtts)
                if os.path.exists(mp3_path) and os.path.getsize(mp3_path) > 0:
                    return mp3_path
            except Exception as e:
                errors.append(f"gTTS({lang}): {e}")

    raise RuntimeError(" | ".join(errors) if errors else "هیچ موتور تبدیل متنی در دسترس نیست.")


def get_extra(uid):
    uid = int(uid)
    return extra_cfg.setdefault(uid, {
        "notes": [],
        "todo": [],
        "reminders": [],
        "sched": [],
        "cmds": {},
        "snippets": {},
        "welcome": {},
        "stats": {},
        "watch_words": [],
        "watch_enabled": True,
        "lang": "fa",
        "bio_clock": {"enabled": False, "base": ""},
        "antidel": True,
        "antispam_pv": False,
        "ghost_mode": False,
        "ghost_pv_users": [],
        "save_sd": True,
        "gprotect": {},
        "name_history": {},
        "autoreply": {},
        "always_online": False,
        "auto_seen_pv": True,
        "pv_lock": False,
        "pv_warned": [],
        "pv_allow": [],
        "night_mode": {
            "enabled": False,
            "start": "23:30",
            "end": "07:30",
            "message": "من در حال استراحت هستم 🌙 بعداً پیامتو می‌بینم و جواب می‌دم.",
        },
        "mention_reply": {
            "enabled": False,
            "message": "الان در دسترس نیستم، پیامتو دیدم و بعداً جواب می‌دم.",
        },
    })


def _load(path):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                raw = json.load(f)
                if isinstance(raw, dict):
                    return {int(k): v for k, v in raw.items()}
        except Exception as e:
            print(f"load error ({path}):", e)
    return {}


def _save(path, data):
    try:
        tmp_path = path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump({str(k): v for k, v in data.items()}, f, ensure_ascii=False)
        os.replace(tmp_path, path)
        try:
            os.chmod(path, 0o600)
        except Exception:
            pass
    except Exception as e:
        print(f"save error ({path}):", e)


async def save_sessions():
    async with file_lock:
        _save(SESSIONS_FILE, sessions)


def save_subs(): _save(SUBS_FILE, subs)
def save_auto(): _save(AUTO_FILE, auto_cfg)
def save_clock(): _save(CLOCK_FILE, clock_cfg)
def save_extra(): _save(EXTRA_FILE, extra_cfg)
def save_agents(): _save(AGENTS_FILE, agents_cfg)
def save_leaderboard(): _save(LEADER_FILE, leaderboard)


def load_plus_data():
    if os.path.exists(PLUS_FILE):
        try:
            with open(PLUS_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                if isinstance(d.get("users"), dict):
                    plus_users.clear()
                    plus_users.update({str(k): v for k, v in d["users"].items()})
                if isinstance(d.get("daily"), dict):
                    plus_daily.clear()
                    plus_daily.update({str(k): v for k, v in d["daily"].items()})
                if isinstance(d.get("ref_done"), dict):
                    plus_ref_done.clear()
                    plus_ref_done.update({str(k): v for k, v in d["ref_done"].items()})
        except Exception as e:
            print("plus load error:", e)


def save_plus_data():
    try:
        tmp = PLUS_FILE + ".tmp"
        payload = {
            "users": plus_users,
            "daily": plus_daily,
            "ref_done": plus_ref_done,
        }
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp, PLUS_FILE)
        try:
            os.chmod(PLUS_FILE, 0o600)
        except Exception:
            pass
    except Exception as e:
        print("plus save error:", e)


def load_sys_cfg():
    if os.path.exists(SYS_FILE):
        try:
            with open(SYS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception as e:
            print("load sys_cfg error:", e)
    return {}


def save_sys_cfg():
    try:
        tmp_path = SYS_FILE + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(sys_cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, SYS_FILE)
        try:
            os.chmod(SYS_FILE, 0o600)
        except Exception:
            pass
    except Exception as e:
        print("save sys_cfg error:", e)


def load_game_coins():
    if os.path.exists(GAME_COINS_FILE):
        try:
            with open(GAME_COINS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {int(k): int(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except Exception as e:
            print("load game_coins error:", e)
    return {}


def save_game_coins():
    try:
        tmp_path = GAME_COINS_FILE + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump({str(k): int(v) for k, v in game_coins.items()}, f, ensure_ascii=False)
        os.replace(tmp_path, GAME_COINS_FILE)
        try:
            os.chmod(GAME_COINS_FILE, 0o600)
        except Exception:
            pass
    except Exception as e:
        print("save game_coins error:", e)


def get_coin_packs():
    packs = sys_cfg.get("coin_packs")
    if not isinstance(packs, list) or not packs:
        sys_cfg["coin_packs"] = [dict(x) for x in DEFAULT_COIN_PACKS]
        save_sys_cfg()
    return sys_cfg["coin_packs"]


def get_shop_products():
    prods = sys_cfg.get("shop_products")
    if not isinstance(prods, list) or not prods:
        sys_cfg["shop_products"] = [dict(x) for x in DEFAULT_SHOP_PRODUCTS]
        save_sys_cfg()
    return sys_cfg["shop_products"]


def get_initial_coins():
    val = sys_cfg.get("initial_coins")
    if val is None:
        return DEFAULT_INITIAL_COINS
    try:
        return int(val)
    except Exception:
        return DEFAULT_INITIAL_COINS


def get_game_group():
    g = sys_cfg.get("game_group")
    return int(g) if str(g or "").lstrip("-").isdigit() else None


def get_coins(uid):
    if int(uid) == ADMIN_ID and ADMIN_ID != 0:
        return 10**12
    uid = int(uid)
    if uid not in game_coins:
        game_coins[uid] = get_initial_coins()
        save_game_coins()
    return int(game_coins[uid])


def add_coins(uid, delta):
    if int(uid) == ADMIN_ID and ADMIN_ID != 0:
        return
    uid = int(uid)
    cur = get_coins(uid)
    game_coins[uid] = max(0, cur + int(delta))
    save_game_coins()


def coins_text(uid):
    if int(uid) == ADMIN_ID and ADMIN_ID != 0:
        return "نامحدود"
    return f"{get_coins(uid):,} سکه"


def known_user(uid):
    uid = int(uid)
    return (
        str(uid) in plus_users
        or uid in game_coins
        or uid in subs
        or uid in sessions
        or (uid == ADMIN_ID and ADMIN_ID != 0)
    )


def do_transfer(frm, to, amt):
    if amt < 1:
        return False, "❌ مقدار باید حداقل ۱ باشه."
    if frm == to:
        return False, "❌ نمی‌تونی به خودت بدی."
    if to == ADMIN_ID and ADMIN_ID != 0:
        return False, "❌ ادمین سکه نمی‌خواد 😄"
    if not known_user(to):
        return False, "❌ این کاربر هنوز تو ربات نیست."
    if not (frm == ADMIN_ID and ADMIN_ID != 0) and get_coins(frm) < amt:
        return False, f"❌ سکه‌ات کافی نیست. موجودی: **{coins_text(frm)}**"
    add_coins(frm, -amt)
    add_coins(to, amt)
    return True, ""


def get_main_bot_url():
    uname = (sys_cfg.get("main_bot_username") or MAIN_BOT_USERNAME_ENV or "").strip().lstrip("@")
    if uname:
        return f"https://t.me/{uname}"
    return None


def buy_now_button():
    url = None if CUR_AGENT.get() else get_main_bot_url()
    if url:
        return Button.url("همین حالا خرید کن", url)
    return None


def get_log_channel():
    ch = sys_cfg.get("log_channel")
    if ch is not None and ch != "":
        return ch
    if LOG_CHANNEL_ENV:
        return int(LOG_CHANNEL_ENV) if LOG_CHANNEL_ENV.lstrip("-").isdigit() else LOG_CHANNEL_ENV
    return None


async def send_purchase_log(
    event_type,
    buyer_id,
    service_name,
    amount_label,
    bot_client=None,
    is_trial=False,
):
    aid = CUR_AGENT.get()
    src_client = cur_bot() if aid else (bot_client or bot)
    try:
        b_ent = await src_client.get_entity(int(buyer_id))
        b_name = ((getattr(b_ent, "first_name", "") or "") + " " + (getattr(b_ent, "last_name", "") or "")).strip() or "-"
        b_user = f"@{b_ent.username}" if getattr(b_ent, "username", None) else "-"
    except Exception:
        b_name, b_user = "-", "-"

    try:
        me_bot = await src_client.get_me()
        bot_id = getattr(me_bot, "id", 0)
        bot_user = f"@{me_bot.username}" if getattr(me_bot, "username", None) else "-"
        bot_title = getattr(me_bot, "first_name", None) or "ربات"
    except Exception:
        bot_id, bot_user, bot_title = 0, "-", "ربات"

    if isinstance(amount_label, (int, float)):
        amount_str = "۰ تومان (تست رایگان)" if is_trial or amount_label == 0 else f"{int(amount_label):,} تومان"
    else:
        amount_str = str(amount_label)
    now_str = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M:%S")

    msg = (
        f"🧾 **گزارش {event_type}**\n\n"
        f"👤 **کاربر:** {b_name} ({b_user}) | آیدی: `{buyer_id}`\n"
        f"📦 **نوع سرویس/محصول:** {service_name}\n"
        f"💰 **مبلغ / ارزش:** {amount_str}\n"
        f"🤖 **ربات خرید/تست:** {bot_title} ({bot_user}) | آیدی ربات: `{bot_id}`\n"
        + (f"🧑‍💼 **نماینده:** `{aid}`\n" if aid else "")
        + f"🕒 **زمان:** {now_str}"
    )
    # هر ربات فقط به گروه خودش گزارش می‌دهد (هیچ‌وقت در پیوی)
    if aid:
        target, sender = agents_cfg.get(aid, {}).get("log"), src_client
    else:
        target, sender = get_log_channel(), bot
    if not target:
        return
    try:
        await sender.send_message(target, msg)
    except Exception as e:
        print("purchase log send error:", e)


def load_appkeys():
    if os.path.exists(APPKEYS_FILE):
        try:
            with open(APPKEYS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {str(k): int(v) for k, v in data.items()} if isinstance(data, dict) else {}
        except Exception as e:
            print("load appkeys error:", e)
    return {}


def save_appkeys():
    try:
        tmp_path = APPKEYS_FILE + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(appkeys, f, ensure_ascii=False)
        os.replace(tmp_path, APPKEYS_FILE)
        try:
            os.chmod(APPKEYS_FILE, 0o600)
        except Exception:
            pass
    except Exception as e:
        print("save appkeys error:", e)


APPKEY_PAUSED_TEXT = "⛔️ کلید اندروید تا اطلاع ثانوی متوقف است."


def appkey_enabled():
    return bool(sys_cfg.get("appkey_enabled", False))


def new_appkey():
    return secrets.token_urlsafe(18)


def get_appkey(uid):
    return get_extra(uid).get("appkey")


def set_appkey(uid, key):
    uid = int(uid)
    e = get_extra(uid)
    old = e.get("appkey")
    if old and old in appkeys:
        appkeys.pop(old, None)
    e["appkey"] = key
    appkeys[key] = uid
    save_extra()
    save_appkeys()


def ensure_appkey(uid):
    uid = int(uid)
    e = get_extra(uid)
    if not e.get("appkey"):
        set_appkey(uid, new_appkey())
    return e["appkey"]


def app_lookup(key):
    if not appkey_enabled():
        return None, "invalid"
    uid = appkeys.get(key)
    if uid is None:
        return None, "invalid"
    if not has_sub(uid):
        return uid, "expired"
    return uid, None


def is_active_agent(uid):
    a = agents_cfg.get(int(uid))
    return bool(a and a.get("enabled") and a.get("expires", 0) > time.time())


def has_sub(uid):
    uid = int(uid)
    return (uid == ADMIN_ID and ADMIN_ID != 0) or subs.get(uid, {}).get("expires", 0) > time.time()


def add_days(uid, days):
    uid = int(uid)
    s = subs.setdefault(uid, {})
    s["expires"] = max(float(s.get("expires", 0) or 0), time.time()) + float(days) * 86400.0
    s["warned"] = False
    save_subs()


def left_text(uid):
    uid = int(uid)
    if uid == ADMIN_ID and ADMIN_ID != 0:
        return "نامحدود (ادمین)"
    sec = float(subs.get(uid, {}).get("expires", 0) or 0) - time.time()
    if sec <= 0:
        return "تمام شده"
    if sec < 86400:
        return f"{int(sec // 3600)} ساعت و {int(sec % 3600 // 60)} دقیقه"
    return f"{int(sec // 86400)} روز و {int(sec % 86400 // 3600)} ساعت"


def price_text(p):
    return f"{int(p):,}"


def parse_hhmm(raw):
    m = re.match(r"^(\d{1,2}):(\d{2})$", (raw or "").strip())
    if not m:
        return None
    hh, mm = int(m.group(1)), int(m.group(2))
    if not (0 <= hh <= 23 and 0 <= mm <= 59):
        return None
    return f"{hh:02d}:{mm:02d}"


def is_in_tehran_window(start_str, end_str, now_dt=None):
    s_norm = parse_hhmm(start_str) or "23:30"
    e_norm = parse_hhmm(end_str) or "07:30"
    now = now_dt or datetime.now(TEHRAN)
    cur_min = now.hour * 60 + now.minute
    sh, sm = map(int, s_norm.split(":"))
    eh, em = map(int, e_norm.split(":"))
    s_min = sh * 60 + sm
    e_min = eh * 60 + em
    if s_min == e_min:
        return True
    if s_min < e_min:
        return s_min <= cur_min < e_min
    return cur_min >= s_min or cur_min < e_min


PLUS_HELP = (
    "✨ **VoltNet Plus (آفلاین)**\n\n"
    "`.pass 16` ← ساخت رمز قوی (می‌ره Saved Messages)\n"
    "`.hash متن` / `.b64 enc|dec متن`\n"
    "`.countdown 2027-03-21 عنوان` ← شمارش معکوس\n"
    "`.sd 10 متن` ← پیامی که بعد ۱۰ ثانیه خودش پاک می‌شه\n"
    "`.todo add|done|del|clear|list` ← لیست کارها\n"
    "`.pick الف | ب | ج` ← انتخاب تصادفی\n"
    "`.hack نام` ← انیمیشن شوخی\n"
    "`.me` ← سکه و اشتراک من"
)

HELP = (
    "🤖 **راهنمای VoltNet Self**\n\n"
    "`.help` ← همین راهنما\n"
    "`.plus` ← راهنمای قابلیت‌های VoltNet Plus\n"
    "`.cool` ← دستورهای خفن\n"
    "`.ping` ← سرعت پاسخ\n"
    "`.watch add کلمه` / `.watch del کلمه` / `.watch list` / `.watch on` / `.watch off` ← شنود کلمه و ارسال گزارش در Saved Messages\n"
    "`.night set 23:30 07:30 متن` ← تنظیم حالت شب به وقت تهران\n"
    "`.night on` / `.night off` / `.night status` ← وضعیت و کنترل حالت شب\n"
    "`.mention on متن` / `.mention off` ← پاسخ خودکار به منشن یا ریپلای در گروه\n"
    "`.online on` / `.online off` ← آنلاین داشتن همیشگی\n"
    "`.seen on` / `.seen off` ← سین خودکار پیوی\n"
    "`.pvlock on` / `.pvlock off` ← قفل پیوی برای همه (اخطار اول، بن در پیام دوم)\n"
    "`.pvlock allow آیدی` / `.pvlock disallow آیدی` ← مدیریت کاربران استثنا (یا ریپلای در پیوی)\n"
    "`.pvlock allowlist` / `.pvlock reset آیدی` ← لیست استثنا / پاک کردن اخطار\n"
    "`.antispam on` / `.antispam off` ← ضداسپم و ضدلینک پیوی (اخطار و بلاک خودکار)\n"
    "`.clock on` / `.clock off` ← ساعت کنار فامیلی (وقت تهران)\n"
    "`.clock font` / `.clock font 5` ← فونت رقم‌های ساعت\n"
    "`.bio on متن` / `.bio off` ← ساعت زنده در بیو\n"
    "`.antidel on` / `.antidel off` ← ثبت پیام‌های پاک‌شده و ویرایش‌شده در Saved Messages\n"
    "`.reply add کلمه پاسخ` / `.reply del کلمه` / `.reply list` ← پاسخ خودکار به کلمه\n"
    "`.sn add کلید متن` / `.sn کلید` / `.sn list` / `.sn del کلید` ← متن‌های آماده سریع\n"
    "`.afk دلیل` / `.back` ← منشی خودکار در پیوی\n"
    "`.font متن` ← فونت‌های شیک (انگلیسی)\n"
    "`.type متن` ← تایپ شدن حرف‌به‌حرف\n"
    "`.del 5` / `.clean 5` ← پاک کردن ۵ پیام آخر خودت\n"
    "`.save` ← ریپلای روی پیام، ذخیره در Saved Messages\n"
    "`.calc 2+2*5` ← ماشین‌حساب\n"
    "`.id` / `.info` ← آیدی و اطلاعات کاربر (ریپلای کن)\n"
    "`.tts متن` ← تبدیل متن به پیام صوتی\n\n"
    "⚙️ **کارهای خودکار**\n"
    "`.auto set fish /fish 600` ← تعریف کار (اسم، دستور، هر چند ثانیه)\n"
    "`.auto fish on [@گروه]` / `.auto fish off`\n"
    "`.auto list` / `.auto del fish`\n\n"
    "🧮 **محاسبه و زمان**\n"
    "`.unit 10 km mile` ← تبدیل واحد (طول/وزن/دما: c f k)\n"
    "`.date` ← تاریخ شمسی و میلادی امروز\n"
    "`.time london` ← ساعت جهانی یک شهر\n\n"
    "🧰 **ابزار و سرگرمی**\n"
    "`.qr متن یا لینک` ← ساخت تصویر QR\n"
    "`.dice` / `.roll 100` / `.flip` ← تاس، شانس، شیر یا خط\n"
    "`.note add متن` / `.note list` / `.note del شماره` ← یادداشت\n"
    "`.remind 10 متن` ← یادآوری بعد از چند دقیقه\n"
    "`.sched 21:30 متن` ← ارسال برنامه‌ریزی‌شدهٔ یک‌بار\n\n"
    "👮 **مدیریت گروه** (نیاز به دسترسی ادمین دارد)\n"
    "`.ban` / `.unban` / `.mute` / `.unmute` ← ریپلای روی پیام فرد\n"
    "`.pin` ← ریپلای و سنجاق کردن\n"
    "`.purge 20` ← پاک کردن ۲۰ پیام اخیر گروه\n"
    "`.welcome on متن` / `.welcome off` ← خوش‌آمدگویی به عضو جدید\n"
    "`.stats` ← تعداد پیام‌های ثبت‌شده در این چت\n\n"
    "🔐 **امنیت و بکاپ**\n"
    "`.sessions` ← لیست نشست‌های فعال حساب\n"
    "`.endsessions` ← بستن همهٔ نشست‌های دیگر\n"
    "`.backup` ← فرستادن بکاپ تنظیمات به Saved Messages\n\n"
    "🔥 **قابلیت‌های ویژه جدید**\n"
    "`.ghost on` / `.ghost off` ← حالت روح (خواندن بدون تیک دوم)\n"
    "`.savesd on` / `.savesd off` ← ذخیره مخفی عکس/ویدیو تایم‌دار (بمبی) در Saved\n"
    "`.action typing|voice|game|off` ← اکشن زنده جعلی در چت\n"
    "`.tr fa متن` (یا ریپلای روی پیام) ← مترجم فوری\n"
    "`.gprotect on` / `.gprotect off` ← قفل لینک و فوروارد در گروه\n"
    "`.whois` ← اطلاعات کامل پروفایل (ریپلای)\n"
    "`.history` ← تاریخچه تغییر نام و یوزرنیم کاربر (ریپلای)\n"
    "`.antidel media on|off` ← ضدحذف کامل (عکس/فایل پاک‌شده هم برات میاد)\n"
    "`.autotr on fa` / `.autotr off` ← ترجمه خودکار پیام‌های پیوی\n"
    "`.daily 09:00 متن` / `.daily list` / `.daily del 1` ← پیام روزانه تکرارشونده\n\n"
    "🧩 **دستور اختصاصی**\n"
    "`.cmd add سلام متن‌پاسخ` ← ساخت دستور خودت\n"
    "`.cmd list` / `.cmd del سلام`"
)

FONTS = [
    (0x1D400, 0x1D41A), (0x1D670, 0x1D68A), (0x1D56C, 0x1D586),
    (0x1D5D4, 0x1D5EE), (0x1D608, 0x1D622), (0x24B6, 0x24D0), (0xFF21, 0xFF41),
]


def make_font(text, upper, lower):
    out = []
    for ch in text:
        if "A" <= ch <= "Z":
            out.append(chr(upper + ord(ch) - 65))
        elif "a" <= ch <= "z":
            out.append(chr(lower + ord(ch) - 97))
        else:
            out.append(ch)
    return "".join(out)


def _seq(start):
    return "".join(chr(start + i) for i in range(10))


DIGIT_FONTS = {
    1: "0123456789", 2: _seq(0x1D7CE), 3: _seq(0x1D7D8), 4: _seq(0x1D7E2),
    5: _seq(0x1D7EC), 6: _seq(0x1D7F6), 7: _seq(0xFF10), 8: _seq(0x06F0),
    9: "⓪①②③④⑤⑥⑦⑧⑨", 10: _seq(0x2080), 11: "⁰¹²³⁴⁵⁶⁷⁸⁹",
}


def fmt_time(dt, font=1):
    digits = DIGIT_FONTS.get(font, DIGIT_FONTS[1])
    return "".join(digits[int(ch)] if ch.isdigit() else ch for ch in dt.strftime("%H:%M"))


OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg,
}


def safe_eval(node):
    if isinstance(node, ast.Expression):
        return safe_eval(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = safe_eval(node.left), safe_eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("big")
        if isinstance(node.op, (ast.Div, ast.Mod)) and right == 0:
            raise ZeroDivisionError("zero")
        return OPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](safe_eval(node.operand))
    raise ValueError("bad")


def make_qr(url):
    if not qrcode:
        return None
    try:
        bio = io.BytesIO()
        qrcode.make(url).save(bio, "PNG")
        bio.seek(0)
        bio.name = "qr.png"
        return bio
    except Exception as e:
        print("qr error:", e)
        return None


JALALI_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]


def jalali_str(dt):
    if not jdatetime:
        return "❌ ماژول jdatetime نصب نیست."
    j = jdatetime.date.fromgregorian(day=dt.day, month=dt.month, year=dt.year)
    return f"{j.day} {JALALI_MONTHS[j.month - 1]} {j.year}"


CITY_TZ = {
    "تهران": "Asia/Tehran", "tehran": "Asia/Tehran",
    "لندن": "Europe/London", "london": "Europe/London",
    "نیویورک": "America/New_York", "newyork": "America/New_York", "new york": "America/New_York",
    "توکیو": "Asia/Tokyo", "tokyo": "Asia/Tokyo",
    "دبی": "Asia/Dubai", "dubai": "Asia/Dubai",
    "استانبول": "Europe/Istanbul", "istanbul": "Europe/Istanbul",
    "مسکو": "Europe/Moscow", "moscow": "Europe/Moscow",
    "پاریس": "Europe/Paris", "paris": "Europe/Paris",
    "برلین": "Europe/Berlin", "berlin": "Europe/Berlin",
    "سیدنی": "Australia/Sydney", "sydney": "Australia/Sydney",
    "پکن": "Asia/Shanghai", "beijing": "Asia/Shanghai",
    "دهلی": "Asia/Kolkata", "delhi": "Asia/Kolkata",
}

UNIT_FACTORS = {
    "m": 1.0, "متر": 1.0, "km": 1000.0, "کیلومتر": 1000.0, "cm": 0.01, "سانتی متر": 0.01,
    "mm": 0.001, "mile": 1609.344, "مایل": 1609.344, "yard": 0.9144, "foot": 0.3048,
    "ft": 0.3048, "inch": 0.0254,
    "kg": 1.0, "کیلوگرم": 1.0, "g": 0.001, "گرم": 0.001, "lb": 0.453592, "پوند": 0.453592,
    "oz": 0.0283495,
}
UNIT_GROUPS = [
    {"m", "متر", "km", "کیلومتر", "cm", "سانتی متر", "mm", "mile", "مایل", "yard", "foot", "ft", "inch"},
    {"kg", "کیلوگرم", "g", "گرم", "lb", "پوند", "oz"},
]


def convert_unit(value, f, t):
    f, t = f.lower(), t.lower()
    if f in ("c", "f", "k") and t in ("c", "f", "k"):
        if f == "c":
            celsius = value
        elif f == "f":
            celsius = (value - 32) * 5 / 9
        else:
            celsius = value - 273.15
        if t == "c":
            return celsius
        if t == "f":
            return celsius * 9 / 5 + 32
        return celsius + 273.15
    if f not in UNIT_FACTORS or t not in UNIT_FACTORS:
        raise ValueError("unknown unit")
    if not any(f in g and t in g for g in UNIT_GROUPS):
        raise ValueError("incompatible units")
    return value * UNIT_FACTORS[f] / UNIT_FACTORS[t]


CMD_RE = r"^\.(\w+)(?:\s+([\s\S]+))?$"
SPAM_LINK_RE = re.compile(r"(https?://|t\.me/|@\w{4,})", re.IGNORECASE)


# ============ نمایندگی، برندینگ و ابزارهای مشترک ============
CUR_AGENT = contextvars.ContextVar("cur_agent", default=0)  # 0 = ربات اصلی
brand_prompts = {}
decided_receipts = set()

AGENT_TRIAL_HOURS = float(os.environ.get("AGENT_TRIAL_HOURS", "1"))

DEFAULT_AGENT_PLANS = [
    {"days": 7, "coins": 200},
    {"days": 30, "coins": 600},
    {"days": 90, "coins": 1500},
]

# دستورهایی که فقط در ربات اصلی هستند
MAIN_ONLY_HANDLERS = {
    "on_shopadmin_cmd", "on_admin_shop_input", "on_broadcast_cmd", "on_admin_stats_cmd",
    "on_setgamegroup", "on_addcoins", "on_setmainbot", "on_setlog", "on_users", "on_add",
    "on_addagent", "on_agents", "on_setcommission", "on_setbottoken", "on_backupall",
    "on_restoreall", "on_appkeytoggle", "on_setwheel", "on_agentprice", "on_agent_plans_cb",
}


def agent_id_of(client):
    for aid, c in agent_clients.items():
        if c is client:
            return aid
    return 0


def cur_bot():
    return agent_clients.get(CUR_AGENT.get()) or bot


def owner_id():
    return CUR_AGENT.get() or ADMIN_ID


def home_agent(uid):
    return int(sys_cfg.get("user_home", {}).get(str(uid), 0))


def set_home(uid, aid):
    homes = sys_cfg.setdefault("user_home", {})
    if int(homes.get(str(uid), 0)) != int(aid):
        homes[str(uid)] = int(aid)
        save_sys_cfg()


def bot_for(uid):
    """رباتی که کاربر از آن استفاده می‌کند"""
    return agent_clients.get(home_agent(uid)) or bot


def agent_brand(aid=None):
    aid = CUR_AGENT.get() if aid is None else aid
    return agents_cfg.get(aid, {}).get("brand", {}) if aid else {}


def brand(text, aid=None):
    name = agent_brand(aid).get("name")
    return text.replace("VoltNet", name) if name else text


def start_text():
    return agent_brand().get("start") or brand(START_TEXT)


def pack_price(p):
    aid = CUR_AGENT.get()
    if aid:
        return int(agents_cfg.get(aid, {}).get("prices", {}).get(p["id"], p["price"]))
    return int(p["price"])


def miniapp_sig(uid):
    return hmac.new(BOT_TOKEN.encode(), f"miniapp:{int(uid)}".encode(), hashlib.sha256).hexdigest()[:32]


def get_agent_plans():
    plans = sys_cfg.get("agent_plans")
    if not isinstance(plans, list) or not plans:
        sys_cfg["agent_plans"] = [dict(x) for x in DEFAULT_AGENT_PLANS]
        save_sys_cfg()
    return sys_cfg["agent_plans"]


async def activate_agent(uid, days):
    uid = int(uid)
    a = agents_cfg.setdefault(
        uid, {"commission": 20, "sales": [], "token": None, "card_num": "", "card_owner": ""}
    )
    a["enabled"] = True
    a["expires"] = max(float(a.get("expires", 0) or 0), time.time()) + float(days) * 86400.0
    a["warned"] = False
    save_agents()
    if a.get("token") and uid not in agent_clients:
        await start_agent_bot(uid)


def game_group_for(client):
    aid = agent_id_of(client)
    if not aid:
        return get_game_group()
    return agents_cfg.get(aid, {}).get("game_group")


# ============ دستورهای خفن ============
COOL_HELP = (
    "😎 **دستورهای خفن**\n\n"
    "`.anim heart` / `moon` / `clock` / `load` / `earth` ← انیمیشن\n"
    "`.matrix` ← بارش ماتریکس\n"
    "`.sys` ← وضعیت سرور و مدت روشن بودن\n"
    "`.uuid` ← ساخت شناسه یکتا\n"
    "`.morse enc|dec متن` ← کد مورس (انگلیسی)\n"
    "`.bin enc|dec متن` ← تبدیل به باینری\n"
    "`.reverse متن` ← برعکس کردن متن\n"
    "`.count متن` (یا ریپلای) ← شمارش حروف و کلمات"
)
BOOT_TIME = time.time()
MORSE = dict(zip(
    "abcdefghijklmnopqrstuvwxyz0123456789",
    (".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - "
     "..- ...- .-- -..- -.-- --.. ----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.").split(),
))
ANIMS = {
    "heart": "❤️🧡💛💚💙💜🤍❤️",
    "moon": "🌑🌒🌓🌔🌕🌖🌗🌘",
    "clock": "🕐🕑🕒🕓🕔🕕🕖🕗🕘🕙🕚🕛",
    "earth": "🌍🌎🌏🌍🌎🌏",
}


async def run_cool_cmd(userself, event, cmd, arg):
    if cmd == "cool":
        await event.edit(COOL_HELP)
    elif cmd == "anim":
        kind = arg.lower() or "heart"
        if kind == "load":
            frames = [f"`[{'█' * i}{'░' * (10 - i)}]` {i * 10}%" for i in range(11)]
        else:
            frames = list(ANIMS.get(kind, ANIMS["heart"]))
            frames = [f for f in frames if f != "\ufe0f"]
        for frame in frames:
            await event.edit(frame)
            await asyncio.sleep(0.7)
    elif cmd == "matrix":
        for _ in range(8):
            rows = [" ".join(random.choice("01") for _ in range(12)) for _ in range(6)]
            await event.edit("`" + "\n".join(rows) + "`")
            await asyncio.sleep(0.8)
    elif cmd == "sys":
        up = int(time.time() - BOOT_TIME)
        await event.edit(
            f"🖥 **وضعیت سرور**\n⏱ روشن: `{up // 86400}d {up % 86400 // 3600}h {up % 3600 // 60}m`\n"
            f"🐍 پایتون: `{sys.version.split()[0]}`\n💻 سیستم: `{sys.platform}`"
        )
    elif cmd == "uuid":
        await event.edit(f"`{uuid.uuid4()}`")
    elif cmd in ("morse", "bin"):
        parts = arg.split(maxsplit=1)
        if len(parts) != 2 or parts[0] not in ("enc", "dec"):
            await userself.flash(event, f"بنویس: `.{cmd} enc متن` یا `.{cmd} dec کد`", 5)
            return
        mode, text = parts
        try:
            if cmd == "bin":
                if mode == "enc":
                    out = " ".join(f"{b:08b}" for b in text.encode())
                else:
                    out = bytes(int(x, 2) for x in text.split()).decode("utf-8", "replace")
            elif mode == "enc":
                out = " ".join("/" if c == " " else MORSE.get(c, "?") for c in text.lower())
            else:
                back = {v: k for k, v in MORSE.items()}
                out = "".join(" " if x == "/" else back.get(x, "?") for x in text.split())
            await event.edit(f"`{out[:4000]}`")
        except ValueError:
            await event.edit("❌ ورودی معتبر نیست.")
    elif cmd == "reverse":
        await event.edit(arg[::-1] or "بنویس: `.reverse متن`")
    elif cmd == "count":
        text = arg
        if not text:
            rep = await event.get_reply_message()
            text = (rep.raw_text or "") if rep else ""
        await event.edit(f"🔢 حروف: `{len(text)}` | کلمه: `{len(text.split())}` | خط: `{len(text.splitlines())}`")


COOL_CMDS = {"cool", "anim", "matrix", "sys", "uuid", "morse", "bin", "reverse", "count"}


# ============ خرید نمایندگی با سکه (ربات اصلی) ============
@bot.on(events.CallbackQuery(pattern=r"^ag:"))
async def on_agent_plans_cb(event):
    uid = event.sender_id
    parts = event.data.decode().split(":")
    plans = get_agent_plans()
    await event.answer()
    if parts[1] == "plans":
        rows = [
            [Button.inline(f"🧑‍💼 {p['days']} روز — {p['coins']:,} سکه", f"ag:buy:{p['days']}".encode())]
            for p in plans
        ]
        rows.append([Button.inline("🪙 خرید سکه", b"buycoins")])
        await event.respond(
            "🧑‍💼 **ربات نمایندگی با برند خودت**\n"
            "تا وقتی روزهای نمایندگی‌ات تموم نشده، رباتت روشنه.\n"
            f"🪙 موجودی تو: **{coins_text(uid)}**",
            buttons=rows,
        )
        return
    plan = next((p for p in plans if str(p["days"]) == parts[2]), None)
    if not plan:
        return
    if not (uid == ADMIN_ID and ADMIN_ID != 0) and get_coins(uid) < plan["coins"]:
        await event.respond("❌ سکه‌ات کافی نیست.", buttons=[[Button.inline("🪙 خرید سکه", b"buycoins")]])
        return
    add_coins(uid, -plan["coins"])
    await activate_agent(uid, plan["days"])
    await send_purchase_log("خرید نمایندگی", uid, f"نمایندگی {plan['days']} روزه", f"{plan['coins']:,} سکه")
    await event.respond(
        f"🎉 نمایندگی {plan['days']} روزه فعال شد!\n\n"
        "۱) توی @BotFather یه ربات بساز و توکنش رو بگیر.\n"
        "۲) همین‌جا بفرست: `/setbottoken توکن`\n"
        "۳) وارد ربات خودت شو، `/start` و بعد `/brand` بزن."
    )


@bot.on(events.NewMessage(pattern=r"^/agentprice(?:\s+(\d+)\s+(\d+))?$", func=lambda e: e.is_private))
async def on_agentprice(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    plans = get_agent_plans()
    days, coins = event.pattern_match.group(1), event.pattern_match.group(2)
    if days:
        plans[:] = [p for p in plans if p["days"] != int(days)]
        if int(coins) > 0:
            plans.append({"days": int(days), "coins": int(coins)})
        plans.sort(key=lambda p: p["days"])
        save_sys_cfg()
    body = "\n".join(f"• {p['days']} روز = {p['coins']:,} سکه" for p in plans)
    await event.respond(f"🧑‍💼 **قیمت نمایندگی**\n{body}\n\nتغییر: `/agentprice 30 600` (سکه 0 = حذف)")


# ============ تنظیم گروه گزارش / بازی از داخل خود گروه ============
@bot.on(events.NewMessage(pattern=r"^/(setlog|setgame)(@\w+)?(\s+off)?$", func=lambda e: e.is_group))
async def on_group_setup(event):
    aid = CUR_AGENT.get()
    if not event.sender_id or event.sender_id != (aid or ADMIN_ID):
        return
    kind = event.pattern_match.group(1).lower()
    value = None if event.pattern_match.group(3) else event.chat_id
    if aid:
        agents_cfg[aid]["log" if kind == "setlog" else "game_group"] = value
        save_agents()
    else:
        sys_cfg["log_channel" if kind == "setlog" else "game_group"] = value
        save_sys_cfg()
    what = "گزارش خرید" if kind == "setlog" else "بازی"
    await event.reply(f"✅ این گروه برای {what} تنظیم شد." if value else f"⚪ گروه {what} خاموش شد.")


# ============ پنل برند نماینده ============
BRAND_FIELDS = {
    "name": ("🏷 اسم برند", "اسم برند جدید رو بفرست (حداکثر ۳۲ حرف):"),
    "start": ("👋 متن شروع", "متنی که بعد از /start نشون داده می‌شه رو بفرست:"),
    "pay": ("💳 توضیح پرداخت", "توضیحی که زیر شماره کارت می‌آد رو بفرست:"),
    "trial": ("🎁 متن تست", "متنی که بعد از گرفتن تست نشون داده می‌شه رو بفرست:"),
    "activated": ("✅ متن فعال‌سازی", "متنی که بعد از فعال شدن اشتراک فرستاده می‌شه رو بفرست:"),
    "support": ("☎️ پشتیبانی", "یوزرنیم پشتیبانی رو بفرست (مثلاً @myid):"),
}


def brand_buttons():
    rows, keys = [], list(BRAND_FIELDS)
    for i in range(0, len(keys), 2):
        rows.append([Button.inline(BRAND_FIELDS[k][0], f"br:set:{k}".encode()) for k in keys[i:i + 2]])
    rows += [
        [Button.inline("💳 شماره کارت", b"br:set:card"), Button.inline("💰 قیمت سکه", b"br:prices")],
        [Button.inline("📣 پیام همگانی", b"br:set:cast"), Button.inline("📊 آمار", b"br:stats")],
        [Button.inline("♻️ برگشت متن‌ها به حالت اول", b"br:reset")],
    ]
    return rows


def is_brand_owner(event):
    aid = agent_id_of(event.client)
    return bool(aid and event.sender_id == aid)


@bot.on(events.NewMessage(pattern=r"^/brand$", func=lambda e: e.is_private and is_brand_owner(e)))
async def on_brand_cmd(event):
    await event.respond(
        "🎨 **مدیریت ربات من**\n"
        f"🪙 موجودی برای فروش: **{coins_text(event.sender_id)}**\n\n"
        "گروه گزارش خرید: ربات رو ادمین گروه کن و تو گروه `/setlog` بزن.\n"
        "گروه بازی: تو گروه `/setgame` بزن.",
        buttons=brand_buttons(),
    )


@bot.on(events.CallbackQuery(pattern=r"^br:"))
async def on_brand_cb(event):
    if not is_brand_owner(event):
        await event.answer("فقط مدیر این ربات", alert=True)
        return
    await event.answer()
    aid = event.sender_id
    a = agents_cfg[aid]
    parts = event.data.decode().split(":")
    action = parts[1]
    if action == "home":
        await on_brand_cmd(event)
    elif action == "set":
        key = parts[2]
        brand_prompts[aid] = key
        if key == "card":
            ask = "شماره کارت و اسم صاحب کارت رو بفرست:\n`6037000000000000 علی رضایی`"
        elif key == "cast":
            ask = "متن پیام همگانی رو بفرست:"
        else:
            ask = BRAND_FIELDS[key][1]
        await event.respond(ask + "\n\nانصراف: /cancel")
    elif action == "prices":
        rows = [
            [Button.inline(f"{p['name']} — {pack_price(p):,} تومان", f"br:price:{p['id']}".encode())]
            for p in get_coin_packs()
        ]
        await event.respond("کدوم بسته؟", buttons=rows)
    elif action == "price":
        brand_prompts[aid] = "price:" + parts[2]
        await event.respond("قیمت جدید به تومان (فقط عدد):")
    elif action == "stats":
        users = [u for u, h in sys_cfg.get("user_home", {}).items() if int(h) == aid]
        sales = a.get("sales", [])
        await event.respond(
            f"📊 کاربران: {len(users)}\n🟢 سلف روشن: {sum(1 for u in users if int(u) in selves)}\n"
            f"🧾 فروش: {len(sales)} مورد — {sum(s.get('amount', 0) for s in sales):,} تومان\n"
            f"🪙 موجودی: {coins_text(aid)}\n"
            f"⏳ نمایندگی: {max(0, int((a.get('expires', 0) - time.time()) // 86400))} روز مونده"
        )
    elif action == "reset":
        a["brand"] = {}
        save_agents()
        await event.respond("✅ متن‌ها به حالت اول برگشت.")


@bot.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id in brand_prompts and is_brand_owner(e)))
async def on_brand_input(event):
    text = (event.raw_text or "").strip()
    if not text or text.startswith("/"):
        return
    aid = event.sender_id
    key = brand_prompts.pop(aid, None)
    a = agents_cfg.get(aid)
    if not key or a is None:
        return
    if key == "card":
        parts = text.split(maxsplit=1)
        if len(parts) != 2:
            await event.respond("❌ شماره کارت، فاصله، اسم صاحب کارت.", buttons=brand_buttons())
            return
        a["card_num"], a["card_owner"] = parts
    elif key.startswith("price:"):
        value = norm_digits(text).replace(",", "")
        if not value.isdigit():
            await event.respond("❌ فقط عدد بفرست.", buttons=brand_buttons())
            return
        a.setdefault("prices", {})[key.split(":", 1)[1]] = int(value)
    elif key == "cast":
        ok = 0
        for u, h in list(sys_cfg.get("user_home", {}).items()):
            if int(h) != aid:
                continue
            try:
                await event.client.send_message(int(u), text)
                ok += 1
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
            except Exception:
                pass
            await asyncio.sleep(0.1)
        await event.respond(f"📣 برای {ok} نفر فرستاده شد.", buttons=brand_buttons())
        return
    else:
        a.setdefault("brand", {})[key] = text[:32] if key == "name" else text[:3000]
    save_agents()
    await event.respond("✅ ذخیره شد.", buttons=brand_buttons())


TR_LANGS = {"fa", "en", "ar", "tr", "ru", "de", "fr", "es"}


def daily_add(s, hhmm, text, chat_raw, chat_id):
    hhmm = norm_digits((hhmm or "").strip())
    m = re.fullmatch(r"(\d{1,2}):(\d{2})", hhmm)
    if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
        return False, "ساعت اشتباهه، مثل 09:30 بنویس"
    text = (text or "").strip()
    if not text:
        return False, "متن خالیه"
    lst = s.extra.setdefault("daily", [])
    if len(lst) >= 20:
        return False, "حداکثر ۲۰ پیام روزانه"
    t = f"{int(m.group(1)):02d}:{m.group(2)}"
    now = datetime.now(TEHRAN)
    passed = (now.hour * 60 + now.minute) >= int(m.group(1)) * 60 + int(m.group(2))
    lst.append({"time": t, "text": text[:1000], "chat": chat_raw or "me", "chat_id": chat_id or "me",
                "last": now.strftime("%Y-%m-%d") if passed else ""})
    save_extra()
    return True, f"✅ هر روز ساعت {t} ارسال می‌شه"


class UserSelf:
    def __init__(self, client, uid):
        self.c = client
        self.uid = int(uid)
        self.tasks = auto_cfg.setdefault(self.uid, {})
        self.auto_handles = {}
        self.clock_cfg = clock_cfg.setdefault(self.uid, {"enabled": False, "font": 1, "base": ""})
        self.clock_task = None
        self.bio_task = None
        self.online_task = None
        self.afk = None
        self.afk_since = 0
        self.replied = set()
        self.night_replied = set()
        self.mention_replied = set()
        self.extra = get_extra(self.uid)
        self.extra.setdefault("pv_warned", [])
        self.extra.setdefault("pv_allow", [])
        self.extra.setdefault("snippets", {})
        self.extra.setdefault("todo", [])
        self.extra.setdefault("watch_words", [])
        self.extra.setdefault("watch_enabled", True)
        self.extra.setdefault("antispam_pv", False)
        self.extra.setdefault("night_mode", {
            "enabled": False,
            "start": "23:30",
            "end": "07:30",
            "message": "من در حال استراحت هستم 🌙 بعداً پیامتو می‌بینم و جواب می‌دم.",
        })
        self.extra.setdefault("mention_reply", {
            "enabled": False,
            "message": "الان در دسترس نیستم، پیامتو دیدم و بعداً جواب می‌دم.",
        })
        self.extra.setdefault("ghost_mode", False)
        self.extra.setdefault("ghost_pv_users", [])
        self.extra.setdefault("save_sd", True)
        self.extra.setdefault("gprotect", {})
        self.extra.setdefault("name_history", {})
        self.extra.setdefault("antidel_media", False)
        self.extra.setdefault("autotr", {"enabled": False, "lang": "fa"})
        self.extra.setdefault("daily", [])
        self.media_dir = os.path.join(DATA_DIR, "media_cache", str(uid))
        shutil.rmtree(self.media_dir, ignore_errors=True)
        self.last_tr = 0.0
        self.msg_cache = {}
        self.pv_msg_times = {}
        self.pv_spam_warned = set()
        self.fake_action_task = None
        self.fake_action_target = None

        client.add_event_handler(self.on_cmd, events.NewMessage(outgoing=True, pattern=CMD_RE))
        client.add_event_handler(self.on_incoming, events.NewMessage(incoming=True))
        client.add_event_handler(self.on_msg_edited, events.MessageEdited(incoming=True))
        client.add_event_handler(self.on_msg_deleted, events.MessageDeleted)
        client.add_event_handler(self.on_chat_join, events.ChatAction)
        self.misc_task = asyncio.create_task(self.misc_loop())

        for name, t in list(self.tasks.items()):
            if t.get("enabled") and t.get("chat"):
                self.start_auto(name)
        if self.clock_cfg.get("enabled"):
            self.start_clock()
        if self.extra.get("bio_clock", {}).get("enabled"):
            self.start_bio_clock()
        if self.extra.get("always_online"):
            self.start_online()

    async def stop(self):
        for task in (self.clock_task, self.bio_task, self.online_task, getattr(self, "misc_task", None), getattr(self, "fake_action_task", None)):
            if task and not task.done():
                task.cancel()
        self.clock_task = None
        self.bio_task = None
        self.online_task = None
        self.misc_task = None
        for h in list(self.auto_handles.values()):
            if h and not h.done():
                h.cancel()
        self.auto_handles.clear()
        shutil.rmtree(getattr(self, "media_dir", "") or "/nonexistent", ignore_errors=True)
        try:
            await self.c.disconnect()
        except Exception:
            pass

    async def flash(self, event, text, seconds=3):
        try:
            await event.edit(text)
            await asyncio.sleep(seconds)
            await event.delete()
        except Exception:
            pass

    async def watch_cmd(self, event, arg):
        words = self.extra.setdefault("watch_words", [])
        if "watch_enabled" not in self.extra:
            self.extra["watch_enabled"] = True

        parts = (arg or "").strip().split(maxsplit=1)
        sub = parts[0].lower() if parts else "list"
        rest = parts[1].strip() if len(parts) > 1 else ""

        if sub == "on":
            self.extra["watch_enabled"] = True
            save_extra()
            await self.flash(event, "👂 شنود کلمات روشن شد.")
        elif sub == "off":
            self.extra["watch_enabled"] = False
            save_extra()
            await self.flash(event, "🔇 شنود کلمات خاموش شد.")
        elif sub == "add":
            if not rest:
                await self.flash(event, "❌ بنویس: `.watch add کلمه`", 5)
                return
            w = rest.lower()
            if w not in words:
                words.append(w)
                save_extra()
            await self.flash(event, f"✅ کلمه «`{rest}`» به لیست شنود اضافه شد.")
        elif sub == "del":
            if not rest:
                await self.flash(event, "❌ بنویس: `.watch del کلمه`", 5)
                return
            w = rest.lower()
            if w in words:
                words.remove(w)
                save_extra()
                await self.flash(event, f"🗑 کلمه «`{rest}`» حذف شد.")
            else:
                await self.flash(event, "❌ این کلمه در لیست نیست.", 4)
        else:
            st = "روشن" if self.extra.get("watch_enabled", True) else "خاموش"
            if not words:
                await event.edit(f"👂 وضعیت شنود: **{st}**\nهیچ کلمه‌ای ثبت نشده.\nمثال: `.watch add قیمت`")
            else:
                await event.edit(
                    f"👂 وضعیت شنود: **{st}**\n"
                    "کلمات تحت شنود:\n" + "\n".join(f"• `{w}`" for w in words)
                )

    async def check_watch_words(self, event, txt, sender):
        if not txt or not self.extra.get("watch_enabled", True):
            return
        words = self.extra.get("watch_words", [])
        if not words:
            return
        sid = getattr(sender, "id", None) or event.sender_id
        if not sid or int(sid) == self.uid:
            return

        low = txt.lower()
        matched = [w for w in words if w and w in low]
        if not matched:
            return

        try:
            chat = await event.get_chat()
            chat_title = (
                getattr(chat, "title", None)
                or ((getattr(chat, "first_name", "") or "") + " " + (getattr(chat, "last_name", "") or "")).strip()
                or ("پیوی" if event.is_private else "چت")
            )
            real_chat_id = utils.get_peer_id(chat) if chat else event.chat_id
        except Exception:
            chat_title = "پیوی" if event.is_private else "چت"
            real_chat_id = event.chat_id

        report = (
            f"🚨 **شنود کلمه:** `{', '.join(matched)}`\n"
            f"💬 **چت:** {chat_title}\n"
            f"🆔 **آیدی چت:** `{real_chat_id}`\n"
            f"👤 **آیدی کاربر:** `{sid}`\n"
            f"📝 **متن پیام:**\n{txt[:1000]}"
        )
        try:
            await self.c.send_message("me", report)
        except Exception as e:
            print("watch report error:", e)

    def is_night_active_now(self):
        nm = self.extra.get("night_mode", {})
        if not nm.get("enabled"):
            return False
        return is_in_tehran_window(nm.get("start", "23:30"), nm.get("end", "07:30"))

    async def night_cmd(self, event, arg):
        nm = self.extra.setdefault("night_mode", {
            "enabled": False,
            "start": "23:30",
            "end": "07:30",
            "message": "من در حال استراحت هستم 🌙 بعداً پیامتو می‌بینم و جواب می‌دم.",
        })
        parts = arg.split()
        sub = parts[0].lower() if parts else "status"
        now_tehran = datetime.now(TEHRAN).strftime("%H:%M")

        if sub == "on":
            nm["enabled"] = True
            self.night_replied.clear()
            save_extra()
            await self.flash(
                event,
                f"🌙 حالت شب روشن شد ({nm['start']} تا {nm['end']} به وقت تهران).",
                5,
            )
        elif sub == "off":
            nm["enabled"] = False
            self.night_replied.clear()
            save_extra()
            await self.flash(event, "☀️ حالت شب خاموش شد.", 5)
        elif sub == "set":
            if len(parts) < 3:
                await self.flash(
                    event,
                    "❌ فرمت:\n`.night set 23:30 07:30 در حال استراحت هستم 🌙`",
                    7,
                )
                return
            s_t = parse_hhmm(parts[1])
            e_t = parse_hhmm(parts[2])
            if not s_t or not e_t:
                await self.flash(event, "❌ ساعت‌ها باید به فرمت `HH:MM` باشند (مثلاً `23:30` و `07:30`).", 6)
                return
            nm["start"] = s_t
            nm["end"] = e_t
            m_match = re.match(r"^\s*set\s+\S+\s+\S+(?:\s+([\s\S]+))?$", arg, re.IGNORECASE)
            custom_msg = (m_match.group(1) or "").strip() if m_match else ""
            if custom_msg:
                nm["message"] = custom_msg
            nm["enabled"] = True
            self.night_replied.clear()
            save_extra()
            await self.flash(
                event,
                f"🌙 حالت شب تنظیم و فعال شد:\n⏰ بازه: `{s_t}` تا `{e_t}` (وقت تهران)\n💬 پیام: {nm['message']}",
                7,
            )
        else:
            active_now = "🟢 در حال اجرا" if self.is_night_active_now() else "⚪ خارج از بازه / خاموش"
            await event.edit(
                f"🌙 **وضعیت حالت شب (وقت تهران)**\n"
                f"• وضعیت تنظیم: {'روشن' if nm.get('enabled') else 'خاموش'}\n"
                f"• وضعیت لحظه‌ای: {active_now}\n"
                f"• ساعت فعلی تهران: `{now_tehran}`\n"
                f"• بازه: `{nm.get('start', '23:30')}` تا `{nm.get('end', '07:30')}`\n"
                f"• پیام پاسخ: {nm.get('message')}\n\n"
                "دستورات:\n"
                "`.night set 23:30 07:30 در حال استراحت هستم 🌙`\n"
                "`.night on` / `.night off`"
            )

    def start_online(self):
        if self.online_task and not self.online_task.done():
            self.online_task.cancel()
        self.online_task = asyncio.create_task(self.online_loop())

    async def set_always_online(self, enabled):
        self.extra["always_online"] = bool(enabled)
        save_extra()
        if enabled:
            self.start_online()
        elif self.online_task and not self.online_task.done():
            self.online_task.cancel()
            self.online_task = None

    async def online_loop(self):
        try:
            while self.extra.get("always_online"):
                try:
                    await self.c(functions.account.UpdateStatusRequest(offline=False))
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 5)
                    continue
                except Exception as e:
                    print("always online error:", e)
                await asyncio.sleep(55)
        except asyncio.CancelledError:
            return

    def add_pv_allow(self, target_id):
        tid = int(target_id)
        allow = self.extra.setdefault("pv_allow", [])
        if tid not in allow:
            allow.append(tid)
        warned = self.extra.setdefault("pv_warned", [])
        if tid in warned:
            warned.remove(tid)
        save_extra()

    def remove_pv_allow(self, target_id):
        tid = int(target_id)
        allow = self.extra.setdefault("pv_allow", [])
        if tid in allow:
            allow.remove(tid)
            save_extra()

    def add_ghost_pv(self, target_id):
        tid = int(target_id)
        g_list = self.extra.setdefault("ghost_pv_users", [])
        if tid not in g_list:
            g_list.append(tid)
            save_extra()

    def remove_ghost_pv(self, target_id):
        tid = int(target_id)
        g_list = self.extra.setdefault("ghost_pv_users", [])
        if tid in g_list:
            g_list.remove(tid)
            save_extra()

    def is_ghost_for_pv(self, sender_id, chat_id):
        if self.extra.get("ghost_mode"):
            return True
        g_set = set(int(x) for x in self.extra.get("ghost_pv_users", []))
        return bool((sender_id and int(sender_id) in g_set) or (chat_id and int(chat_id) in g_set))

    async def resolve_pv_target(self, event, raw_arg):
        tok = (raw_arg or "").strip()
        if tok:
            cleaned = re.sub(r"^(https?://)?t\.me/", "", tok).lstrip("@")
            if cleaned.lstrip("-").isdigit():
                return int(cleaned)
            ent = await self.c.get_entity(cleaned)
            return utils.get_peer_id(ent)
        reply = await event.get_reply_message()
        if reply and reply.sender_id:
            return int(reply.sender_id)
        if event.is_private and event.chat_id:
            return int(event.chat_id)
        return None

    def start_clock(self):
        if self.clock_task and not self.clock_task.done():
            self.clock_task.cancel()
        self.clock_task = asyncio.create_task(self.clock_loop())

    async def clock_enable(self):
        me = await self.c.get_me()
        self.clock_cfg["base"] = re.sub(r"\s*🕒.*$", "", me.last_name or "")
        self.clock_cfg["enabled"] = True
        save_clock()
        self.start_clock()

    async def clock_disable(self):
        self.clock_cfg["enabled"] = False
        save_clock()
        if self.clock_task and not self.clock_task.done():
            self.clock_task.cancel()
            self.clock_task = None
        try:
            await self.c(functions.account.UpdateProfileRequest(last_name=self.clock_cfg.get("base", "")))
        except Exception as e:
            print("clock off error:", e)

    async def set_font(self, n):
        if n not in DIGIT_FONTS:
            return
        self.clock_cfg["font"] = n
        save_clock()
        if self.clock_cfg.get("enabled"):
            self.start_clock()

    async def clock_loop(self):
        try:
            while self.clock_cfg.get("enabled"):
                now = datetime.now(TEHRAN)
                suffix = " 🕒 " + fmt_time(now, self.clock_cfg.get("font", 1))
                base = self.clock_cfg.get("base", "")[:max(0, 64 - len(suffix))]
                try:
                    await self.c(functions.account.UpdateProfileRequest(last_name=(base + suffix).strip()))
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 5)
                    continue
                except Exception as e:
                    print("clock error:", e)
                    await asyncio.sleep(60)
                    continue
                await asyncio.sleep(max(1.0, 60 - datetime.now(TEHRAN).second + 0.5))
        except asyncio.CancelledError:
            return

    def start_bio_clock(self):
        if self.bio_task and not self.bio_task.done():
            self.bio_task.cancel()
        self.bio_task = asyncio.create_task(self.bio_loop())

    async def bio_enable(self, base_text=""):
        bcfg = self.extra.setdefault("bio_clock", {"enabled": False, "base": ""})
        if base_text:
            bcfg["base"] = base_text[:50]
        elif not bcfg.get("base"):
            try:
                full = await self.c(functions.users.GetFullUserRequest("me"))
                raw_about = getattr(full.full_user, "about", "") or ""
                bcfg["base"] = re.sub(r"\s*🕒.*$", "", raw_about)[:50]
            except Exception:
                bcfg["base"] = ""
        bcfg["enabled"] = True
        save_extra()
        self.start_bio_clock()

    async def bio_disable(self):
        bcfg = self.extra.setdefault("bio_clock", {"enabled": False, "base": ""})
        bcfg["enabled"] = False
        save_extra()
        if self.bio_task and not self.bio_task.done():
            self.bio_task.cancel()
            self.bio_task = None
        try:
            await self.c(functions.account.UpdateProfileRequest(about=bcfg.get("base", "")[:70]))
        except Exception as e:
            print("bio off error:", e)

    async def bio_loop(self):
        try:
            while self.extra.get("bio_clock", {}).get("enabled"):
                now = datetime.now(TEHRAN)
                suffix = f" 🕒 {now.strftime('%H:%M')}"
                base = self.extra.get("bio_clock", {}).get("base", "")[:max(0, 70 - len(suffix))]
                try:
                    await self.c(functions.account.UpdateProfileRequest(about=(base + suffix).strip()))
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 5)
                    continue
                except Exception as e:
                    print("bio error:", e)
                    await asyncio.sleep(60)
                    continue
                await asyncio.sleep(max(1.0, 60 - datetime.now(TEHRAN).second + 1))
        except asyncio.CancelledError:
            return

    def start_auto(self, name):
        old = self.auto_handles.pop(name, None)
        if old and not old.done():
            old.cancel()
        self.auto_handles[name] = asyncio.create_task(self.auto_loop(name))

    def stop_auto(self, name):
        h = self.auto_handles.pop(name, None)
        if h and not h.done():
            h.cancel()

    async def auto_loop(self, name):
        try:
            await asyncio.sleep(random.uniform(2, 8))
            while True:
                t = self.tasks.get(name)
                if not t or not t.get("enabled") or not t.get("chat"):
                    return
                try:
                    await self.c.send_message(t["chat"], t["text"])
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 2)
                    continue
                except Exception as e:
                    print("auto error:", name, e)
                await asyncio.sleep(max(60, int(t.get("every", 600))) * random.uniform(0.95, 1.15))
        except asyncio.CancelledError:
            return

    async def auto_cmd(self, event, arg):
        parts = arg.split()
        usage = "مثال:\n`.auto set fish /fish 600`\n`.auto fish on`\n`.auto fish off`"

        if not parts or parts[0] == "list":
            if not self.tasks:
                await self.flash(event, "هیچ کاری تعریف نشده.\n" + usage, 8)
                return
            lines = ["⚙️ **کارهای خودکار**"]
            for n, t in self.tasks.items():
                st = "🟢" if t.get("enabled") else "⚪"
                where = "-"
                if t.get("chat"):
                    try:
                        ent = await self.c.get_entity(t["chat"])
                        where = getattr(ent, "title", None) or getattr(ent, "first_name", None) or str(t["chat"])
                    except Exception:
                        where = str(t["chat"])
                lines.append(f"{st} `{n}` ← `{t['text']}` هر {t['every']} ثانیه\n    📍 {where}")
            await event.edit("\n".join(lines))
            return

        if parts[0] == "set":
            if len(parts) < 4 or not parts[-1].isdigit():
                await self.flash(event, "فرمت درست:\n`.auto set اسم دستور ثانیه`\n" + usage, 8)
                return
            name = parts[1].lower()
            every = max(60, int(parts[-1]))
            text = " ".join(parts[2:-1])
            old = self.tasks.get(name, {})
            self.tasks[name] = {"text": text, "every": every, "chat": old.get("chat"), "enabled": False}
            save_auto()
            await self.flash(event, f"✅ کار `{name}` ذخیره شد.\nحالا بنویس: `.auto {name} on`", 6)
            return

        if parts[0] == "del" and len(parts) == 2:
            name = parts[1].lower()
            self.stop_auto(name)
            self.tasks.pop(name, None)
            save_auto()
            await self.flash(event, "🗑 حذف شد")
            return

        name = parts[0].lower()
        action = parts[1].lower() if len(parts) > 1 else ""
        t = self.tasks.get(name)
        if not t:
            await self.flash(event, f"کاری به اسم `{name}` تعریف نشده.\n" + usage, 8)
            return
        if action == "on":
            chat_id, title = event.chat_id, "همین چت"
            if len(parts) > 2:
                target = re.sub(r"^(https?://)?t\.me/", "", parts[2]).lstrip("@")
                try:
                    ent = await self.c.get_entity(int(target) if target.lstrip("-").isdigit() else target)
                    chat_id = utils.get_peer_id(ent)
                    title = getattr(ent, "title", None) or getattr(ent, "first_name", None) or target
                except Exception:
                    await self.flash(
                        event,
                        "❌ این گروه رو پیدا نکردم.\n"
                        "باید عضوش باشی. یوزرنیم گروه یا آیدی عددی‌اش را بنویس، "
                        "یا `.auto " + name + " on` را داخل خود گروه بزن.",
                        8,
                    )
                    return
            t["chat"] = chat_id
            t["enabled"] = True
            save_auto()
            self.start_auto(name)
            await self.flash(event, f"🟢 `{name}` روشن شد\n📍 گروه: {title}", 5)
        elif action == "off":
            t["enabled"] = False
            save_auto()
            self.stop_auto(name)
            await self.flash(event, f"⚪ `{name}` خاموش شد")
        else:
            await self.flash(event, usage, 8)

    async def sn_cmd(self, event, arg):
        sn_map = self.extra.setdefault("snippets", {})
        parts = arg.split(maxsplit=2)
        if not parts or parts[0].lower() == "list":
            if not sn_map:
                await self.flash(event, "متن آماده‌ای ثبت نشده.\nمثال: `.sn add کارت شماره کارت من ...`", 6)
            else:
                await event.edit("📌 **متن‌های آماده**\n" + "\n".join(f"• `{k}`" for k in sn_map))
            return
        sub = parts[0].lower()
        if sub == "add" and len(parts) == 3:
            key = parts[1].lower()
            sn_map[key] = parts[2]
            save_extra()
            await self.flash(event, f"✅ متن آماده `{key}` ذخیره شد.")
        elif sub == "del" and len(parts) >= 2:
            sn_map.pop(parts[1].lower(), None)
            save_extra()
            await self.flash(event, "🗑 متن آماده حذف شد.")
        else:
            key = parts[0].lower()
            val = sn_map.get(key)
            if val:
                await event.edit(val)
            else:
                await self.flash(event, f"❌ کلید `{key}` پیدا نشد.", 4)

    async def c_pass(self, event, arg):
        n = min(max(int(arg) if arg.isdigit() else 16, 8), 64)
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*-_"
        pw = "".join(secrets.choice(alphabet) for _ in range(n))
        await self.c.send_message("me", f"🔑 رمز {n} کاراکتری:\n`{pw}`")
        await self.flash(event, "🔑 رمز ساخته شد و به Saved Messages رفت", 4)

    async def c_hash(self, event, arg):
        if not arg:
            await self.flash(event, "بنویس: `.hash متن`", 4)
            return
        b = arg.encode()
        await event.edit(
            f"#️⃣ **MD5:** `{hashlib.md5(b).hexdigest()}`\n"
            f"**SHA256:** `{hashlib.sha256(b).hexdigest()}`"
        )

    async def c_b64(self, event, arg):
        parts = arg.split(maxsplit=1)
        if len(parts) != 2 or parts[0].lower() not in ("enc", "dec"):
            await self.flash(event, "بنویس: `.b64 enc متن` یا `.b64 dec کد`", 5)
            return
        try:
            if parts[0].lower() == "enc":
                out = base64.b64encode(parts[1].encode()).decode()
            else:
                out = base64.b64decode(parts[1].encode()).decode("utf-8", "replace")
            await event.edit(f"`{out}`")
        except Exception:
            await event.edit("❌ ورودی معتبر نیست.")

    async def c_countdown(self, event, arg):
        m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})\s*(.*)$", arg or "")
        if not m:
            await self.flash(event, "بنویس: `.countdown 2027-03-21 عنوان` (تاریخ میلادی)", 6)
            return
        try:
            d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            await self.flash(event, "❌ تاریخ نامعتبره", 4)
            return
        days = (d - datetime.now(TEHRAN).date()).days
        title = m.group(4).strip() or d.isoformat()
        if days > 0:
            await event.edit(f"⏳ تا **{title}**: `{days}` روز مونده")
        elif days == 0:
            await event.edit(f"🎉 **{title}** امروزه!")
        else:
            await event.edit(f"⌛ **{title}** `{-days}` روز پیش بود")

    async def c_sd(self, event, arg):
        parts = arg.split(maxsplit=1)
        if len(parts) != 2 or not parts[0].isdigit():
            await self.flash(event, "بنویس: `.sd 10 متن` (بعد از ۱۰ ثانیه پاک می‌شه)", 5)
            return
        secs = min(max(int(parts[0]), 1), 3600)
        await event.edit(parts[1])

        async def _kill():
            await asyncio.sleep(secs)
            try:
                await event.delete()
            except Exception:
                pass

        asyncio.create_task(_kill())

    async def c_hack(self, event, arg):
        name = arg or "هدف"
        steps = [
            f"💻 اتصال به {name} ...",
            "🔍 اسکن پورت‌ها ... 20%",
            "🔓 شکستن رمز ... 55%",
            "📡 دریافت اطلاعات ... 85%",
            "✅ تکمیل ... 100%",
        ]
        for s in steps:
            await event.edit(s)
            await asyncio.sleep(0.9)
        await event.edit("😄 شوخی بود! هیچ اتفاقی نیفتاد.")

    async def c_todo(self, event, arg):
        todo = self.extra.setdefault("todo", [])
        parts = arg.split(maxsplit=1)
        sub = parts[0].lower() if parts else "list"
        rest = parts[1] if len(parts) > 1 else ""
        if sub == "add" and rest:
            todo.append({"t": rest, "d": False})
            save_extra()
            await self.flash(event, "✅ به لیست کارها اضافه شد", 3)
            return
        if sub in ("done", "del") and rest.isdigit():
            i = int(rest) - 1
            if 0 <= i < len(todo):
                if sub == "done":
                    todo[i]["d"] = True
                else:
                    todo.pop(i)
                save_extra()
                await self.flash(event, "✅ انجام شد", 3)
            else:
                await self.flash(event, "❌ شماره نامعتبره", 3)
            return
        if sub == "clear":
            self.extra["todo"] = [x for x in todo if not x["d"]]
            save_extra()
            await self.flash(event, "🧹 کارهای انجام‌شده پاک شد", 3)
            return
        if not todo:
            await event.edit("لیست کارهات خالیه.\n`.todo add متن`")
            return
        lines = [f"{'✅' if x['d'] else '⬜️'} {i + 1}. {x['t']}" for i, x in enumerate(todo)]
        await event.edit(
            "📋 **لیست کارها**\n" + "\n".join(lines) +
            "\n\n`.todo add متن` | `.todo done 2` | `.todo del 2` | `.todo clear`"
        )

    async def c_pick(self, event, arg):
        items = [x.strip() for x in (arg.split("|") if "|" in arg else arg.split()) if x.strip()]
        if len(items) < 2:
            await self.flash(event, "بنویس: `.pick پیتزا | کباب | ساندویچ`", 5)
            return
        await event.edit(f"🎯 انتخاب من: **{random.choice(items)}**")

    async def c_me(self, event, arg):
        await event.edit(
            f"🪪 **حساب من**\n🪙 سکه: **{coins_text(self.uid)}**\n⏳ اشتراک: **{left_text(self.uid)}**"
        )

    async def _fake_action_loop(self, chat_id, action_name):
        try:
            while True:
                try:
                    async with self.c.action(chat_id, action_name):
                        await asyncio.sleep(4.5)
                except FloodWaitError as e:
                    await asyncio.sleep(e.seconds + 2)
                except Exception:
                    await asyncio.sleep(5)
        except asyncio.CancelledError:
            return

    async def on_cmd(self, event):
        cmd = event.pattern_match.group(1).lower()
        raw_arg = (event.pattern_match.group(2) or "").strip()
        arg = norm_digits(raw_arg) if cmd in ("pass", "sd", "todo", "del", "clean", "calc", "roll", "note", "remind", "sched", "purge", "clock", "auto", "daily") else raw_arg

        plus_handlers = {
            "pass": self.c_pass,
            "hash": self.c_hash,
            "b64": self.c_b64,
            "countdown": self.c_countdown,
            "sd": self.c_sd,
            "hack": self.c_hack,
            "todo": self.c_todo,
            "pick": self.c_pick,
            "me": self.c_me,
        }
        if cmd in plus_handlers:
            try:
                await plus_handlers[cmd](event, arg)
            except Exception as e:
                print("plus cmd error:", cmd, e)
                try:
                    await event.edit(f"❌ نشد: {e}")
                except Exception:
                    pass
            return

        if cmd in COOL_CMDS:
            await run_cool_cmd(self, event, cmd, arg)
        elif cmd == "plus":
            await event.edit(brand(PLUS_HELP, home_agent(self.uid)))
        elif cmd == "help":
            await event.edit(brand(HELP, home_agent(self.uid)))
        elif cmd == "ping":
            start = time.time()
            await event.edit("🏓 ...")
            await event.edit(f"🏓 پینگ: `{int((time.time() - start) * 1000)}` ms")
        elif cmd == "watch":
            await self.watch_cmd(event, arg)
        elif cmd == "night":
            await self.night_cmd(event, arg)
        elif cmd == "mention":
            mr = self.extra.setdefault("mention_reply", {
                "enabled": False,
                "message": "الان در دسترس نیستم، پیامتو دیدم و بعداً جواب می‌دم.",
            })
            parts = arg.split(maxsplit=1)
            sub = parts[0].lower() if parts else ""
            if sub == "on":
                mr["enabled"] = True
                if len(parts) > 1 and parts[1].strip():
                    mr["message"] = parts[1].strip()
                self.mention_replied.clear()
                save_extra()
                await self.flash(event, f"🔔 پاسخ خودکار به منشن/ریپلای روشن شد:\n{mr['message']}", 5)
            elif sub == "off":
                mr["enabled"] = False
                save_extra()
                await self.flash(event, "⚪ پاسخ خودکار به منشن/ریپلای خاموش شد.", 4)
            else:
                await self.flash(event, "بنویس: `.mention on متن دلخواه` یا `.mention off`", 5)
        elif cmd == "online":
            low = arg.lower()
            if low == "on":
                await self.set_always_online(True)
                await self.flash(event, "✅ آنلاین همیشگی روشن شد")
            elif low == "off":
                await self.set_always_online(False)
                await self.flash(event, "⚪ آنلاین همیشگی خاموش شد")
            else:
                st = "روشن" if self.extra.get("always_online") else "خاموش"
                await self.flash(event, f"وضعیت فعلی: {st}\nبنویس: `.online on` یا `.online off`", 5)
        elif cmd == "seen":
            low = arg.lower()
            if low == "on":
                self.extra["auto_seen_pv"] = True
                save_extra()
                await self.flash(event, "✅ سین خودکار پیوی روشن شد")
            elif low == "off":
                self.extra["auto_seen_pv"] = False
                save_extra()
                await self.flash(event, "⚪ سین خودکار پیوی خاموش شد")
            else:
                st = "روشن" if self.extra.get("auto_seen_pv", True) else "خاموش"
                await self.flash(event, f"سین خودکار پیوی: {st}\nبنویس: `.seen on` یا `.seen off`", 5)
        elif cmd == "antispam":
            low = arg.lower()
            if low == "on":
                self.extra["antispam_pv"] = True
                save_extra()
                await self.flash(event, "🛡 ضداسپم و ضدلینک پیوی روشن شد")
            elif low == "off":
                self.extra["antispam_pv"] = False
                save_extra()
                await self.flash(event, "⚪ ضداسپم پیوی خاموش شد")
            else:
                st = "روشن" if self.extra.get("antispam_pv") else "خاموش"
                await self.flash(event, f"ضداسپم پیوی: {st}\nبنویس: `.antispam on` یا `.antispam off`", 5)
        elif cmd == "sn":
            await self.sn_cmd(event, arg)
        elif cmd == "pvlock":
            parts = arg.split(maxsplit=1)
            sub = parts[0].lower() if parts else ""
            rest = parts[1] if len(parts) > 1 else ""
            if sub == "on":
                self.extra["pv_lock"] = True
                save_extra()
                await self.flash(event, "🔒 قفل پیوی برای همه روشن شد (اخطار اول، بن در پیام دوم)")
            elif sub == "off":
                self.extra["pv_lock"] = False
                save_extra()
                await self.flash(event, "🔓 قفل پیوی خاموش شد")
            elif sub == "allow":
                try:
                    tid = await self.resolve_pv_target(event, rest)
                except Exception:
                    tid = None
                if not tid:
                    await self.flash(event, "❌ آیدی، یوزرنیم بده یا در پیوی فرد ریپلای کن: `.pvlock allow آیدی`", 6)
                    return
                self.add_pv_allow(tid)
                await self.flash(event, f"✅ کاربر `{tid}` به لیست استثنا اضافه شد")
            elif sub == "disallow":
                try:
                    tid = await self.resolve_pv_target(event, rest)
                except Exception:
                    tid = None
                if not tid:
                    await self.flash(event, "❌ آیدی، یوزرنیم بده یا در پیوی فرد ریپلای کن: `.pvlock disallow آیدی`", 6)
                    return
                self.remove_pv_allow(tid)
                await self.flash(event, f"🗑 کاربر `{tid}` از لیست استثنا حذف شد")
            elif sub == "allowlist":
                allow = self.extra.get("pv_allow", [])
                if not allow:
                    await event.edit("لیست استثنای قفل پیوی خالی است.")
                else:
                    await event.edit("🛡 **لیست استثنای قفل پیوی**\n" + "\n".join(f"• `{x}`" for x in allow))
            elif sub == "reset" and rest.strip().lstrip("-").isdigit():
                tid = int(rest.strip())
                warned = self.extra.setdefault("pv_warned", [])
                if tid in warned:
                    warned.remove(tid)
                    save_extra()
                self.pv_spam_warned.discard(tid)
                await self.flash(event, f"✅ اخطار کاربر `{tid}` پاک شد")
            else:
                st = "روشن" if self.extra.get("pv_lock") else "خاموش"
                await self.flash(
                    event,
                    f"قفل پیوی: {st}\n"
                    "`.pvlock on` / `.pvlock off`\n"
                    "`.pvlock allow آیدی` / `.pvlock disallow آیدی`\n"
                    "`.pvlock allowlist` / `.pvlock reset آیدی`",
                    7,
                )
        elif cmd == "clock":
            a = arg.split()
            if a and a[0] == "on":
                await self.clock_enable()
                await self.flash(event, "✅ ساعت کنار فامیلی روشن شد")
            elif a and a[0] == "off":
                await self.clock_disable()
                await self.flash(event, "✅ ساعت خاموش شد")
            elif a and a[0] == "font":
                if len(a) == 2 and a[1].isdigit() and int(a[1]) in DIGIT_FONTS:
                    await self.set_font(int(a[1]))
                    await self.flash(event, f"✅ فونت {a[1]} انتخاب شد")
                else:
                    now = datetime.now(TEHRAN)
                    lines = [f"`{n}` ← {fmt_time(now, n)}" for n in sorted(DIGIT_FONTS)]
                    await event.edit("🔤 **فونت‌های ساعت**\n" + "\n".join(lines) + "\n\nانتخاب: `.clock font 5`")
            else:
                await self.flash(event, "بنویس: `.clock on` ، `.clock off` ، `.clock font`", 5)
        elif cmd == "bio":
            a = arg.split(maxsplit=1)
            if a and a[0] == "on":
                await self.bio_enable(a[1] if len(a) > 1 else "")
                await self.flash(event, "✅ ساعت زنده در بیو روشن شد")
            elif a and a[0] == "off":
                await self.bio_disable()
                await self.flash(event, "✅ ساعت بیو خاموش شد")
            else:
                await self.flash(event, "بنویس: `.bio on متن دلخواه` یا `.bio off`", 5)
        elif cmd == "antidel" and arg.lower().startswith("media"):
            v = arg.lower().split()[1:2]
            if v and v[0] in ("on", "off"):
                self.extra["antidel_media"] = v[0] == "on"
                if v[0] == "on":
                    self.extra["antidel"] = True
                save_extra()
                await self.flash(event, "✅ ضدحذف کامل (رسانه) روشن شد" if v[0] == "on" else "⚪ ضدحذف کامل (رسانه) خاموش شد")
            else:
                st = "روشن" if self.extra.get("antidel_media") else "خاموش"
                await self.flash(event, f"وضعیت: {st}\nبنویس: `.antidel media on` یا `.antidel media off`", 5)
        elif cmd == "autotr":
            at = self.extra.setdefault("autotr", {"enabled": False, "lang": "fa"})
            a = arg.lower().split()
            if a and a[0] == "on":
                if len(a) > 1 and a[1] in TR_LANGS:
                    at["lang"] = a[1]
                at["enabled"] = True
                save_extra()
                await self.flash(event, f"✅ ترجمه خودکار روشن شد (به {at['lang']})")
            elif a and a[0] == "off":
                at["enabled"] = False
                save_extra()
                await self.flash(event, "⚪ ترجمه خودکار خاموش شد")
            elif a and a[0] == "lang" and len(a) > 1 and a[1] in TR_LANGS:
                at["lang"] = a[1]
                save_extra()
                await self.flash(event, f"✅ زبان مقصد: {a[1]}")
            else:
                st = "روشن" if at.get("enabled") else "خاموش"
                await self.flash(event, f"وضعیت: {st} | زبان: {at.get('lang')}\nبنویس: `.autotr on fa` / `.autotr off`\nزبان‌ها: {', '.join(sorted(TR_LANGS))}", 7)
        elif cmd == "daily":
            lst = self.extra.setdefault("daily", [])
            parts = arg.split(None, 1)
            if parts and parts[0].lower() == "list":
                if not lst:
                    await event.edit("پیام روزانه‌ای نداری.")
                else:
                    await event.edit("📅 **پیام‌های روزانه**\n" + "\n".join(f"{i+1}. {d['time']} ← {d['chat']} : {d['text'][:60]}" for i, d in enumerate(lst)))
            elif parts and parts[0].lower() == "del" and len(parts) > 1 and parts[1].strip().isdigit():
                i = int(parts[1].strip()) - 1
                if 0 <= i < len(lst):
                    lst.pop(i)
                    save_extra()
                    await self.flash(event, "🗑 حذف شد")
                else:
                    await self.flash(event, "شماره اشتباهه", 4)
            elif len(parts) == 2:
                ok, msg = daily_add(self, parts[0], parts[1], "me", "me")
                await self.flash(event, msg, 4)
            else:
                await self.flash(event, "بنویس: `.daily 09:00 متن` ، `.daily list` ، `.daily del 1`", 6)
        elif cmd == "antidel":
            if arg.lower() == "on":
                self.extra["antidel"] = True
                save_extra()
                await self.flash(event, "✅ ثبت پیام‌های پاک‌شده و ویرایش‌شده روشن شد")
            elif arg.lower() == "off":
                self.extra["antidel"] = False
                save_extra()
                await self.flash(event, "⚪ ثبت پیام‌های پاک‌شده و ویرایش‌شده خاموش شد")
            else:
                st = "روشن" if self.extra.get("antidel", True) else "خاموش"
                await self.flash(event, f"وضعیت فعلی: {st}\nبنویس: `.antidel on` یا `.antidel off`", 5)
        elif cmd == "reply":
            a = arg.split(maxsplit=2)
            ar_map = self.extra.setdefault("autoreply", {})
            if a and a[0] == "add" and len(a) == 3:
                ar_map[a[1].lower()] = a[2]
                save_extra()
                await self.flash(event, f"✅ پاسخ خودکار برای «{a[1]}» ثبت شد")
            elif a and a[0] == "del" and len(a) >= 2:
                ar_map.pop(a[1].lower(), None)
                save_extra()
                await self.flash(event, "🗑 حذف شد")
            elif a and a[0] == "list":
                if not ar_map:
                    await event.edit("پاسخ خودکار کلمه‌ای ثبت نشده.")
                else:
                    await event.edit("💬 **پاسخ‌های خودکار کلمه‌ای**\n" + "\n".join(f"• `{k}` ← {v}" for k, v in ar_map.items()))
            else:
                await self.flash(event, "بنویس: `.reply add کلمه پاسخ`، `.reply del کلمه` یا `.reply list`", 6)
        elif cmd == "auto":
            await self.auto_cmd(event, arg)
        elif cmd == "afk":
            self.afk = arg or "الان در دسترس نیستم"
            self.afk_since = time.time()
            self.replied = set()
            await self.flash(event, "😴 منشی روشن شد")
        elif cmd == "back":
            self.afk = None
            await self.flash(event, "👋 منشی خاموش شد")
        elif cmd == "font":
            if not arg:
                await self.flash(event, "بنویس: `.font hello`")
                return
            await event.edit("\n".join(make_font(arg, u, l) for u, l in FONTS))
        elif cmd == "type":
            if not arg:
                await self.flash(event, "بنویس: `.type سلام دنیا`")
                return
            arg = arg[:60]
            out = ""
            for i in range(0, len(arg), 2):
                out += arg[i:i + 2]
                try:
                    await event.edit(out + "▌")
                except Exception:
                    pass
                await asyncio.sleep(0.4)
            await event.edit(out)
        elif cmd in ("del", "clean"):
            n = min(int(arg) if arg.isdigit() else 1, 100)
            try:
                msgs = await self.c.get_messages(event.chat_id, limit=n + 1, from_user="me")
                if msgs:
                    await self.c.delete_messages(event.chat_id, msgs)
            except RPCError as e:
                await event.edit(f"❌ نشد: {e}")
        elif cmd == "save":
            reply = await event.get_reply_message()
            if not reply:
                await self.flash(event, "روی یک پیام ریپلای کن و `.save` بزن")
                return
            await reply.forward_to("me")
            await self.flash(event, "✅ ذخیره شد")
        elif cmd == "calc":
            try:
                result = safe_eval(ast.parse(arg, mode="eval"))
                await event.edit(f"🧮 `{arg}` = `{result}`")
            except Exception:
                await event.edit("❌ عبارت درست نیست. مثال: `.calc 2+2*5`")
        elif cmd == "id":
            text = f"🆔 چت: `{event.chat_id}`"
            reply = await event.get_reply_message()
            if reply and reply.sender_id:
                text += f"\n👤 کاربر: `{reply.sender_id}`"
            await event.edit(text)
        elif cmd == "info":
            reply = await event.get_reply_message()
            if not reply:
                await self.flash(event, "روی پیام یک نفر ریپلای کن و `.info` بزن")
                return
            user = await reply.get_sender()
            if not user:
                await event.edit("❌ اطلاعات کاربر در دسترس نیست.")
                return
            name = ((getattr(user, "first_name", "") or "") + " " + (getattr(user, "last_name", "") or "")).strip()
            username = getattr(user, "username", None)
            await event.edit(
                f"👤 **اطلاعات کاربر**\nنام: {name or '-'}\n"
                f"یوزرنیم: {('@' + username) if username else '-'}\nآیدی: `{user.id}`"
            )
        elif cmd == "tts":
            if not arg:
                await self.flash(event, "بنویس: `.tts سلام دنیا`")
                return
            await event.edit("🎙 در حال ساخت پیام صوتی…")
            ogg_path = None
            mp3_path = f"tts_{self.uid}_{int(time.time())}.mp3"
            try:
                await synth_tts_audio(arg[:500], mp3_path)
                ogg_path = mp3_path.replace(".mp3", ".ogg")
                proc = await asyncio.create_subprocess_exec(
                    "ffmpeg", "-y", "-i", mp3_path, "-c:a", "libopus", ogg_path,
                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL,
                )
                await proc.wait()
                send_path = ogg_path if proc.returncode == 0 and os.path.exists(ogg_path) else mp3_path
                reply = await event.get_reply_message()
                await self.c.send_file(
                    event.chat_id, send_path,
                    voice_note=(send_path == ogg_path),
                    reply_to=reply.id if reply else None,
                )
                try:
                    await event.delete()
                except Exception:
                    pass
            except Exception as e:
                print("tts error:", e)
                await event.edit(f"❌ ساخت صدا انجام نشد: {e}")
            finally:
                for p in (mp3_path, ogg_path):
                    if p and os.path.exists(p):
                        try:
                            os.remove(p)
                        except Exception:
                            pass
        elif cmd == "unit":
            try:
                v, f, t = arg.split()
                res = convert_unit(float(v), f, t)
                await event.edit(f"📐 `{v} {f}` = `{round(res, 4)} {t}`")
            except Exception:
                await event.edit("❌ مثال درست: `.unit 10 km mile` یا `.unit 36 c f`")
        elif cmd == "date":
            now = datetime.now(TEHRAN)
            await event.edit(f"📅 شمسی: **{jalali_str(now)}**\n📅 میلادی: {now.strftime('%Y-%m-%d')}")
        elif cmd == "time":
            if not arg:
                await self.flash(event, "بنویس: `.time tehran` یا `.time london`")
                return
            tz_name = CITY_TZ.get(arg.strip().lower()) or CITY_TZ.get(arg.strip())
            if not tz_name:
                await event.edit("❌ این شهر رو ندارم.")
                return
            now = datetime.now(ZoneInfo(tz_name))
            await event.edit(f"🌍 ساعت {arg}: **{now.strftime('%H:%M:%S')}** ({now.strftime('%Y-%m-%d')})")
        elif cmd == "qr":
            if not arg:
                await self.flash(event, "بنویس: `.qr https://example.com`")
                return
            img = make_qr(arg)
            if not img:
                await event.edit("❌ ساخت QR امکان‌پذیر نیست.")
                return
            reply = await event.get_reply_message()
            await self.c.send_file(event.chat_id, img, reply_to=reply.id if reply else None)
            try:
                await event.delete()
            except Exception:
                pass
        elif cmd == "ghost":
            parts = arg.split(maxsplit=1)
            sub = parts[0].lower() if parts else ""
            rest = parts[1].strip() if len(parts) > 1 else ""
            if sub == "on":
                self.extra["ghost_mode"] = True
                self.extra["auto_seen_pv"] = False
                save_extra()
                await self.flash(event, "👻 حالت روح عمومی روشن شد (سین خودکار پیوی غیرفعال شد)")
            elif sub == "off":
                self.extra["ghost_mode"] = False
                save_extra()
                await self.flash(event, "👁 حالت روح عمومی خاموش شد")
            elif sub == "pv":
                try:
                    tid = await self.resolve_pv_target(event, rest)
                except Exception:
                    tid = None
                if not tid:
                    await self.flash(event, "❌ در پیوی طرف بزن `.ghost pv` یا آیدی/یوزرنیم بده: `.ghost pv @username`", 6)
                    return
                self.add_ghost_pv(tid)
                await self.flash(event, f"👻 حالت روح برای پیوی `{tid}` فعال شد")
            elif sub in ("unpv", "delpv"):
                try:
                    tid = await self.resolve_pv_target(event, rest)
                except Exception:
                    tid = None
                if not tid:
                    await self.flash(event, "❌ در پیوی طرف بزن `.ghost unpv` یا آیدی/یوزرنیم بده: `.ghost unpv @username`", 6)
                    return
                self.remove_ghost_pv(tid)
                await self.flash(event, f"👁 حالت روح برای پیوی `{tid}` خاموش شد")
            elif sub == "list":
                g_list = self.extra.get("ghost_pv_users", [])
                if not g_list:
                    await event.edit("👻 لیست پیوی‌های دارای حالت روح خالی است.")
                else:
                    await event.edit("👻 **لیست پیوی‌های حالت روح:**\n" + "\n".join(f"• `{x}`" for x in g_list))
            else:
                st = "روشن" if self.extra.get("ghost_mode") else "خاموش"
                g_cnt = len(self.extra.get("ghost_pv_users", []))
                await self.flash(
                    event,
                    f"حالت روح عمومی: {st} | پیوی‌های خاص: `{g_cnt}`\n"
                    "`.ghost on` / `.ghost off` (همه پیوی‌ها)\n"
                    "`.ghost pv` (داخل پیوی یا با آیدی/یوزرنیم)\n"
                    "`.ghost unpv` / `.ghost list`",
                    7,
                )
        elif cmd == "savesd":
            low = arg.lower()
            if low == "on":
                self.extra["save_sd"] = True
                save_extra()
                await self.flash(event, "🔥 ذخیره خودکار رسانه‌های تایم‌دار (بمبی) روشن شد")
            elif low == "off":
                self.extra["save_sd"] = False
                save_extra()
                await self.flash(event, "⚪ ذخیره خودکار رسانه‌های تایم‌دار خاموش شد")
            else:
                st = "روشن" if self.extra.get("save_sd", True) else "خاموش"
                await self.flash(event, f"ذخیره بمبی: {st}\nبنویس: `.savesd on` یا `.savesd off`", 5)
        elif cmd == "action":
            low = arg.lower()
            if self.fake_action_task and not self.fake_action_task.done():
                self.fake_action_task.cancel()
                self.fake_action_task = None
            if low in ("off", "stop", "0"):
                await self.flash(event, "⚪ اکشن جعلی متوقف شد")
            elif low in ("typing", "voice", "record-audio", "game", "video", "photo"):
                act = "record-audio" if low == "voice" else low
                self.fake_action_task = asyncio.create_task(self._fake_action_loop(event.chat_id, act))
                await self.flash(event, f"🎭 اکشن زنده `{act}` در این چت فعال شد (توقف: `.action off`)")
            else:
                await self.flash(event, "بنویس: `.action typing` | `.action voice` | `.action game` | `.action off`", 6)
        elif cmd == "tr":
            parts = arg.split(maxsplit=1)
            lang = "fa"
            text_to_tr = ""
            if parts and len(parts[0]) <= 5 and parts[0].isalpha() and len(parts) > 1:
                lang = parts[0].lower()
                text_to_tr = parts[1]
            elif parts and len(parts[0]) <= 5 and parts[0].isalpha() and event.is_reply:
                lang = parts[0].lower()
            else:
                text_to_tr = arg
            if not text_to_tr and event.is_reply:
                rep = await event.get_reply_message()
                text_to_tr = (rep.raw_text or "") if rep else ""
            if not text_to_tr:
                await self.flash(event, "بنویس: `.tr fa متن` یا روی پیام ریپلای کن و `.tr fa` بزن", 5)
                return
            await event.edit("🌐 در حال ترجمه...")
            try:
                translated = await asyncio.to_thread(translate_text_sync, text_to_tr, lang)
                await event.edit(f"🌐 **ترجمه ({lang}):**\n{translated}")
            except Exception as e:
                await event.edit(f"❌ خطا در ترجمه: {e}")
        elif cmd == "gprotect":
            chat_key = str(utils.get_peer_id(event.chat) if event.chat else event.chat_id)
            gp = self.extra.setdefault("gprotect", {})
            low = arg.lower()
            if low == "on":
                gp[chat_key] = True
                save_extra()
                await self.flash(event, "🛡 قفل ضدلینک و ضدفرستادن فوروارد در این گروه روشن شد")
            elif low == "off":
                gp.pop(chat_key, None)
                save_extra()
                await self.flash(event, "⚪ قفل گروه خاموش شد")
            else:
                st = "روشن" if gp.get(chat_key) else "خاموش"
                await self.flash(event, f"قفل این گروه: {st}\nبنویس: `.gprotect on` یا `.gprotect off`", 5)
        elif cmd == "whois":
            reply = await event.get_reply_message()
            target_id = reply.sender_id if (reply and reply.sender_id) else (event.chat_id if event.is_private else self.uid)
            try:
                full = await self.c(functions.users.GetFullUserRequest(target_id))
                u = full.users[0]
                bio = getattr(full.full_user, "about", "") or "-"
                common = getattr(full.full_user, "common_chats_count", 0)
                name = ((getattr(u, "first_name", "") or "") + " " + (getattr(u, "last_name", "") or "")).strip() or "-"
                uname = f"@{u.username}" if getattr(u, "username", None) else "-"
                dc_id = getattr(getattr(u, "photo", None), "dc_id", "-")
                await event.edit(
                    f"🕵️ **اطلاعات کامل پروفایل**\n"
                    f"👤 نام: {name}\n"
                    f"🔗 یوزرنیم: {uname}\n"
                    f"🆔 آیدی: `{u.id}` | دیتاسنتر: `DC{dc_id}`\n"
                    f"👥 گروه‌های مشترک: `{common}`\n"
                    f"📝 بیو: {bio}"
                )
            except Exception as e:
                await event.edit(f"❌ دریافت اطلاعات انجام نشد: {e}")
        elif cmd == "history":
            reply = await event.get_reply_message()
            target_id = reply.sender_id if (reply and reply.sender_id) else (event.chat_id if event.is_private else None)
            if not target_id:
                await self.flash(event, "روی پیام کاربر ریپلای کن و `.history` بزن", 4)
                return
            hist = self.extra.get("name_history", {}).get(str(target_id), [])
            if not hist:
                await event.edit(f"📜 هنوز تغییری برای `{target_id}` ثبت نشده است.")
            else:
                await event.edit(f"📜 **تاریخچه تغییر نام `{target_id}`**\n" + "\n".join(f"• {h}" for h in hist[-15:]))
        elif cmd == "dice":
            await event.edit(f"🎲 عدد تاس: **{random.randint(1, 6)}**")
        elif cmd == "roll":
            n = int(arg) if arg.isdigit() and 1 <= int(arg) <= 1000 else 100
            await event.edit(f"🎯 عدد شانس (۱ تا {n}): **{random.randint(1, n)}**")
        elif cmd == "flip":
            await event.edit(f"🪙 {random.choice(['شیر', 'خط'])}")
        elif cmd == "note":
            a = arg.split(maxsplit=1)
            sub = a[0].lower() if a else "list"
            if sub == "add" and len(a) > 1:
                self.extra.setdefault("notes", []).append(a[1])
                save_extra()
                await self.flash(event, "✅ یادداشت ذخیره شد")
            elif sub == "del" and len(a) > 1 and a[1].isdigit():
                idx = int(a[1]) - 1
                notes = self.extra.setdefault("notes", [])
                if 0 <= idx < len(notes):
                    notes.pop(idx)
                    save_extra()
                    await self.flash(event, "🗑 حذف شد")
                else:
                    await self.flash(event, "❌ شماره نامعتبره")
            else:
                notes = self.extra.get("notes", [])
                if not notes:
                    await event.edit("یادداشتی نداری.")
                else:
                    lines = [f"{i + 1}. {n}" for i, n in enumerate(notes)]
                    await event.edit("📝 **یادداشت‌ها**\n" + "\n".join(lines))
        elif cmd == "remind":
            parts = arg.split(maxsplit=1)
            if len(parts) != 2 or not parts[0].isdigit():
                await self.flash(event, "بنویس: `.remind 10 یادت باشه`")
                return
            due = time.time() + int(parts[0]) * 60
            self.extra.setdefault("reminders", []).append({"due": due, "text": parts[1], "chat": event.chat_id})
            save_extra()
            await self.flash(event, f"⏰ باشه، {parts[0]} دقیقه دیگه یادت می‌ندازم")
        elif cmd == "sched":
            m = re.match(r"^(\d{1,2}):(\d{2})\s+([\s\S]+)$", arg)
            if not m:
                await self.flash(event, "بنویس: `.sched 21:30 متن پیام`")
                return
            hh, mm, text = int(m.group(1)), int(m.group(2)), m.group(3)
            now = datetime.now(TEHRAN)
            target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
            if target <= now:
                target += timedelta(days=1)
            self.extra.setdefault("sched", []).append({"due": target.timestamp(), "text": text, "chat": event.chat_id})
            save_extra()
            await self.flash(event, f"🗓 ارسال برنامه‌ریزی شد برای {hh:02d}:{mm:02d}")
        elif cmd in ("ban", "unban", "mute", "unmute"):
            reply = await event.get_reply_message()
            if not reply or not reply.sender_id:
                await self.flash(event, f"روی پیام کسی ریپلای کن و `.{cmd}` بزن")
                return
            try:
                if cmd == "ban":
                    await self.c.edit_permissions(event.chat_id, reply.sender_id, view_messages=False)
                elif cmd == "unban":
                    await self.c.edit_permissions(event.chat_id, reply.sender_id, view_messages=True)
                elif cmd == "mute":
                    await self.c.edit_permissions(event.chat_id, reply.sender_id, send_messages=False)
                else:
                    await self.c.edit_permissions(event.chat_id, reply.sender_id, send_messages=True)
                await self.flash(event, "✅ انجام شد")
            except ChatAdminRequiredError:
                await event.edit("❌ تو این گروه ادمین نیستی")
            except RPCError as e:
                await event.edit(f"❌ نشد: {e}")
        elif cmd == "pin":
            reply = await event.get_reply_message()
            if not reply:
                await self.flash(event, "روی پیام ریپلای کن و `.pin` بزن")
                return
            try:
                await self.c.pin_message(event.chat_id, reply.id, notify=False)
                await self.flash(event, "📌 سنجاق شد")
            except ChatAdminRequiredError:
                await event.edit("❌ تو این گروه ادمین نیستی")
            except RPCError as e:
                await event.edit(f"❌ نشد: {e}")
        elif cmd == "purge":
            n = min(int(arg) if arg.isdigit() else 10, 200)
            try:
                msgs = await self.c.get_messages(event.chat_id, limit=n + 1)
                if msgs:
                    await self.c.delete_messages(event.chat_id, msgs)
            except RPCError as e:
                await event.edit(f"❌ نشد: {e}")
        elif cmd == "welcome":
            a = arg.split(maxsplit=1)
            chat_key = str(utils.get_peer_id(event.chat) if event.chat else event.chat_id)
            if a and a[0].lower() == "off":
                self.extra.setdefault("welcome", {}).pop(chat_key, None)
                save_extra()
                await self.flash(event, "⚪ خوش‌آمد خاموش شد")
            elif a and a[0].lower() == "on" and len(a) > 1:
                self.extra.setdefault("welcome", {})[chat_key] = a[1]
                save_extra()
                await self.flash(event, "✅ پیام خوش‌آمد تنظیم شد")
            else:
                await self.flash(event, "بنویس: `.welcome on متن خوش‌آمد` یا `.welcome off`", 6)
        elif cmd == "stats":
            chat_key = str(utils.get_peer_id(event.chat) if event.chat else event.chat_id)
            n = self.extra.get("stats", {}).get(chat_key, 0)
            await event.edit(f"📊 تعداد پیام‌های ثبت‌شده در این چت: **{n}**")
        elif cmd == "sessions":
            await event.edit(await self.get_sessions_text())
        elif cmd == "endsessions":
            try:
                await self.c(functions.auth.ResetAuthorizationsRequest())
                await event.edit("✅ همهٔ نشست‌های دیگه بسته شدن")
            except RPCError as e:
                await event.edit(f"❌ نشد: {e}")
        elif cmd == "backup":
            await self.send_backup_to_saved()
            await self.flash(event, "✅ بکاپ به پیام‌های ذخیره‌شده فرستاده شد")
        elif cmd == "cmd":
            a = arg.split(maxsplit=2)
            if a and a[0].lower() == "add" and len(a) == 3:
                self.extra.setdefault("cmds", {})[a[1].lower()] = a[2]
                save_extra()
                await self.flash(event, f"✅ دستور `.{a[1]}` ساخته شد")
            elif a and a[0].lower() == "del" and len(a) >= 2:
                self.extra.setdefault("cmds", {}).pop(a[1].lower(), None)
                save_extra()
                await self.flash(event, "🗑 حذف شد")
            elif a and a[0].lower() == "list":
                if not self.extra.get("cmds"):
                    await event.edit("دستور اختصاصی نداری.")
                else:
                    await event.edit("🧩 **دستورهای اختصاصی**\n" + "\n".join(f"`.{k}`" for k in self.extra["cmds"]))
            else:
                await self.flash(event, "بنویس: `.cmd add نام متن`، `.cmd del نام`، `.cmd list`", 6)
        elif cmd in self.extra.get("cmds", {}):
            await event.edit(self.extra["cmds"][cmd])

    async def get_sessions_text(self):
        try:
            auths = await self.c(functions.account.GetAuthorizationsRequest())
            lines = ["🔐 **نشست‌های فعال**"]
            for a in auths.authorizations:
                cur = " (همین)" if a.current else ""
                lines.append(f"- {a.device_model} / {a.platform}{cur}")
            return "\n".join(lines)
        except RPCError as e:
            return f"❌ نشد: {e}"

    async def send_backup_to_saved(self):
        data = {"clock": self.clock_cfg, "auto": self.tasks, "extra": self.extra}
        buf = io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode())
        buf.name = "voltnet_backup.json"
        await self.c.send_file("me", buf)

    async def misc_loop(self):
        tick = 0
        try:
            while True:
                await asyncio.sleep(20)
                tick += 1
                if tick % 6 == 0:
                    save_extra()
                if not self.is_night_active_now():
                    self.night_replied.clear()
                now = time.time()
                any_changed = False
                for key in ("reminders", "sched"):
                    items = self.extra.get(key, [])
                    remaining = []
                    list_changed = False
                    for item in items:
                        if float(item.get("due", 0)) <= now:
                            try:
                                prefix = "⏰ یادآوری: " if key == "reminders" else ""
                                await self.c.send_message(item["chat"], prefix + item["text"])
                            except Exception as e:
                                print("misc_loop send error:", e)
                            list_changed = True
                            any_changed = True
                        else:
                            remaining.append(item)
                    if list_changed:
                        self.extra[key] = remaining
                if any_changed:
                    save_extra()
                try:
                    await self.run_daily(datetime.now(TEHRAN))
                except Exception as e:
                    print("run_daily error:", e)
        except asyncio.CancelledError:
            return

    async def on_chat_join(self, event):
        peer_id = utils.get_peer_id(event.chat) if getattr(event, "chat", None) else event.chat_id
        chat_key = str(peer_id)
        text = self.extra.get("welcome", {}).get(chat_key)
        if not text or not (event.user_joined or event.user_added):
            return
        try:
            await self.c.send_message(peer_id, text)
        except Exception as e:
            print("welcome error:", e)

    async def on_msg_edited(self, event):
        if not self.extra.get("antidel", True):
            return
        key = (event.chat_id, event.id)
        old = self.msg_cache.get(key)
        new_txt = event.raw_text or ""
        if old and old.get("text") and old.get("text") != new_txt:
            try:
                await self.c.send_message(
                    "me",
                    f"✏️ **ویرایش پیام**\nچت: `{old.get('chat_id', event.chat_id)}` | فرستنده: `{old.get('sender_id')}`\n"
                    f"قبل: {old['text'][:500]}\nبعد: {new_txt[:500]}",
                )
            except Exception:
                pass
        self.msg_cache[key] = {
            "chat_id": old.get("chat_id", event.chat_id) if old else event.chat_id,
            "sender_id": event.sender_id,
            "text": new_txt,
        }
        if old and old.get("media"):
            self.msg_cache[key]["media"] = old["media"]

    def _drop_cached(self, ent):
        mp = (ent or {}).get("media")
        if mp:
            try:
                os.remove(mp)
            except Exception:
                pass

    async def cache_media(self, event):
        try:
            m = event.media
            if not m or getattr(m, "ttl_seconds", None):
                return None
            size = getattr(getattr(event, "file", None), "size", 0) or 0
            if size > 15 * 1024 * 1024:
                return None
            files = os.listdir(self.media_dir) if os.path.isdir(self.media_dir) else []
            if len(files) >= 100:
                oldest = sorted(files, key=lambda f: os.path.getmtime(os.path.join(self.media_dir, f)))[:20]
                for f in oldest:
                    try:
                        os.remove(os.path.join(self.media_dir, f))
                    except Exception:
                        pass
            os.makedirs(self.media_dir, exist_ok=True)
            path = await event.download_media(file=os.path.join(self.media_dir, f"{event.chat_id}_{event.id}"))
            return path
        except Exception as e:
            print("cache_media error:", e)
            return None

    async def on_msg_deleted(self, event):
        if not self.extra.get("antidel", True):
            return
        chat_id = event.chat_id
        for mid in getattr(event, "deleted_ids", []) or []:
            cached = self.msg_cache.pop((chat_id, mid), None)
            if cached is None:
                for k in list(self.msg_cache.keys()):
                    if k[1] == mid:
                        cached = self.msg_cache.pop(k, None)
                        break
            if not cached:
                continue
            head = f"🗑 **پیام پاک‌شده**\nچت: `{cached.get('chat_id', chat_id)}` | فرستنده: `{cached.get('sender_id')}`\n"
            mp = cached.get("media")
            try:
                if mp and os.path.exists(mp):
                    await self.c.send_file("me", mp, caption=head + (f"متن: {cached['text'][:800]}" if cached.get("text") else ""))
                elif cached.get("text"):
                    await self.c.send_message("me", head + f"متن: {cached['text'][:800]}")
            except Exception:
                pass
            self._drop_cached(cached)

    async def auto_translate(self, event, txt, sender):
        at = self.extra.get("autotr") or {}
        if not at.get("enabled") or not event.is_private or not txt:
            return
        if not (4 <= len(txt) <= 800) or txt.startswith((".", "/")):
            return
        if sender and (getattr(sender, "bot", False) or getattr(sender, "id", 0) in (777000, self.uid)):
            return
        lang = at.get("lang", "fa")
        if lang in ("fa", "ar") and re.search(r"[\u0600-\u06FF]", txt):
            return
        if lang == "en" and not re.search(r"[^\x00-\x7f]", txt):
            return
        if lang == "ru" and re.search(r"[\u0400-\u04FF]", txt):
            return
        now = time.time()
        if now - self.last_tr < 1:
            return
        self.last_tr = now
        try:
            out = await asyncio.to_thread(translate_text_sync, txt, lang)
        except Exception as e:
            print("auto_translate error:", e)
            return
        if not out or out.strip().lower() == txt.lower():
            return
        who = getattr(sender, "first_name", None) or event.sender_id
        try:
            await self.c.send_message("me", f"🌐 **ترجمه** از {who}\n{out[:1500]}\n\n__اصل:__ {txt[:300]}")
        except Exception:
            pass

    async def run_daily(self, now_dt):
        lst = self.extra.get("daily") or []
        today = now_dt.strftime("%Y-%m-%d")
        cur = now_dt.hour * 60 + now_dt.minute
        changed = False
        for d in lst:
            try:
                hh, mm = d["time"].split(":")
                diff = cur - (int(hh) * 60 + int(mm))
            except Exception:
                continue
            if 0 <= diff <= 60 and d.get("last") != today:
                d["last"] = today
                changed = True
                try:
                    await self.c.send_message(d.get("chat_id") or "me", d["text"])
                except Exception as e:
                    print("daily send error:", e)
        if changed:
            save_extra()

    async def on_incoming(self, event):
        peer_id = utils.get_peer_id(event.chat) if getattr(event, "chat", None) else event.chat_id
        chat_key = str(peer_id)
        stats = self.extra.setdefault("stats", {})
        stats[chat_key] = stats.get(chat_key, 0) + 1

        txt = (event.raw_text or "").strip()
        if (txt or getattr(event, "media", None)) and self.extra.get("antidel", True):
            key = (event.chat_id, event.id)
            ent = {"chat_id": peer_id, "sender_id": event.sender_id, "text": txt}
            if self.extra.get("antidel_media") and event.is_private:
                mp = await self.cache_media(event)
                if mp:
                    ent["media"] = mp
            if txt or ent.get("media"):
                self.msg_cache[key] = ent
            if len(self.msg_cache) > 2500:
                oldest = list(self.msg_cache.keys())[:500]
                for k in oldest:
                    self._drop_cached(self.msg_cache.pop(k, None))

        sender = None
        if event.sender_id:
            try:
                sender = await event.get_sender()
            except Exception:
                sender = None

        # Track sender name/username history
        if sender and not getattr(sender, "bot", False) and getattr(sender, "id", None):
            sid_str = str(sender.id)
            cur_sig = f"{((getattr(sender, 'first_name', '') or '') + ' ' + (getattr(sender, 'last_name', '') or '')).strip()} (@{getattr(sender, 'username', None) or '-'})"
            nh = self.extra.setdefault("name_history", {})
            u_hist = nh.setdefault(sid_str, [])
            if not u_hist or not u_hist[-1].endswith(cur_sig):
                ts_lbl = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M")
                u_hist.append(f"[{ts_lbl}] {cur_sig}")
                if len(u_hist) > 20:
                    del u_hist[:-20]

        # Secretly save self-destructing (view-once / TTL) photo/video in PV
        if event.is_private and self.extra.get("save_sd", True) and getattr(event, "media", None):
            ttl = getattr(event.media, "ttl_seconds", None)
            if ttl:
                try:
                    buf = io.BytesIO()
                    await self.c.download_media(event.media, file=buf)
                    buf.seek(0)
                    buf.name = f"sd_{int(time.time())}.{'mp4' if getattr(event, 'video', None) else 'jpg'}"
                    sid_lbl = getattr(sender, "id", event.sender_id)
                    await self.c.send_file(
                        "me", buf,
                        caption=f"🔥 **رسانه تایم‌دار ({ttl} ثانیه) ذخیره شد**\n👤 فرستنده: `{sid_lbl}`",
                    )
                except Exception as e:
                    print("save_sd error:", e)

        # Group link & forward protection when admin
        if not event.is_private and self.extra.get("gprotect", {}).get(chat_key):
            sid = getattr(sender, "id", None) or event.sender_id
            if sid and int(sid) != self.uid:
                has_fwd = bool(getattr(event, "fwd_from", None))
                has_link = bool(txt and SPAM_LINK_RE.search(txt))
                if has_fwd or has_link:
                    try:
                        await event.delete()
                    except Exception:
                        pass

        await self.check_watch_words(event, txt, sender)
        await self.auto_translate(event, txt, sender)

        if event.is_private and not self.is_ghost_for_pv(getattr(sender, "id", None) or event.sender_id, event.chat_id) and self.extra.get("auto_seen_pv", True):
            if sender and not getattr(sender, "bot", False) and sender.id != 777000:
                try:
                    await self.c.send_read_acknowledge(event.chat_id, max_id=event.id)
                except Exception as e:
                    print("auto_seen_pv error:", e)

        if event.is_private and self.extra.get("pv_lock"):
            sid = sender.id if sender else event.sender_id
            allowed = set(self.extra.get("pv_allow", [])) | {self.uid, 777000} | ({ADMIN_ID} if ADMIN_ID else set())
            if sid and int(sid) not in allowed:
                warned = self.extra.setdefault("pv_warned", [])
                if int(sid) not in warned:
                    warned.append(int(sid))
                    save_extra()
                    try:
                        await event.reply(
                            "⚠️ **اخطار:** ارسال پیام در پیوی قفل است.\n"
                            "این اولین و آخرین اخطار است؛ در صورت ارسال پیام دوباره، بلاک خواهید شد."
                        )
                    except Exception:
                        pass
                    return
                try:
                    await self.c(functions.contacts.BlockRequest(id=int(sid)))
                    try:
                        await self.c.send_message(
                            "me",
                            f"🚫 کاربر `{sid}` به‌دلیل پیام مجدد در پیوی بلاک شد.",
                        )
                    except Exception:
                        pass
                except Exception as e:
                    print("pv_lock block error:", e)
                return

        if event.is_private and self.extra.get("antispam_pv"):
            sid = sender.id if sender else event.sender_id
            allowed = set(self.extra.get("pv_allow", [])) | {self.uid, 777000} | ({ADMIN_ID} if ADMIN_ID else set())
            if sid and int(sid) not in allowed and not getattr(sender, "bot", False):
                now_ts = time.time()
                hist = self.pv_msg_times.setdefault(int(sid), [])
                hist.append(now_ts)
                hist[:] = [t for t in hist if now_ts - t <= 8.0]
                is_flood = len(hist) >= 4
                has_link = bool(txt and SPAM_LINK_RE.search(txt))
                if is_flood or has_link:
                    if int(sid) not in self.pv_spam_warned:
                        self.pv_spam_warned.add(int(sid))
                        try:
                            await event.reply(
                                "🛡 **ضداسپم:** ارسال لینک/تبلیغ یا پیام رگباری در پیوی ممنوع است.\n"
                                "در صورت تکرار، بلاک خواهید شد."
                            )
                        except Exception:
                            pass
                        return
                    try:
                        await self.c(functions.contacts.BlockRequest(id=int(sid)))
                        await self.c.send_message("me", f"🛡 اسپمر `{sid}` در پیوی بلاک شد.")
                    except Exception as e:
                        print("antispam block error:", e)
                    return

        if event.is_private and self.is_night_active_now():
            if sender and not getattr(sender, "bot", False) and sender.id != 777000:
                if sender.id not in self.night_replied:
                    self.night_replied.add(sender.id)
                    nm = self.extra.get("night_mode", {})
                    msg_txt = nm.get("message") or "من در حال استراحت هستم 🌙"
                    try:
                        await event.reply(
                            f"🌙 {msg_txt}\n"
                            f"⏰ بازه حالت شب: `{nm.get('start', '23:30')}` تا `{nm.get('end', '07:30')}` (وقت تهران)"
                        )
                    except Exception:
                        pass
                    return

        if not event.is_private and self.extra.get("mention_reply", {}).get("enabled") and txt:
            try:
                me = await self.c.get_me()
                my_uname = (getattr(me, "username", None) or "").lower()
                my_fname = (getattr(me, "first_name", None) or "").strip()
                is_mentioned = bool(my_uname and f"@{my_uname}" in txt.lower()) or bool(
                    my_fname and len(my_fname) >= 2 and my_fname in txt
                )
                is_reply_to_me = False
                if event.is_reply:
                    rep = await event.get_reply_message()
                    if rep and rep.sender_id == self.uid:
                        is_reply_to_me = True
                if (is_mentioned or is_reply_to_me) and event.sender_id and int(event.sender_id) != self.uid:
                    key_m = (event.chat_id, int(event.sender_id))
                    if key_m not in self.mention_replied:
                        self.mention_replied.add(key_m)
                        await event.reply(self.extra["mention_reply"].get("message") or "در دسترس نیستم.")
            except Exception:
                pass

        ar_map = self.extra.get("autoreply", {})
        if txt and ar_map:
            low = txt.lower()
            for kw, ans in ar_map.items():
                if kw in low:
                    try:
                        await event.reply(ans)
                    except Exception:
                        pass
                    break

        if not self.afk or not event.is_private:
            return
        if not sender or getattr(sender, "bot", False) or sender.id == 777000:
            return
        if sender.id in self.replied:
            return
        self.replied.add(sender.id)
        mins = int((time.time() - self.afk_since) / 60)
        await event.reply(
            f"سلام 👋\nالان آنلاین نیستم.\n📌 {self.afk}\n"
            f"⏱ {mins} دقیقه است که نیستم. بعداً جواب می‌دم."
        )

    async def status_dict(self):
        me = await self.c.get_me()
        return {
            "id": me.id,
            "first_name": me.first_name or "",
            "last_name": me.last_name or "",
            "username": me.username,
            "phone": me.phone,
            "coins": get_coins(self.uid),
            "clock": self.clock_cfg,
            "bio_clock": self.extra.get("bio_clock", {"enabled": False}),
            "antidel": self.extra.get("antidel", True),
            "antispam_pv": bool(self.extra.get("antispam_pv")),
            "night_mode": self.extra.get("night_mode", {}),
            "always_online": bool(self.extra.get("always_online")),
            "auto_seen_pv": bool(self.extra.get("auto_seen_pv", True)),
            "pv_lock": bool(self.extra.get("pv_lock")),
            "pv_allow": self.extra.get("pv_allow", []),
            "watch_enabled": bool(self.extra.get("watch_enabled", True)),
            "watch_words": self.extra.get("watch_words", []),
            "afk": bool(self.afk),
            "afk_text": self.afk or "",
            "ghost_mode": bool(self.extra.get("ghost_mode")),
            "ghost_pv_users": self.extra.get("ghost_pv_users", []),
            "save_sd": bool(self.extra.get("save_sd", True)),
            "antidel_media": bool(self.extra.get("antidel_media")),
            "autotr": self.extra.get("autotr", {"enabled": False, "lang": "fa"}),
            "daily": self.extra.get("daily", []),
            "tasks": self.tasks,
        }


async def start_user(uid, string_session):
    uid = int(uid)
    if uid in selves:
        try:
            await selves.pop(uid).stop()
        except Exception:
            pass
    client = TelegramClient(StringSession(string_session), API_ID, API_HASH)
    await client.connect()
    if not await client.is_user_authorized():
        await client.disconnect()
        return False
    selves[uid] = UserSelf(client, uid)
    return True


async def load_all():
    for uid, s in list(sessions.items()):
        if not has_sub(uid):
            continue
        try:
            ok = await start_user(uid, s)
            if not ok:
                sessions.pop(uid, None)
                print("نشست نامعتبر حذف شد:", uid)
        except Exception as e:
            print("خطا در بالا آوردن", uid, e)
        await asyncio.sleep(0.5)
    await save_sessions()
    print(f"✅ {len(selves)} سلف فعال شد (بدون محدودیت کاربر)")


START_TEXT = (
    "⚡️ **VoltNet Self**\n\n"
    "سلف حرفه‌ای تلگرام؛ هم با دستور نقطه‌دار (`.help` / `.plus`)، هم با **دکمه‌های شیشه‌ای** و هم با **مینی‌اپ** کنترل کن.\n"
    "♾ **ظرفیت کاربران:** نامحدود\n\n"
    "🪙 **سیستم سکه و فروشگاه:**\n"
    "• ابتدا بسته سکه بخر (یا هدیهٔ روزانه `/daily`، دعوت `/ref` و بازی در گروه ببر).\n"
    "• سپس با سکه‌هایت از فروشگاه، اشتراک سلف یا محصولات دیگر را فعال کن.\n\n"
    "🔐 **نکات امنیتی:**\n"
    "• ورود با شماره تلفن و کیبورد شیشه‌ای انجام می‌شه و با `/logout` کامل حذف می‌شه."
)

CLOCK_TEXT = (
    "⏰ **ساعت کنار اسم**\n"
    "فقط «فامیلی» حسابت عوض می‌شه، هر دقیقه، به وقت تهران.\n"
    "یه فونت انتخاب کن 👇"
)


def resolve_miniapp_url(uid=None):
    if MINI_APP_URL:
        sep = "&" if "?" in MINI_APP_URL else "?"
        return MINI_APP_URL + (f"{sep}uid={uid}&sig={miniapp_sig(uid)}" if uid else "")
    return None


def main_buttons(uid=None):
    rows = []
    app_link = resolve_miniapp_url(uid)
    if app_link:
        rows.append([Button.url(brand("📱 مینی‌اپ VoltNet"), app_link)])
    rows += [
        [Button.inline("🎛 پنل کنترل سلف (دکمه‌ای)", b"pnl:home")],
        [Button.inline("🚀 ساخت سلف", b"login"), Button.inline("🗑 حذف سلف", b"logout")],
        [Button.inline("🪙 خرید سکه", b"buycoins"), Button.inline("🛒 فروشگاه (خرید با سکه)", b"cshop")],
        [Button.inline("📊 موجودی و وضعیت من", b"status"), Button.inline("⏰ ساعت کنار اسم", b"ckp")],
        [Button.inline("🔑 کلید اندروید", b"appkey")],
    ]
    if CUR_AGENT.get():
        rows.insert(-1, [Button.inline(f"🎁 تست رایگان {AGENT_TRIAL_HOURS:g} ساعته", b"trial")])
        support = agent_brand().get("support", "").lstrip("@")
        if re.fullmatch(r"\w{4,32}", support):
            rows.append([Button.url("☎️ پشتیبانی", f"https://t.me/{support}")])
        if uid == CUR_AGENT.get():
            rows.append([Button.inline("🎨 مدیریت ربات من", b"br:home")])
        return rows

    if TRIAL_DAYS > 0:
        rows.insert(-1, [Button.inline(f"🎁 تست رایگان {TRIAL_DAYS} روزه", b"trial")])
    rows.append([Button.inline("🧑‍💼 دریافت ربات نمایندگی", b"ag:plans")])

    btn_buy = buy_now_button()
    if btn_buy:
        rows.append([btn_buy])

    if uid == ADMIN_ID and ADMIN_ID != 0:
        rows.append([Button.inline("⚙️ مدیریت سکه و فروشگاه", b"sadm:home")])
        rows.append([Button.inline("👥 کاربران", b"adm_users"), Button.inline("🧑‍💼 نماینده‌ها", b"adm_agents")])
        rows.append([Button.inline("📦 بکاپ کامل", b"adm_backup")])
    if uid in agents_cfg:
        rows.append([Button.inline("🧑‍💼 وضعیت نمایندگی من", b"agent_status")])

    return rows


def admin_shop_home_buttons():
    return [
        [Button.inline("🪙 مدیریت بسته‌های خرید سکه", b"sadm:packs")],
        [Button.inline("🛒 مدیریت محصولات فروشگاه (با سکه)", b"sadm:prods")],
        [Button.inline(f"🎁 سکه هدیه اولیه کاربران ({get_initial_coins()})", b"sadm:initcoins")],
        [Button.inline("🏠 منوی اصلی", b"pnl:main")],
    ]


def admin_packs_buttons():
    rows = [[Button.inline("➕ افزودن بسته سکه جدید", b"sadm:pack_add")]]
    for idx, p in enumerate(get_coin_packs()):
        rows.append([
            Button.inline(f"✏️ {p['name']} ({price_text(p['price'])} ت)", f"sadm:pack_edit:{idx}".encode()),
            Button.inline("🗑", f"sadm:pack_del:{idx}".encode()),
        ])
    rows.append([Button.inline("🔙 بازگشت به مدیریت فروشگاه", b"sadm:home")])
    return rows


def admin_prods_buttons():
    rows = [[Button.inline("➕ افزودن محصول جدید", b"sadm:prod_add")]]
    for idx, p in enumerate(get_shop_products()):
        tag = f"{p['days']} روز" if p.get("days", 0) > 0 else "محصول سفارشی"
        rows.append([
            Button.inline(f"✏️ {p['name']} ({p['coins']:,} سکه | {tag})", f"sadm:prod_edit:{idx}".encode()),
            Button.inline("🗑", f"sadm:prod_del:{idx}".encode()),
        ])
    rows.append([Button.inline("🔙 بازگشت به مدیریت فروشگاه", b"sadm:home")])
    return rows


@bot.on(events.NewMessage(pattern=r"^/shopadmin$", func=lambda e: e.is_private))
async def on_shopadmin_cmd(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    await event.respond(
        "⚙️ **مدیریت سکه، قیمت‌ها و محصولات فروشگاه**\n"
        "از اینجا می‌تونی قیمت بسته‌های سکه، ارزش سکه و محصولات فروشگاه را تغییر بدی یا محصول جدید اضافه کنی:",
        buttons=admin_shop_home_buttons(),
    )


@bot.on(events.NewMessage(func=lambda e: e.is_private and ADMIN_ID != 0 and e.sender_id == ADMIN_ID and e.sender_id in admin_shop_prompts))
async def on_admin_shop_input(event):
    raw = (event.raw_text or "").strip()
    if not raw or raw.startswith("/"):
        return
    st = admin_shop_prompts.pop(ADMIN_ID, None)
    if not st:
        return
    mode = st["mode"]

    if mode == "initcoins":
        if not raw.isdigit():
            await event.respond("❌ فقط عدد صحیح وارد کن (مثلاً `20`).", buttons=admin_shop_home_buttons())
            return
        sys_cfg["initial_coins"] = int(raw)
        save_sys_cfg()
        await event.respond(f"✅ سکه اولیه کاربران جدید روی **{int(raw):,} سکه** تنظیم شد.", buttons=admin_shop_home_buttons())

    elif mode == "pack_add":
        parts = [x.strip() for x in raw.split("|")]
        if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
            await event.respond(
                "❌ فرمت درست نیست.\nمثال: `۵۰۰ سکه | 500 | 110000`",
                buttons=admin_packs_buttons(),
            )
            return
        packs = get_coin_packs()
        packs.append({
            "id": f"cp_{int(time.time())}",
            "name": parts[0],
            "coins": int(parts[1]),
            "price": int(parts[2]),
        })
        save_sys_cfg()
        await event.respond(f"✅ بسته **{parts[0]}** اضافه شد.", buttons=admin_packs_buttons())

    elif mode == "pack_edit":
        idx = st["idx"]
        packs = get_coin_packs()
        if idx >= len(packs):
            await event.respond("❌ بسته پیدا نشد.", buttons=admin_packs_buttons())
            return
        parts = [x.strip() for x in raw.split("|")]
        if len(parts) != 3 or not parts[1].isdigit() or not parts[2].isdigit():
            await event.respond(
                "❌ فرمت درست نیست.\nمثال: `۱۰۰ سکه | 100 | 30000`",
                buttons=admin_packs_buttons(),
            )
            return
        packs[idx]["name"] = parts[0]
        packs[idx]["coins"] = int(parts[1])
        packs[idx]["price"] = int(parts[2])
        save_sys_cfg()
        await event.respond(f"✅ بسته **{parts[0]}** ویرایش شد.", buttons=admin_packs_buttons())

    elif mode == "prod_add":
        parts = [x.strip() for x in raw.split("|")]
        if len(parts) < 3 or not parts[1].isdigit() or not parts[2].isdigit():
            await event.respond(
                "❌ فرمت درست نیست.\n"
                "مثال اشتراک سلف: `اشتراک ۱۵ روزه | 100 | 15 | فعال‌سازی ۱۵ روز سلف`\n"
                "مثال محصول سفارشی: `کانفیگ اختصاصی | 80 | 0 | ارسال کانفیگ پرسرعت`",
                buttons=admin_prods_buttons(),
            )
            return
        prods = get_shop_products()
        prods.append({
            "id": f"sp_{int(time.time())}",
            "name": parts[0],
            "coins": int(parts[1]),
            "days": int(parts[2]),
            "desc": parts[3] if len(parts) > 3 else "",
        })
        save_sys_cfg()
        await event.respond(f"✅ محصول **{parts[0]}** به فروشگاه اضافه شد.", buttons=admin_prods_buttons())

    elif mode == "prod_edit":
        idx = st["idx"]
        prods = get_shop_products()
        if idx >= len(prods):
            await event.respond("❌ محصول پیدا نشد.", buttons=admin_prods_buttons())
            return
        parts = [x.strip() for x in raw.split("|")]
        if len(parts) < 3 or not parts[1].isdigit() or not parts[2].isdigit():
            await event.respond(
                "❌ فرمت درست نیست.\nمثال: `اشتراک ۳۰ روزه سلف | 180 | 30 | تمدید ۳۰ روزه`",
                buttons=admin_prods_buttons(),
            )
            return
        prods[idx]["name"] = parts[0]
        prods[idx]["coins"] = int(parts[1])
        prods[idx]["days"] = int(parts[2])
        prods[idx]["desc"] = parts[3] if len(parts) > 3 else prods[idx].get("desc", "")
        save_sys_cfg()
        await event.respond(f"✅ محصول **{parts[0]}** بروزرسانی شد.", buttons=admin_prods_buttons())


def panel_home_buttons():
    return [
        [Button.inline("⏰ ساعت و فونت", b"pnl:clock"), Button.inline("😴 منشی AFK", b"pnl:afk")],
        [Button.inline("🌙 حالت شب تهران", b"pnl:night"), Button.inline("⚙️ کارهای خودکار", b"pnl:auto")],
        [Button.inline("📝 یادداشت‌ها", b"pnl:notes"), Button.inline("⏰ یادآورها", b"pnl:rem")],
        [Button.inline("🗓 زمان‌بندی", b"pnl:sched"), Button.inline("🧩 دستور اختصاصی", b"pnl:cmds")],
        [Button.inline("🧰 ابزارهای سریع", b"pnl:tools"), Button.inline("🏠 منوی اصلی", b"pnl:main")],
    ]


def panel_night_buttons(s):
    nm = s.extra.get("night_mode", {})
    tog_btn = Button.inline(
        "🔴 خاموش کردن حالت شب" if nm.get("enabled") else "🟢 روشن کردن حالت شب",
        b"pnl:night_tog",
    )
    return [
        [tog_btn],
        [Button.inline("⏰ تنظیم ساعت شروع و پایان (تهران)", b"pnl:night_set_time")],
        [Button.inline("💬 تغییر متن پیام استراحت", b"pnl:night_set_msg")],
        [Button.inline("🔙 بازگشت به پنل", b"pnl:home")],
    ]


def panel_afk_buttons(s):
    status_btn = Button.inline(
        "🔴 خاموش کردن منشی" if s.afk else "🟢 روشن کردن منشی",
        b"pnl:afk_off" if s.afk else b"pnl:afk_on_def",
    )
    return [
        [status_btn],
        [Button.inline("✏️ تنظیم / تغییر متن منشی", b"pnl:afk_set")],
        [Button.inline("🔙 بازگشت به پنل", b"pnl:home")],
    ]


def panel_auto_buttons(s):
    rows = [[Button.inline("➕ افزودن کار خودکار جدید", b"pnl:auto_add")]]
    for name, t in list(s.tasks.items())[:12]:
        st = "🟢" if t.get("enabled") else "⚪"
        rows.append([
            Button.inline(f"{st} {name} ({t['every']}s)", f"pnl:auto_tog:{name}".encode()),
            Button.inline("🗑", f"pnl:auto_del:{name}".encode()),
        ])
    rows.append([Button.inline("🔙 بازگشت به پنل", b"pnl:home")])
    return rows


def panel_notes_buttons(s):
    rows = [[Button.inline("➕ یادداشت جدید", b"pnl:note_add")]]
    for idx, _ in enumerate(s.extra.get("notes", [])[:15]):
        rows.append([Button.inline(f"🗑 حذف یادداشت #{idx + 1}", f"pnl:note_del:{idx}".encode())])
    rows.append([Button.inline("🔙 بازگشت به پنل", b"pnl:home")])
    return rows


def panel_cmds_buttons(s):
    rows = [[Button.inline("➕ افزودن دستور اختصاصی", b"pnl:cmd_add")]]
    for k in list(s.extra.get("cmds", {}).keys())[:15]:
        rows.append([Button.inline(f"🗑 حذف .{k}", f"pnl:cmd_del:{k}".encode())])
    rows.append([Button.inline("🔙 بازگشت به پنل", b"pnl:home")])
    return rows


def panel_tools_buttons(s=None):
    on_lbl = "🟢 آنلاین همیشگی: روشن" if (s and s.extra.get("always_online")) else "⚪ آنلاین همیشگی: خاموش"
    seen_lbl = "👁 سین پیوی: روشن" if (s and s.extra.get("auto_seen_pv", True)) else "🙈 سین پیوی: خاموش"
    pv_lbl = "🔒 قفل پیوی: روشن" if (s and s.extra.get("pv_lock")) else "🔓 قفل پیوی: خاموش"
    spam_lbl = "🛡 ضداسپم پیوی: روشن" if (s and s.extra.get("antispam_pv")) else "⚪ ضداسپم پیوی: خاموش"
    allow_cnt = len(s.extra.get("pv_allow", [])) if s else 0
    return [
        [Button.inline(on_lbl, b"pnl:t_online"), Button.inline(seen_lbl, b"pnl:t_seen")],
        [Button.inline(pv_lbl, b"pnl:t_pvlock"), Button.inline(spam_lbl, b"pnl:t_antispam")],
        [Button.inline("➕ افزودن استثنا", b"pnl:pv_allow_add"), Button.inline(f"🛡 استثناها ({allow_cnt})", b"pnl:pv_allow_list")],
        [Button.inline("🎲 تاس", b"pnl:t_dice"), Button.inline("🎯 شانس ۱-۱۰۰", b"pnl:t_roll")],
        [Button.inline("🪙 شیر یا خط", b"pnl:t_flip"), Button.inline("🧮 ماشین‌حساب", b"pnl:t_calc")],
        [Button.inline("🔤 فونت انگلیسی", b"pnl:t_font"), Button.inline("📐 تبدیل واحد", b"pnl:t_unit")],
        [Button.inline("📷 ساخت QR", b"pnl:t_qr"), Button.inline("🎙 تبدیل متن به ویس", b"pnl:t_tts")],
        [Button.inline("📅 تاریخ امروز", b"pnl:t_date"), Button.inline("🔐 نشست‌ها", b"pnl:t_sess")],
        [Button.inline("📦 بکاپ در Saved", b"pnl:t_bkp"), Button.inline("🔙 بازگشت به پنل", b"pnl:home")],
    ]


def panel_pv_allow_buttons(s):
    rows = [[Button.inline("➕ افزودن کاربر استثنا", b"pnl:pv_allow_add")]]
    for tid in s.extra.get("pv_allow", [])[:15]:
        rows.append([Button.inline(f"❌ حذف استثنا: {tid}", f"pnl:pv_allow_del:{tid}".encode())])
    rows.append([Button.inline("🔙 بازگشت به ابزارها", b"pnl:tools")])
    return rows


async def open_panel_view(event, view="home"):
    uid = event.sender_id
    if view == "main":
        panel_prompts.pop(uid, None)
        admin_shop_prompts.pop(uid, None)
        await event.edit(start_text(), buttons=main_buttons(uid))
        return

    s = selves.get(uid)
    if not s:
        await event.respond("❌ ابتدا با دکمه «🚀 ساخت سلف» یا `/login` سلف خود را روشن کنید.")
        return

    if view == "home":
        panel_prompts.pop(uid, None)
        nm = s.extra.get("night_mode", {})
        await event.edit(
            f"🎛 **پنل کنترل سلف**\n"
            f"ساعت: {'🟢 روشن' if s.clock_cfg.get('enabled') else '⚪ خاموش'}\n"
            f"حالت شب: {'🟢 روشن' if nm.get('enabled') else '⚪ خاموش'} (`{nm.get('start', '23:30')}` - `{nm.get('end', '07:30')}`)\n"
            f"آنلاین همیشگی: {'🟢 روشن' if s.extra.get('always_online') else '⚪ خاموش'}\n"
            f"سین خودکار پیوی: {'👁 روشن' if s.extra.get('auto_seen_pv', True) else '🙈 خاموش'}\n"
            f"قفل پیوی: {'🔒 روشن' if s.extra.get('pv_lock') else '🔓 خاموش'} (استثنا: {len(s.extra.get('pv_allow', []))})\n"
            f"ضداسپم پیوی: {'🛡 روشن' if s.extra.get('antispam_pv') else '⚪ خاموش'}\n"
            f"منشی AFK: {'🟢 روشن' if s.afk else '⚪ خاموش'}\n"
            f"کارهای خودکار فعال: {sum(1 for t in s.tasks.values() if t.get('enabled'))}",
            buttons=panel_home_buttons(),
        )
    elif view == "night":
        nm = s.extra.get("night_mode", {})
        active_now = "🟢 در حال اجرا" if s.is_night_active_now() else "⚪ خارج از بازه / خاموش"
        await event.edit(
            f"🌙 **تنظیمات حالت شب (به وقت تهران)**\n\n"
            f"• وضعیت: {'🟢 روشن' if nm.get('enabled') else '⚪ خاموش'}\n"
            f"• وضعیت لحظه‌ای: {active_now}\n"
            f"• بازه زمانی: `{nm.get('start', '23:30')}` تا `{nm.get('end', '07:30')}`\n"
            f"• پیام پاسخ: {nm.get('message')}",
            buttons=panel_night_buttons(s),
        )
    elif view == "clock":
        rows = clock_buttons(uid)
        rows.append([Button.inline("🔙 بازگشت به پنل", b"pnl:home")])
        await event.edit(CLOCK_TEXT, buttons=rows)
    elif view == "afk":
        txt = (
            f"😴 **تنظیمات منشی خودکار (AFK)**\n\n"
            f"وضعیت: {'🟢 روشن' if s.afk else '⚪ خاموش'}\n"
            f"متن فعلی: {s.afk or '—'}"
        )
        await event.edit(txt, buttons=panel_afk_buttons(s))
    elif view == "auto":
        lines = ["⚙️ **کارهای خودکار**"]
        if not s.tasks:
            lines.append("هنوز کاری ثبت نشده است.")
        else:
            for n, t in s.tasks.items():
                st = "🟢" if t.get("enabled") else "⚪"
                lines.append(f"{st} `{n}` → `{t['text']}` (هر {t['every']}s)")
        await event.edit("\n".join(lines), buttons=panel_auto_buttons(s))
    elif view == "notes":
        notes = s.extra.get("notes", [])
        body = "\n".join(f"{i + 1}. {n}" for i, n in enumerate(notes)) if notes else "یادداشتی ثبت نشده است."
        await event.edit(f"📝 **یادداشت‌ها**\n\n{body}", buttons=panel_notes_buttons(s))
    elif view == "rem":
        rems = s.extra.get("reminders", [])
        now = time.time()
        body = (
            "\n".join(f"• {max(1, int((r['due'] - now) // 60))} دقیقه دیگر: {r['text']}" for r in rems)
            if rems else "یادآور فعالی وجود ندارد."
        )
        await event.edit(
            f"⏰ **یادآورها**\n\n{body}",
            buttons=[
                [Button.inline("➕ یادآور جدید (فرمت: دقیقه متن)", b"pnl:rem_add")],
                [Button.inline("🔙 بازگشت به پنل", b"pnl:home")],
            ],
        )
    elif view == "sched":
        sch = s.extra.get("sched", [])
        body = (
            "\n".join(
                f"• {datetime.fromtimestamp(x['due'], TEHRAN).strftime('%H:%M')}: {x['text']}"
                for x in sch
            )
            if sch else "پیام زمان‌بندی‌شده‌ای ثبت نشده است."
        )
        await event.edit(
            f"🗓 **زمان‌بندی ارسال**\n\n{body}",
            buttons=[
                [Button.inline("➕ زمان‌بندی جدید (فرمت: HH:MM متن)", b"pnl:sched_add")],
                [Button.inline("🔙 بازگشت به پنل", b"pnl:home")],
            ],
        )
    elif view == "cmds":
        cmds = s.extra.get("cmds", {})
        body = "\n".join(f"• `.{k}` ← {v}" for k, v in cmds.items()) if cmds else "دستور اختصاصی ثبت نشده است."
        await event.edit(f"🧩 **دستورهای اختصاصی**\n\n{body}", buttons=panel_cmds_buttons(s))
    elif view == "tools":
        await event.edit("🧰 **ابزارهای سریع**\nیکی از دکمه‌ها را بزن:", buttons=panel_tools_buttons(s))


@bot.on(events.NewMessage(pattern=r"^/panel$", func=lambda e: e.is_private))
async def on_panel_cmd(event):
    uid = event.sender_id
    if uid not in selves:
        await event.respond("❌ ابتدا با دکمه «🚀 ساخت سلف» یا `/login` سلف خود را روشن کنید.")
        return
    s = selves[uid]
    nm = s.extra.get("night_mode", {})
    await event.respond(
        f"🎛 **پنل کنترل سلف**\n"
        f"ساعت: {'🟢 روشن' if s.clock_cfg.get('enabled') else '⚪ خاموش'}\n"
        f"حالت شب: {'🟢 روشن' if nm.get('enabled') else '⚪ خاموش'} (`{nm.get('start', '23:30')}` - `{nm.get('end', '07:30')}`)\n"
        f"آنلاین همیشگی: {'🟢 روشن' if s.extra.get('always_online') else '⚪ خاموش'}\n"
        f"سین خودکار پیوی: {'👁 روشن' if s.extra.get('auto_seen_pv', True) else '🙈 خاموش'}\n"
        f"قفل پیوی: {'🔒 روشن' if s.extra.get('pv_lock') else '🔓 خاموش'} (استثنا: {len(s.extra.get('pv_allow', []))})\n"
        f"ضداسپم پیوی: {'🛡 روشن' if s.extra.get('antispam_pv') else '⚪ خاموش'}\n"
        f"منشی AFK: {'🟢 روشن' if s.afk else '⚪ خاموش'}",
        buttons=panel_home_buttons(),
    )


@bot.on(events.NewMessage(func=lambda e: (
    e.is_private
    and e.sender_id in panel_prompts
    and e.sender_id not in phone_login_state
    and e.sender_id not in pending_pass
    and e.sender_id not in pending_coin_receipt
    and e.sender_id not in admin_shop_prompts
)))
async def on_panel_prompt_input(event):
    text = (event.raw_text or "").strip()
    if not text or text.startswith("/"):
        return
    uid = event.sender_id
    prompt = panel_prompts.get(uid)
    s = selves.get(uid)
    if not prompt or not s:
        panel_prompts.pop(uid, None)
        return

    mode = prompt["mode"]
    data = prompt.setdefault("data", {})

    if mode == "night_set_time":
        panel_prompts.pop(uid, None)
        parts = text.split()
        s_t = parse_hhmm(parts[0]) if len(parts) >= 2 else None
        e_t = parse_hhmm(parts[1]) if len(parts) >= 2 else None
        if not s_t or not e_t:
            await event.respond("❌ فرمت صحیح: `23:30 07:30`", buttons=panel_night_buttons(s))
            return
        nm = s.extra.setdefault("night_mode", {})
        nm["start"] = s_t
        nm["end"] = e_t
        nm["enabled"] = True
        s.night_replied.clear()
        save_extra()
        await event.respond(f"🌙 بازه حالت شب به `{s_t}` تا `{e_t}` (وقت تهران) تنظیم و فعال شد.", buttons=panel_night_buttons(s))

    elif mode == "night_set_msg":
        panel_prompts.pop(uid, None)
        nm = s.extra.setdefault("night_mode", {})
        nm["message"] = text
        save_extra()
        await event.respond(f"✅ پیام حالت شب به‌روزرسانی شد:\n{text}", buttons=panel_night_buttons(s))

    elif mode == "pv_allow_add":
        panel_prompts.pop(uid, None)
        try:
            cleaned = re.sub(r"^(https?://)?t\.me/", "", text).lstrip("@")
            if cleaned.lstrip("-").isdigit():
                tid = int(cleaned)
            else:
                ent = await s.c.get_entity(cleaned)
                tid = utils.get_peer_id(ent)
            s.add_pv_allow(tid)
            await event.respond(f"✅ کاربر `{tid}` به لیست استثنای قفل پیوی اضافه شد.", buttons=panel_pv_allow_buttons(s))
        except Exception:
            await event.respond("❌ آیدی یا یوزرنیم معتبر نیست یا پیدا نشد.", buttons=panel_pv_allow_buttons(s))

    elif mode == "afk_text":
        panel_prompts.pop(uid, None)
        s.afk = text
        s.afk_since = time.time()
        s.replied = set()
        await event.respond(f"✅ منشی AFK روشن شد با متن:\n`{text}`", buttons=panel_afk_buttons(s))

    elif mode == "auto_step1_name":
        data["name"] = text.split()[0].lower()
        prompt["mode"] = "auto_step2_cmd"
        await event.respond("حالا **متن یا دستور** ارسالی را بفرست (مثلاً `/fish`):")

    elif mode == "auto_step2_cmd":
        data["text"] = text
        prompt["mode"] = "auto_step3_every"
        await event.respond("چند **ثانیه** یک‌بار ارسال شود؟ (حداقل ۶۰، مثلاً `600`):")

    elif mode == "auto_step3_every":
        every = max(60, int(text)) if text.isdigit() else 600
        data["every"] = every
        prompt["mode"] = "auto_step4_chat"
        await event.respond("در کدام گروه یا چت ارسال شود؟ (**@یوزرنیم** یا **آیدی عددی** بفرست):")

    elif mode == "auto_step4_chat":
        panel_prompts.pop(uid, None)
        name = data["name"]
        target = re.sub(r"^(https?://)?t\.me/", "", text).lstrip("@")
        try:
            ent = await s.c.get_entity(int(target) if target.lstrip("-").isdigit() else target)
            chat_id = utils.get_peer_id(ent)
        except Exception:
            await event.respond("❌ چت/گروه پیدا نشد. باید عضو آن باشید.")
            return
        s.tasks[name] = {"text": data["text"], "every": data["every"], "chat": chat_id, "enabled": True}
        save_auto()
        s.start_auto(name)
        await event.respond(f"✅ کار `{name}` ذخیره و روشن شد.", buttons=panel_auto_buttons(s))

    elif mode == "note_add":
        panel_prompts.pop(uid, None)
        s.extra.setdefault("notes", []).append(text)
        save_extra()
        await event.respond("✅ یادداشت ذخیره شد.", buttons=panel_notes_buttons(s))

    elif mode == "rem_add":
        panel_prompts.pop(uid, None)
        parts = text.split(maxsplit=1)
        if len(parts) != 2 or not parts[0].isdigit():
            await event.respond("❌ فرمت صحیح: `10 یادآوری مهم`")
            return
        due = time.time() + int(parts[0]) * 60
        s.extra.setdefault("reminders", []).append({"due": due, "text": parts[1], "chat": uid})
        save_extra()
        await event.respond(f"✅ یادآور برای {parts[0]} دقیقه دیگر ثبت شد.", buttons=panel_home_buttons())

    elif mode == "sched_add":
        panel_prompts.pop(uid, None)
        m = re.match(r"^(\d{1,2}):(\d{2})\s+([\s\S]+)$", text)
        if not m:
            await event.respond("❌ فرمت صحیح: `21:30 متن پیام`")
            return
        hh, mm, msg_txt = int(m.group(1)), int(m.group(2)), m.group(3)
        now = datetime.now(TEHRAN)
        target = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if target <= now:
            target += timedelta(days=1)
        s.extra.setdefault("sched", []).append({"due": target.timestamp(), "text": msg_txt, "chat": uid})
        save_extra()
        await event.respond(f"✅ ارسال برای ساعت {hh:02d}:{mm:02d} تنظیم شد.", buttons=panel_home_buttons())

    elif mode == "cmd_add":
        panel_prompts.pop(uid, None)
        parts = text.split(maxsplit=1)
        if len(parts) != 2:
            await event.respond("❌ فرمت صحیح: `سلام متن پاسخ`")
            return
        cname = parts[0].lower().lstrip(".")
        s.extra.setdefault("cmds", {})[cname] = parts[1]
        save_extra()
        await event.respond(f"✅ دستور `.{cname}` ذخیره شد.", buttons=panel_cmds_buttons(s))

    elif mode == "tool_calc":
        panel_prompts.pop(uid, None)
        try:
            res = safe_eval(ast.parse(text, mode="eval"))
            await event.respond(f"🧮 `{text}` = `{res}`", buttons=panel_tools_buttons(s))
        except Exception:
            await event.respond("❌ عبارت ریاضی نامعتبر است.", buttons=panel_tools_buttons(s))

    elif mode == "tool_font":
        panel_prompts.pop(uid, None)
        await event.respond("\n".join(make_font(text, u, l) for u, l in FONTS), buttons=panel_tools_buttons(s))

    elif mode == "tool_unit":
        panel_prompts.pop(uid, None)
        try:
            v, f, t = text.split()
            res = convert_unit(float(v), f, t)
            await event.respond(f"📐 `{v} {f}` = `{round(res, 4)} {t}`", buttons=panel_tools_buttons(s))
        except Exception:
            await event.respond("❌ فرمت صحیح: `10 km mile` یا `36 c f`", buttons=panel_tools_buttons(s))

    elif mode == "tool_qr":
        panel_prompts.pop(uid, None)
        img = make_qr(text)
        if not img:
            await event.respond("❌ ساخت QR امکان‌پذیر نیست.", buttons=panel_tools_buttons(s))
            return
        await event.respond(file=img, message="📷 کد QR آماده شد:", buttons=panel_tools_buttons(s))

    elif mode == "tool_tts":
        panel_prompts.pop(uid, None)
        mp3_path = f"pnl_tts_{uid}_{int(time.time())}.mp3"
        try:
            await synth_tts_audio(text[:500], mp3_path)
            await event.respond(file=mp3_path, message="🎙 فایل صوتی آماده شد:", buttons=panel_tools_buttons(s))
        except Exception as e:
            await event.respond(f"❌ خطا در ساخت صدا: {e}", buttons=panel_tools_buttons(s))
        finally:
            if os.path.exists(mp3_path):
                try:
                    os.remove(mp3_path)
                except Exception:
                    pass


@bot.on(events.NewMessage(pattern=r"^/start(?:\s+(\S+))?$", func=lambda e: e.is_private))
async def on_start(event):
    uid = event.sender_id
    pending_coin_receipt.pop(uid, None)
    admin_shop_prompts.pop(uid, None)
    panel_prompts.pop(uid, None)
    arg = (event.pattern_match.group(1) or "").strip()
    is_new = not known_user(uid)
    if arg.startswith("ref_") and arg[4:].isdigit() and is_new:
        ref = int(arg[4:])
        if ref != uid and known_user(ref) and str(uid) not in plus_ref_done:
            plus_ref_done[str(uid)] = ref
            add_coins(ref, REF_COINS)
            add_coins(uid, REF_NEW_COINS)
            try:
                await bot_for(ref).send_message(ref, f"🎉 یه نفر با لینک دعوت تو وارد شد! +{REF_COINS} سکه گرفتی.")
            except Exception:
                pass
    if str(uid) not in plus_users:
        plus_users[str(uid)] = int(time.time())
    save_plus_data()
    set_home(uid, CUR_AGENT.get())
    brand_prompts.pop(uid, None)
    await event.respond(start_text(), buttons=main_buttons(uid))


@bot.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id))
async def track_plus_users(event):
    k = str(event.sender_id)
    if k not in plus_users:
        plus_users[k] = int(time.time())
        save_plus_data()


async def top_coins_text(n=10):
    items = sorted(
        ((u, c) for u, c in game_coins.items() if u != ADMIN_ID or ADMIN_ID == 0),
        key=lambda x: -x[1],
    )[:n]
    if not items:
        return "هنوز کسی سکه نداره."
    medals = ["🥇", "🥈", "🥉"]
    lines = ["🏆 **ثروتمندترین‌ها**\n"]
    for i, (u, c) in enumerate(items):
        try:
            ent = await cur_bot().get_entity(u)
            name = ((getattr(ent, "first_name", "") or "") + " " + (getattr(ent, "last_name", "") or "")).strip() or str(u)
        except Exception:
            name = str(u)
        lines.append(f"{medals[i] if i < 3 else str(i + 1) + '.'} {name} — **{c:,}** سکه")
    return "\n".join(lines)


@bot.on(events.NewMessage(pattern=r"^/daily$", func=lambda e: e.is_private))
async def on_daily_cmd(event):
    uid = event.sender_id
    if uid == ADMIN_ID and ADMIN_ID != 0:
        await event.respond("تو ادمینی و سکه‌ات نامحدوده 😎")
        return
    if DAILY_COINS <= 0:
        await event.respond("هدیه روزانه فعلاً غیرفعاله.")
        return
    last = float(plus_daily.get(str(uid), 0))
    left = 86400 - (time.time() - last)
    if left > 0:
        await event.respond(f"⏳ هدیه امروزت رو گرفتی. {int(left // 3600)} ساعت و {int(left % 3600 // 60)} دقیقه دیگه بیا.")
        return
    plus_daily[str(uid)] = time.time()
    save_plus_data()
    add_coins(uid, DAILY_COINS)
    await event.respond(f"🎁 **{DAILY_COINS} سکه** هدیه روزانه گرفتی!\n🪙 موجودی: **{coins_text(uid)}**")


@bot.on(events.NewMessage(pattern=r"^/ref$", func=lambda e: e.is_private))
async def on_ref_cmd(event):
    me = await cur_bot().get_me()
    link = f"https://t.me/{me.username}?start=ref_{event.sender_id}"
    await event.respond(
        f"👥 **لینک دعوت تو**\n`{link}`\n\n"
        f"هر نفر جدید که با این لینک وارد بشه، **{REF_COINS} سکه** می‌گیری و اون هم **{REF_NEW_COINS} سکه** هدیه می‌گیره."
    )


@bot.on(events.NewMessage(pattern=r"^/top$", func=lambda e: e.is_private))
async def on_top_cmd(event):
    await event.respond(await top_coins_text())


@bot.on(events.NewMessage(pattern=r"^/transfer\s+(\d+)\s+(\d+)$", func=lambda e: e.is_private))
async def on_transfer_cmd(event):
    uid = event.sender_id
    to, amt = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    ok, err = do_transfer(uid, to, amt)
    if not ok:
        await event.respond(err)
        return
    await event.respond(f"✅ **{amt:,} سکه** به `{to}` منتقل شد.\n🪙 موجودی تو: **{coins_text(uid)}**")
    try:
        await bot_for(to).send_message(to, f"🎁 `{uid}` برات **{amt:,} سکه** فرستاد.\n🪙 موجودی: **{coins_text(to)}**")
    except Exception:
        pass


@bot.on(events.NewMessage(pattern=r"^/broadcast\s+([\s\S]+)$", func=lambda e: e.is_private))
async def on_broadcast_cmd(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    text = event.pattern_match.group(1).strip()
    ids = {int(k) for k in plus_users} | set(game_coins) | set(subs) | set(sessions)
    ids.discard(ADMIN_ID)
    msg = await event.respond(f"📣 در حال ارسال به {len(ids)} نفر…")
    ok = fail = 0
    for u in ids:
        for _ in range(2):
            try:
                await bot.send_message(u, text)
                ok += 1
                break
            except FloodWaitError as e:
                await asyncio.sleep(e.seconds + 1)
            except Exception:
                fail += 1
                break
        await asyncio.sleep(0.06)
    await msg.edit(f"📣 پایان ارسال\n✅ موفق: {ok}\n❌ ناموفق: {fail}")


@bot.on(events.NewMessage(pattern=r"^/stats$", func=lambda e: e.is_private))
async def on_admin_stats_cmd(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    active_subs = sum(1 for u in subs if has_sub(u) and u != ADMIN_ID)
    total_coins = sum(c for u, c in game_coins.items() if u != ADMIN_ID)
    await event.respond(
        "📊 **آمار VoltNet**\n"
        f"👥 کاربران ثبت‌شده: {len(plus_users)}\n"
        f"🟢 سلف روشن: {len(selves)} (نامحدود)\n"
        f"⏳ اشتراک فعال: {active_subs}\n"
        f"🪙 مجموع سکه کاربران: {total_coins:,}\n"
        f"🧑‍💼 نماینده‌ها: {len(agents_cfg)}\n"
        f"🤝 دعوت‌های موفق: {len(plus_ref_done)}"
    )


@bot.on(events.NewMessage(pattern=r"^/plus$", func=lambda e: e.is_private))
async def on_plus_cmd(event):
    txt = (
        "✨ **دستورات اضافه ربات**\n\n"
        "`/daily` ← هدیه روزانه سکه\n"
        "`/ref` ← لینک دعوت (سکه برای دعوت)\n"
        "`/top` ← ثروتمندترین‌ها\n"
        "`/transfer آیدی تعداد` ← انتقال سکه\n"
        "تو گروه بازی: `جدول` و `انتقال 50` (ریپلای)\n"
    )
    if event.sender_id == ADMIN_ID and ADMIN_ID != 0:
        txt += "\n**ادمین:**\n`/broadcast متن` ← پیام همگانی\n`/stats` ← آمار کلی"
    await event.respond(txt)


@bot.on(events.NewMessage(pattern=r"^/status$", func=lambda e: e.is_private))
async def on_status_cmd(event):
    await show_status(event)


@bot.on(events.NewMessage(pattern=r"^/setgamegroup(?:\s+(.+))?$", func=lambda e: e.is_private))
async def on_setgamegroup(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    raw = (event.pattern_match.group(1) or "").strip()
    if not raw:
        cur = get_game_group()
        await event.respond(
            f"🎮 گروه بازی فعلی: `{cur or 'تنظیم نشده'}`\n"
            "برای تنظیم: `/setgamegroup -1001234567890` یا `@username`\n"
            "برای خاموش کردن: `/setgamegroup off`"
        )
        return
    if raw.lower() in ("off", "none", "clear"):
        sys_cfg.pop("game_group", None)
        save_sys_cfg()
        await event.respond("✅ گروه بازی غیرفعال شد.")
        return
    target = int(raw) if raw.lstrip("-").isdigit() else raw
    try:
        ent = await bot.get_entity(target)
        peer_id = utils.get_peer_id(ent)
        sys_cfg["game_group"] = peer_id
        save_sys_cfg()
        await event.respond(f"✅ گروه بازی روی `{peer_id}` تنظیم شد.")
    except Exception as e:
        await event.respond(f"❌ گروه پیدا نشد: `{e}`")


@bot.on(events.NewMessage(pattern=r"^/addcoins (\d+) (-?\d+)$", func=lambda e: e.is_private))
async def on_addcoins(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    uid, amt = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    add_coins(uid, amt)
    await event.respond(f"✅ موجودی سکه `{uid}` اکنون: **{coins_text(uid)}**")


@bot.on(events.NewMessage(pattern=r"^/setmainbot(?:\s+(.+))?$", func=lambda e: e.is_private))
async def on_setmainbot(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    raw = (event.pattern_match.group(1) or "").strip()
    if not raw:
        cur = get_main_bot_url() or "تنظیم نشده"
        await event.respond(
            f"🔗 لینک ربات اصلی فعلی: `{cur}`\n"
            "برای تنظیم: `/setmainbot @username_ربات_اصلی`\n"
            "برای حذف: `/setmainbot off`"
        )
        return
    if raw.lower() in ("off", "none", "clear"):
        sys_cfg.pop("main_bot_username", None)
        save_sys_cfg()
        await event.respond("✅ دکمه لینک خرید مستقیم غیرفعال شد.")
        return
    cleaned = re.sub(r"^(https?://)?t\.me/", "", raw).lstrip("@").strip()
    sys_cfg["main_bot_username"] = cleaned
    save_sys_cfg()
    await event.respond(f"✅ دکمه «همین حالا خرید کن» روی `https://t.me/{cleaned}` تنظیم شد.")


@bot.on(events.NewMessage(pattern=r"^/setlog(?:\s+(.+))?$", func=lambda e: e.is_private))
async def on_setlog(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    raw = (event.pattern_match.group(1) or "").strip()
    if not raw:
        cur = get_log_channel()
        await event.respond(
            f"📢 کانال گزارش فعلی: `{cur or 'تنظیم نشده'}`\n"
            "برای تنظیم: `/setlog @username` یا `/setlog -1001234567890`\n"
            "برای خاموش کردن: `/setlog off`"
        )
        return
    if raw.lower() in ("off", "none", "clear"):
        sys_cfg["log_channel"] = None
        save_sys_cfg()
        await event.respond("✅ کانال گزارش خاموش شد.")
        return
    target = int(raw) if raw.lstrip("-").isdigit() else raw
    try:
        ent = await bot.get_entity(target)
        peer_id = utils.get_peer_id(ent)
        await bot.send_message(peer_id, "✅ کانال گزارش خرید و تست VoltNet با موفقیت متصل شد.")
        sys_cfg["log_channel"] = peer_id
        save_sys_cfg()
        await event.respond(f"✅ کانال گزارش روی `{peer_id}` تنظیم و تست شد.")
    except Exception as e:
        await event.respond(f"❌ اتصال به کانال انجام نشد: `{e}`")


@bot.on(events.NewMessage(pattern=r"^/users$", func=lambda e: e.is_private))
async def on_users(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    lines = [f"👥 سلف فعال: {len(selves)} (نامحدود)", ""]
    all_uids = set(subs.keys()) | set(game_coins.keys())
    for uid in list(all_uids)[:40]:
        on = "🟢" if uid in selves else "⚪"
        lines.append(f"{on} `{uid}` ← {left_text(uid)} | {coins_text(uid)}")
    lines.append("\nافزودن دستی روز: `/add آیدی روز`\nافزودن/کم کردن سکه: `/addcoins آیدی تعداد`")
    await event.respond("\n".join(lines))


@bot.on(events.NewMessage(pattern=r"^/add (\d+) (\d+)$", func=lambda e: e.is_private))
async def on_add(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    uid, days = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    await activate(uid, days)
    await send_purchase_log("ثبت دستی اشتراک", uid, f"اشتراک {days} روزه", "دستی توسط ادمین", bot_client=bot)
    await event.respond(f"✅ {days} روز به `{uid}` اضافه شد.")


@bot.on(events.NewMessage(pattern=r"^/addagent (\d+) (\d+)$", func=lambda e: e.is_private))
async def on_addagent(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    uid, days = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    await activate_agent(uid, days)
    await send_purchase_log("ثبت دستی نمایندگی", uid, f"نمایندگی {days} روزه", "دستی توسط ادمین")
    await event.respond(f"✅ `{uid}` به مدت {days} روز نماینده شد.")
    try:
        await bot.send_message(
            uid,
            f"🎉 نمایندگی VoltNet Self برات فعال شد ({days} روز)!\n\n"
            "۱) توکن ربات: `/setbottoken توکن`\n"
            "۲) کارت: `/setcard شماره‌کارت نام‌صاحب‌کارت`\n"
            "۳) وضعیت: `/agentstatus`",
        )
    except Exception:
        pass


@bot.on(events.NewMessage(pattern=r"^/agents$", func=lambda e: e.is_private))
async def on_agents(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    if not agents_cfg:
        await event.respond("نماینده‌ای ثبت نشده.\nافزودن: `/addagent آیدی روز`")
        return
    lines = ["🧑‍💼 **نماینده‌ها**"]
    for uid, a in agents_cfg.items():
        st = "🟢" if is_active_agent(uid) else "⚪"
        rev = sum(s.get("amount", 0) for s in a.get("sales", []))
        left = max(0, int((float(a.get("expires", 0) or 0) - time.time()) // 86400))
        lines.append(f"{st} `{uid}` — {a.get('commission', 20)}٪ — فروش: {rev:,} ت — {left} روز مونده")
    await event.respond("\n".join(lines))


@bot.on(events.NewMessage(pattern=r"^/setcommission (\d+) (\d+)$", func=lambda e: e.is_private))
async def on_setcommission(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    uid, pct = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    if uid not in agents_cfg:
        await event.respond("❌ همچین نماینده‌ای نیست.")
        return
    agents_cfg[uid]["commission"] = pct
    save_agents()
    await event.respond("✅ درصد نمایندگی تنظیم شد.")


@bot.on(events.NewMessage(pattern=r"^/setbottoken (.+)$", func=lambda e: e.is_private))
async def on_setbottoken(event):
    uid = event.sender_id
    if not is_active_agent(uid):
        await event.respond("❌ نمایندگیت فعال نیست.")
        return
    token = event.pattern_match.group(1).strip()
    if token == BOT_TOKEN or any(a.get("token") == token for u, a in agents_cfg.items() if u != uid):
        await event.respond("❌ این توکن قبلاً استفاده شده. یه ربات جدید بساز.")
        return
    agents_cfg[uid]["token"] = token
    save_agents()
    msg = await event.respond("⏳ در حال راه‌اندازی ربات نمایندگیت…")
    ok = await start_agent_bot(uid)
    await msg.edit("✅ ربات نمایندگیت روشن شد!" if ok else "❌ این توکن کار نکرد.")


@bot.on(events.NewMessage(pattern=r"^/setcard (\S+) (.+)$", func=lambda e: e.is_private))
async def on_setcard(event):
    uid = event.sender_id
    if not is_active_agent(uid):
        await event.respond("❌ نمایندگیت فعال نیست.")
        return
    agents_cfg[uid]["card_num"] = event.pattern_match.group(1)
    agents_cfg[uid]["card_owner"] = event.pattern_match.group(2)
    save_agents()
    await event.respond("✅ شماره کارتت ذخیره شد.")


@bot.on(events.NewMessage(pattern=r"^/agentstatus$", func=lambda e: e.is_private))
async def on_agentstatus(event):
    uid = event.sender_id
    a = agents_cfg.get(uid)
    if not a:
        await event.respond("نماینده نیستی.")
        return
    rev = sum(s.get("amount", 0) for s in a.get("sales", []))
    commission_amount = rev * a.get("commission", 20) // 100
    st = "🟢 فعال" if is_active_agent(uid) else "⚪ غیرفعال/تمام‌شده"
    left = max(0, int((float(a.get("expires", 0) or 0) - time.time()) // 86400))
    await event.respond(
        f"🧑‍💼 **وضعیت نمایندگی**\nوضعیت: {st}\nروز باقی‌مانده: {left}\n"
        f"ربات نمایندگی: {'روشن' if uid in agent_clients else 'خاموش'}\n"
        f"تعداد فروش: {len(a.get('sales', []))}\nمجموع فروش: {rev:,} تومان\n"
        f"سهم تو ({a.get('commission', 20)}٪): {commission_amount:,} تومان"
    )


def build_full_backup_payload():
    return {
        "sessions": sessions,
        "subs": subs,
        "auto": auto_cfg,
        "clock": clock_cfg,
        "extra": extra_cfg,
        "agents": agents_cfg,
        "leaderboard": leaderboard,
        "appkeys": appkeys,
        "sys_cfg": sys_cfg,
        "game_coins": game_coins,
        "plus": {
            "users": plus_users,
            "daily": plus_daily,
            "ref_done": plus_ref_done,
        },
    }


@bot.on(events.NewMessage(pattern=r"^/backupall$", func=lambda e: e.is_private))
async def on_backupall(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    await event.respond("📦 در حال آماده‌سازی بکاپ کامل…")
    data = build_full_backup_payload()
    buf = io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2, default=str).encode())
    buf.name = f"voltnet_full_backup_{int(time.time())}.json"
    await bot.send_file(
        ADMIN_ID, buf,
        caption="📦 بکاپ کامل VoltNet Self\nبرای بازگردانی روی همین فایل ریپلای کن و `/restoreall` بزن.",
    )


@bot.on(events.NewMessage(pattern=r"^/restoreall$", func=lambda e: e.is_private))
async def on_restoreall(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    reply = event.message if event.document else await event.get_reply_message()
    if not reply or not reply.document:
        await event.respond("❌ اول روی فایل بکاپ ریپلای کن و بعد `/restoreall` بزن.")
        return
    msg = await event.respond("⏳ در حال بازگردانی…")
    try:
        raw = await reply.download_media(file=bytes)
        data = json.loads(raw.decode("utf-8"))

        if not isinstance(data, dict) or not all(isinstance(data.get(k), dict) for k in ("sessions", "subs", "game_coins")):
            raise ValueError("این فایل بکاپ VoltNet نیست")
        # بکاپ ایمنی از وضعیت فعلی قبل از جایگزینی
        with open(os.path.join(DATA_DIR, "before_restore.json"), "w", encoding="utf-8") as f:
            json.dump(build_full_backup_payload(), f, ensure_ascii=False, default=str)

        def conv(d):
            return {int(k): v for k, v in d.items()} if isinstance(d, dict) else {}

        sessions.clear(); sessions.update(conv(data.get("sessions", {})))
        subs.clear(); subs.update(conv(data.get("subs", {})))
        auto_cfg.clear(); auto_cfg.update(conv(data.get("auto", {})))
        clock_cfg.clear(); clock_cfg.update(conv(data.get("clock", {})))
        extra_cfg.clear(); extra_cfg.update(conv(data.get("extra", {})))
        agents_cfg.clear(); agents_cfg.update(conv(data.get("agents", {})))
        leaderboard.clear(); leaderboard.update(conv(data.get("leaderboard", {})))
        game_coins.clear(); game_coins.update({int(k): int(v) for k, v in data.get("game_coins", {}).items()})
        appkeys.clear(); appkeys.update({str(k): int(v) for k, v in data.get("appkeys", {}).items()})
        sys_cfg.clear(); sys_cfg.update(data.get("sys_cfg", {}))

        plus_block = data.get("plus", {})
        if isinstance(plus_block, dict):
            if isinstance(plus_block.get("users"), dict):
                plus_users.clear(); plus_users.update({str(k): v for k, v in plus_block["users"].items()})
            if isinstance(plus_block.get("daily"), dict):
                plus_daily.clear(); plus_daily.update({str(k): v for k, v in plus_block["daily"].items()})
            if isinstance(plus_block.get("ref_done"), dict):
                plus_ref_done.clear(); plus_ref_done.update({str(k): v for k, v in plus_block["ref_done"].items()})

        await save_sessions()
        save_subs(); save_auto(); save_clock()
        save_extra(); save_agents(); save_leaderboard(); save_appkeys(); save_sys_cfg(); save_game_coins(); save_plus_data()

        for uid in list(selves):
            try:
                await selves.pop(uid).stop()
            except Exception:
                pass
        await load_all()

        for uid, c in list(agent_clients.items()):
            try:
                await c.disconnect()
            except Exception:
                pass
        agent_clients.clear()
        for uid, a in list(agents_cfg.items()):
            if a.get("enabled") and a.get("token") and is_active_agent(uid):
                try:
                    await start_agent_bot(uid)
                except Exception as e:
                    print("agent restore error:", uid, e)

        await msg.edit(f"✅ بازگردانی کامل شد.\n🟢 {len(selves)} سلف روشن.")
    except Exception as e:
        print("restoreall error:", e)
        await msg.edit(f"❌ بازگردانی انجام نشد: {e}")


@bot.on(events.NewMessage(pattern=r"^/(buy|buycoins)$", func=lambda e: e.is_private))
async def on_buycoins_cmd(event):
    await show_coin_plans(event)


@bot.on(events.NewMessage(pattern=r"^/shop$", func=lambda e: e.is_private))
async def on_shop_cmd(event):
    await show_coin_shop(event)


@bot.on(events.NewMessage(pattern=r"^/cancel$", func=lambda e: e.is_private))
async def on_cancel(event):
    pending_coin_receipt.pop(event.sender_id, None)
    admin_shop_prompts.pop(event.sender_id, None)
    panel_prompts.pop(event.sender_id, None)
    brand_prompts.pop(event.sender_id, None)
    await cleanup_phone_login(event.sender_id, logout_client=False)
    await event.respond("انصراف داده شد.")


@bot.on(events.NewMessage(pattern=r"^/clock$", func=lambda e: e.is_private))
async def on_clock_cmd(event):
    await show_clock_panel(event)


@bot.on(events.NewMessage(pattern=r"^/logout$", func=lambda e: e.is_private))
async def on_logout_cmd(event):
    await do_logout(event)


@bot.on(events.NewMessage(pattern=r"^/login$", func=lambda e: e.is_private))
async def on_login_cmd(event):
    await do_login(event)


@bot.on(events.NewMessage(pattern=r"^/appkeytoggle$", func=lambda e: e.is_private))
async def on_appkeytoggle(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    sys_cfg["appkey_enabled"] = not appkey_enabled()
    save_sys_cfg()
    await event.respond("✅ کلید اندروید روشن شد." if appkey_enabled() else APPKEY_PAUSED_TEXT)


@bot.on(events.NewMessage(pattern=r"^/appkey$", func=lambda e: e.is_private))
async def on_appkey(event):
    if not appkey_enabled():
        await event.respond(APPKEY_PAUSED_TEXT)
        return
    uid = event.sender_id
    key = ensure_appkey(uid)
    await event.respond(
        f"🔑 **کلید برنامهٔ اندروید**\n`{key}`\n\nاین کلید را در برنامه وارد کن.",
        buttons=[[Button.inline("🔁 ساخت کلید جدید", b"newkey")]],
    )


@bot.on(events.NewMessage(pattern=r"^/newappkey$", func=lambda e: e.is_private))
async def on_newappkey(event):
    if not appkey_enabled():
        await event.respond(APPKEY_PAUSED_TEXT)
        return
    uid = event.sender_id
    set_appkey(uid, new_appkey())
    await event.respond(f"✅ کلید جدید ساخته شد:\n`{get_appkey(uid)}`")


@bot.on(events.CallbackQuery)
async def on_button(event):
    data = event.data
    if data.startswith((b"cg:", b"br:", b"ag:")):
        return
    uid = event.sender_id

    if data.startswith(b"sadm:"):
        if uid != ADMIN_ID or ADMIN_ID == 0:
            await event.answer("فقط ادمین", alert=True)
            return
        await event.answer()
        sub = data.decode()[5:]
        if sub == "home":
            admin_shop_prompts.pop(ADMIN_ID, None)
            await event.edit(
                "⚙️ **مدیریت سکه، قیمت‌ها و محصولات فروشگاه**\nیکی از بخش‌ها را انتخاب کن:",
                buttons=admin_shop_home_buttons(),
            )
        elif sub == "packs":
            lines = ["🪙 **بسته‌های خرید سکه فعلی:**\n"]
            for i, p in enumerate(get_coin_packs(), 1):
                lines.append(f"{i}. **{p['name']}** → `{p['coins']:,}` سکه | **{price_text(p['price'])}** تومان")
            await event.edit("\n".join(lines), buttons=admin_packs_buttons())
        elif sub == "pack_add":
            admin_shop_prompts[ADMIN_ID] = {"mode": "pack_add"}
            await event.respond(
                "➕ **افزودن بسته سکه جدید**\n"
                "اطلاعات را با فرمت زیر بفرست:\n"
                "`نام بسته | تعداد سکه | قیمت به تومان`\n\n"
                "مثال:\n`۵۰۰ سکه | 500 | 110000`"
            )
        elif sub.startswith("pack_edit:"):
            idx = int(sub.split(":")[1])
            packs = get_coin_packs()
            if idx < len(packs):
                cur = packs[idx]
                admin_shop_prompts[ADMIN_ID] = {"mode": "pack_edit", "idx": idx}
                await event.respond(
                    f"✏️ **ویرایش بسته:** {cur['name']} ({cur['coins']} سکه / {cur['price']} تومان)\n\n"
                    "مقادیر جدید را با فرمت زیر بفرست:\n"
                    "`نام جدید | تعداد سکه جدید | قیمت جدید به تومان`\n\n"
                    "مثال:\n`۱۰۰ سکه ویژه | 100 | 30000`"
                )
        elif sub.startswith("pack_del:"):
            idx = int(sub.split(":")[1])
            packs = get_coin_packs()
            if idx < len(packs):
                packs.pop(idx)
                save_sys_cfg()
            await event.edit("🗑 بسته سکه حذف شد.", buttons=admin_packs_buttons())
        elif sub == "prods":
            lines = ["🛒 **محصولات فروشگاه (قابل خرید با سکه):**\n"]
            for i, p in enumerate(get_shop_products(), 1):
                kind = f"({p['days']} روز سلف)" if p.get("days", 0) > 0 else "(محصول سفارشی)"
                lines.append(f"{i}. **{p['name']}** → **{p['coins']:,} سکه** {kind}")
            await event.edit("\n".join(lines), buttons=admin_prods_buttons())
        elif sub == "prod_add":
            admin_shop_prompts[ADMIN_ID] = {"mode": "prod_add"}
            await event.respond(
                "➕ **افزودن محصول جدید به فروشگاه**\n"
                "اطلاعات را با فرمت زیر بفرست:\n"
                "`نام محصول | قیمت به سکه | تعداد روز سلف | توضیحات کوتاه`\n\n"
                "• اگر محصول اشتراک سلف است، تعداد روز را بنویس (مثل `15`)\n"
                "• اگر محصول غیراشتراکی است (مثل کانفیگ یا خدمات)، تعداد روز را `0` بگذار.\n\n"
                "مثال:\n`اشتراک ۱۵ روزه سلف | 110 | 15 | تمدید ۱۵ روز سلف`"
            )
        elif sub.startswith("prod_edit:"):
            idx = int(sub.split(":")[1])
            prods = get_shop_products()
            if idx < len(prods):
                cur = prods[idx]
                admin_shop_prompts[ADMIN_ID] = {"mode": "prod_edit", "idx": idx}
                await event.respond(
                    f"✏️ **ویرایش محصول:** {cur['name']} ({cur['coins']} سکه / {cur.get('days', 0)} روز)\n\n"
                    "مقادیر جدید را با فرمت زیر بفرست:\n"
                    "`نام جدید | قیمت جدید به سکه | تعداد روز سلف | توضیحات`"
                )
        elif sub.startswith("prod_del:"):
            idx = int(sub.split(":")[1])
            prods = get_shop_products()
            if idx < len(prods):
                prods.pop(idx)
                save_sys_cfg()
            await event.edit("🗑 محصول حذف شد.", buttons=admin_prods_buttons())
        elif sub == "initcoins":
            admin_shop_prompts[ADMIN_ID] = {"mode": "initcoins"}
            await event.respond(
                f"🎁 مقدار فعلی سکه اولیه کاربران جدید: **{get_initial_coins():,} سکه**\n"
                "عدد جدید را بفرست (مثلاً `0` یا `50`):"
            )
        return

    if data.startswith(b"pnl:"):
        await event.answer()
        cmd_str = data.decode()[4:]
        s = selves.get(uid)
        if cmd_str in ("main", "home", "night", "clock", "afk", "auto", "notes", "rem", "sched", "cmds", "tools"):
            await open_panel_view(event, cmd_str)
        elif not s:
            await event.respond("❌ ابتدا سلف خود را روشن کنید: /login")
        elif cmd_str == "night_tog":
            nm = s.extra.setdefault("night_mode", {})
            nm["enabled"] = not bool(nm.get("enabled"))
            s.night_replied.clear()
            save_extra()
            await open_panel_view(event, "night")
        elif cmd_str == "night_set_time":
            panel_prompts[uid] = {"mode": "night_set_time", "data": {}}
            await event.respond("ساعت شروع و پایان حالت شب به وقت تهران را بفرست (مثلاً `23:30 07:30`):")
        elif cmd_str == "night_set_msg":
            panel_prompts[uid] = {"mode": "night_set_msg", "data": {}}
            await event.respond("متن پیام استراحت برای حالت شب را بفرست:")
        elif cmd_str == "t_online":
            await s.set_always_online(not bool(s.extra.get("always_online")))
            await event.respond(
                "✅ آنلاین همیشگی روشن شد." if s.extra.get("always_online") else "⚪ آنلاین همیشگی خاموش شد.",
                buttons=panel_tools_buttons(s),
            )
        elif cmd_str == "t_seen":
            cur = bool(s.extra.get("auto_seen_pv", True))
            s.extra["auto_seen_pv"] = not cur
            save_extra()
            await event.respond(
                "👁 سین خودکار پیوی روشن شد." if not cur else "🙈 سین خودکار پیوی خاموش شد.",
                buttons=panel_tools_buttons(s),
            )
        elif cmd_str == "t_pvlock":
            s.extra["pv_lock"] = not bool(s.extra.get("pv_lock"))
            save_extra()
            await event.respond(
                "🔒 قفل پیوی برای همه روشن شد." if s.extra.get("pv_lock") else "🔓 قفل پیوی خاموش شد.",
                buttons=panel_tools_buttons(s),
            )
        elif cmd_str == "t_antispam":
            s.extra["antispam_pv"] = not bool(s.extra.get("antispam_pv"))
            save_extra()
            await event.respond(
                "🛡 ضداسپم پیوی روشن شد." if s.extra.get("antispam_pv") else "⚪ ضداسپم پیوی خاموش شد.",
                buttons=panel_tools_buttons(s),
            )
        elif cmd_str == "pv_allow_add":
            panel_prompts[uid] = {"mode": "pv_allow_add", "data": {}}
            await event.respond("آیدی عددی یا @یوزرنیم کاربری که می‌خواهی در قفل پیوی استثنا شود را بفرست:")
        elif cmd_str == "pv_allow_list":
            allow = s.extra.get("pv_allow", [])
            body = "\n".join(f"• `{x}`" for x in allow) if allow else "هیچ کاربری در لیست استثنا نیست."
            await event.edit(f"🛡 **کاربران استثنا در قفل پیوی**\n\n{body}", buttons=panel_pv_allow_buttons(s))
        elif cmd_str.startswith("pv_allow_del:"):
            tid = int(cmd_str.split(":", 1)[1])
            s.remove_pv_allow(tid)
            await event.edit("🗑 از لیست استثنا حذف شد.", buttons=panel_pv_allow_buttons(s))
        elif cmd_str == "afk_off":
            s.afk = None
            await open_panel_view(event, "afk")
        elif cmd_str == "afk_on_def":
            s.afk = "الان در دسترس نیستم"
            s.afk_since = time.time()
            s.replied = set()
            await open_panel_view(event, "afk")
        elif cmd_str == "afk_set":
            panel_prompts[uid] = {"mode": "afk_text", "data": {}}
            await event.respond("متن دلیل منشی خودکار را بفرست:")
        elif cmd_str == "auto_add":
            panel_prompts[uid] = {"mode": "auto_step1_name", "data": {}}
            await event.respond("اسم کوتاه برای کار خودکار بفرست (مثلاً `fish`):")
        elif cmd_str.startswith("auto_tog:"):
            name = cmd_str.split(":", 1)[1]
            t = s.tasks.get(name)
            if t:
                if not t.get("enabled") and not t.get("chat"):
                    await event.respond("❌ ابتدا چت/گروه این کار را مشخص کنید.")
                    return
                t["enabled"] = not t.get("enabled")
                save_auto()
                if t["enabled"]:
                    s.start_auto(name)
                else:
                    s.stop_auto(name)
                await open_panel_view(event, "auto")
        elif cmd_str.startswith("auto_del:"):
            name = cmd_str.split(":", 1)[1]
            s.stop_auto(name)
            s.tasks.pop(name, None)
            save_auto()
            await open_panel_view(event, "auto")
        elif cmd_str == "note_add":
            panel_prompts[uid] = {"mode": "note_add", "data": {}}
            await event.respond("متن یادداشت جدید را بفرست:")
        elif cmd_str.startswith("note_del:"):
            idx = int(cmd_str.split(":", 1)[1])
            notes = s.extra.get("notes", [])
            if 0 <= idx < len(notes):
                notes.pop(idx)
                save_extra()
            await open_panel_view(event, "notes")
        elif cmd_str == "rem_add":
            panel_prompts[uid] = {"mode": "rem_add", "data": {}}
            await event.respond("دقیقه و متن را بفرست (مثلاً `15 بررسی سرور`):")
        elif cmd_str == "sched_add":
            panel_prompts[uid] = {"mode": "sched_add", "data": {}}
            await event.respond("ساعت و متن را بفرست (مثلاً `21:30 ارسال گزارش`):")
        elif cmd_str == "cmd_add":
            panel_prompts[uid] = {"mode": "cmd_add", "data": {}}
            await event.respond("نام دستور و متن پاسخ را بفرست (مثلاً `سلام چطوری؟`):")
        elif cmd_str.startswith("cmd_del:"):
            cname = cmd_str.split(":", 1)[1]
            s.extra.get("cmds", {}).pop(cname, None)
            save_extra()
            await open_panel_view(event, "cmds")
        elif cmd_str == "t_date":
            now = datetime.now(TEHRAN)
            await event.respond(f"📅 شمسی: **{jalali_str(now)}**\n📅 میلادی: {now.strftime('%Y-%m-%d')}", buttons=panel_tools_buttons(s))
        elif cmd_str == "t_dice":
            await event.respond(f"🎲 عدد تاس: **{random.randint(1, 6)}**", buttons=panel_tools_buttons(s))
        elif cmd_str == "t_roll":
            await event.respond(f"🎯 عدد شانس (۱ تا ۱۰۰): **{random.randint(1, 100)}**", buttons=panel_tools_buttons(s))
        elif cmd_str == "t_flip":
            await event.respond(f"🪙 {random.choice(['شیر', 'خط'])}", buttons=panel_tools_buttons(s))
        elif cmd_str == "t_calc":
            panel_prompts[uid] = {"mode": "tool_calc", "data": {}}
            await event.respond("عبارت ریاضی را بفرست (مثلاً `(2+2)*5`):")
        elif cmd_str == "t_font":
            panel_prompts[uid] = {"mode": "tool_font", "data": {}}
            await event.respond("متن انگلیسی را بفرست:")
        elif cmd_str == "t_unit":
            panel_prompts[uid] = {"mode": "tool_unit", "data": {}}
            await event.respond("فرمت تبدیل واحد را بفرست (مثلاً `10 km mile` یا `36 c f`):")
        elif cmd_str == "t_qr":
            panel_prompts[uid] = {"mode": "tool_qr", "data": {}}
            await event.respond("متن یا لینک موردنظر برای QR را بفرست:")
        elif cmd_str == "t_tts":
            panel_prompts[uid] = {"mode": "tool_tts", "data": {}}
            await event.respond("متن فارسی برای تبدیل به صدا را بفرست:")
        elif cmd_str == "t_sess":
            await event.respond(await s.get_sessions_text(), buttons=panel_tools_buttons(s))
        elif cmd_str == "t_bkp":
            await s.send_backup_to_saved()
            await event.respond("✅ بکاپ به پیام‌های ذخیره‌شده فرستاده شد.", buttons=panel_tools_buttons(s))
        return

    if data == b"login":
        await event.answer(); await do_login(event)
    elif data == b"logout":
        await event.answer(); await do_logout(event)
    elif data in (b"buy", b"buycoins"):
        await event.answer(); await show_coin_plans(event)
    elif data == b"cshop":
        await event.answer(); await show_coin_shop(event)
    elif data == b"trial":
        await event.answer(); await give_trial(event)
    elif data == b"status":
        await event.answer(); await show_status(event)
    elif data == b"ckp":
        await event.answer(); await show_clock_panel(event)
    elif data.startswith(b"ck:"):
        await clock_action(event)
    elif data.startswith(b"cplan:"):
        await event.answer(); await choose_coin_plan(event)
    elif data.startswith(b"buyprod:"):
        await event.answer(); await buy_product_with_coins(event)
    elif data.startswith((b"cok:", b"cno:")):
        await admin_decide_coins(event)
    elif data == b"newkey":
        await event.answer()
        if not appkey_enabled():
            await event.respond(APPKEY_PAUSED_TEXT)
            return
        set_appkey(uid, new_appkey())
        await event.respond(f"✅ کلید جدید ساخته شد:\n`{get_appkey(uid)}`")
    elif data == b"appkey":
        await event.answer()
        await on_appkey(event)
    elif data == b"adm_users":
        await event.answer()
        if uid == ADMIN_ID and ADMIN_ID != 0:
            await on_users(event)
    elif data == b"adm_agents":
        await event.answer()
        if uid == ADMIN_ID and ADMIN_ID != 0:
            await on_agents(event)
    elif data == b"adm_backup":
        await event.answer()
        if uid == ADMIN_ID and ADMIN_ID != 0:
            await on_backupall(event)
    elif data == b"agent_status":
        await event.answer()
        await on_agentstatus(event)


@bot.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id in pending_pass))
async def on_password(event):
    text = event.raw_text or ""
    if text.startswith("/"):
        return
    fut = pending_pass.get(event.sender_id)
    if fut and not fut.done():
        fut.set_result(text)
    try:
        await event.delete()
    except Exception:
        pass


@bot.on(events.NewMessage(func=lambda e: (
    e.is_private
    and e.sender_id in pending_coin_receipt
    and pending_coin_receipt[e.sender_id][0] == agent_id_of(e.client)
    and e.sender_id not in phone_login_state
    and e.sender_id not in pending_pass
)))
async def on_coin_receipt(event):
    text = event.raw_text or ""
    if text.startswith("/") or not (event.photo or text):
        return
    uid = event.sender_id
    i = pending_coin_receipt.pop(uid)[1]
    packs = get_coin_packs()
    if i >= len(packs):
        await event.respond("❌ این بسته دیگر معتبر نیست. دوباره انتخاب کن: /buycoins")
        return
    cp = packs[i]
    sender = await event.get_sender()
    uname = f"@{sender.username}" if getattr(sender, "username", None) else "-"
    owner = owner_id()
    if not owner:
        await event.respond("⚠️ شناسه ادمین (`ADMIN_ID`) تنظیم نشده است.")
        return
    try:
        await cur_bot().forward_messages(owner, event.message)
        await cur_bot().send_message(
            owner,
            f"🪙 درخواست خرید سکه\n👤 `{uid}` ({uname})\n"
            f"📦 {cp['name']} ({cp['coins']:,} سکه) — {price_text(pack_price(cp))} تومان",
            buttons=[
                [
                    Button.inline("✅ تایید و واریز سکه", f"cok:{uid}:{cp['id']}".encode()),
                    Button.inline("❌ رد", f"cno:{uid}".encode()),
                ]
            ],
        )
        await event.respond("✅ رسیدت برای مدیر ربات ارسال شد. بعد از تایید، سکه‌ها به حسابت واریز می‌شوند.")
    except Exception as e:
        print("coin receipt forward error:", e)
        await event.respond("❌ ارسال رسید به ادمین با خطا مواجه شد.")


async def activate(uid, days):
    uid = int(uid)
    add_days(uid, days)
    if uid in sessions and uid not in selves:
        try:
            await start_user(uid, sessions[uid])
        except Exception as e:
            print("restart error:", e)
    try:
        note = agent_brand(home_agent(uid)).get("activated", "")
        await bot_for(uid).send_message(uid, f"🎉 اشتراکت فعال شد. باقی‌مانده: {left_text(uid)}\n{note}")
    except Exception:
        pass


async def show_coin_plans(event):
    uid = event.sender_id
    packs = get_coin_packs()
    rows = [
        [Button.inline(f"🪙 {p['name']} ({p['coins']:,} سکه) — {price_text(pack_price(p))} تومان", f"cplan:{i}".encode())]
        for i, p in enumerate(packs)
    ]
    rows.append([Button.inline("🛒 رفتن به فروشگاه (خرید با سکه)", b"cshop")])
    btn_buy = buy_now_button()
    if btn_buy:
        rows.append([btn_buy])
    await event.respond(
        f"{brand('🪙 **خرید سکه VoltNet**')}\n"
        f"موجودی فعلی شما: **{coins_text(uid)}**\n\n"
        "یکی از بسته‌های سکه را انتخاب کن:",
        buttons=rows,
    )


async def choose_coin_plan(event):
    uid = event.sender_id
    i = int(event.data.decode().split(":")[1])
    packs = get_coin_packs()
    if i >= len(packs):
        return
    cp = packs[i]
    card, holder = CARD_NUMBER, CARD_OWNER
    if CUR_AGENT.get():
        a = agents_cfg.get(CUR_AGENT.get(), {})
        card, holder = a.get("card_num"), a.get("card_owner") or "-"
        if not card:
            await event.respond("⚠️ هنوز شماره کارتی برای این ربات ثبت نشده.")
            return
    pay_note = agent_brand().get("pay", "")
    pending_coin_receipt[uid] = (CUR_AGENT.get(), i)
    await event.respond(
        f"🪙 بسته **{cp['name']}** ({cp['coins']:,} سکه)\n"
        f"مبلغ قابل پرداخت: **{price_text(pack_price(cp))}** تومان\n\n"
        f"کارت‌به‌کارت کن به:\n`{card}`\n👤 {holder}\n{pay_note}\n\n"
        "📸 بعد از پرداخت، عکس رسید (یا شماره پیگیری) رو همین‌جا بفرست.\nانصراف: /cancel"
    )


async def admin_decide_coins(event):
    owner = owner_id()
    if not owner or event.sender_id != owner:
        await event.answer("فقط مدیر ربات", alert=True)
        return
    key = (CUR_AGENT.get(), event.message_id)
    if key in decided_receipts:
        await event.answer("قبلاً بررسی شده.", alert=True)
        return
    parts = event.data.decode().split(":")
    uid = int(parts[1])
    if parts[0] == "cok":
        cp = next((p for p in get_coin_packs() if p["id"] == parts[2]), None)
        if not cp:
            await event.answer("این بسته تغییر کرده یا حذف شده است.", alert=True)
            return
        aid = CUR_AGENT.get()
        price = pack_price(cp)
        # نماینده فقط از موجودی سکه خودش می‌تواند بفروشد
        if aid and aid != ADMIN_ID and get_coins(aid) < cp["coins"]:
            await event.answer("موجودی سکه‌ات کافی نیست. اول از ربات اصلی سکه بخر.", alert=True)
            return
        decided_receipts.add(key)
        if aid:
            add_coins(aid, -cp["coins"])
            agents_cfg[aid].setdefault("sales", []).append({"uid": uid, "amount": price, "ts": time.time()})
            save_agents()
        add_coins(uid, cp["coins"])
        await send_purchase_log("خرید سکه", uid, f"{cp['name']} ({cp['coins']:,} سکه)", price)
        try:
            await cur_bot().send_message(
                uid,
                f"🎉 **{cp['coins']:,} سکه** به حسابت واریز شد!\n"
                f"🪙 موجودی فعلی: **{coins_text(uid)}**\n"
                "برای خرید اشتراک سلف یا محصولات دیگر، دکمه «🛒 فروشگاه» را بزن.",
                buttons=[[Button.inline("🛒 رفتن به فروشگاه", b"cshop")]],
            )
        except Exception:
            pass
        await event.edit(f"✅ تایید شد: `{uid}` ← +{cp['coins']:,} سکه")
    else:
        decided_receipts.add(key)
        try:
            await cur_bot().send_message(uid, "❌ رسید خرید سکه تایید نشد. اگر اشتباهی رخ داده با پشتیبانی در تماس باش.")
        except Exception:
            pass
        await event.edit(f"❌ رد شد: `{uid}`")


async def show_coin_shop(event):
    uid = event.sender_id
    prods = get_shop_products()
    lines = [
        brand("🛒 **فروشگاه VoltNet (پرداخت با سکه)**"),
        f"🪙 موجودی شما: **{coins_text(uid)}**",
        f"⏳ اشتراک سلف فعلی: **{left_text(uid)}**\n",
    ]
    rows = []
    for i, p in enumerate(prods):
        desc = f" — {p['desc']}" if p.get("desc") else ""
        lines.append(f"• **{p['name']}**: `{p['coins']:,} سکه`{desc}")
        rows.append([Button.inline(f"🛍 خرید {p['name']} ({p['coins']:,} سکه)", f"buyprod:{i}".encode())])
    rows.append([Button.inline("🪙 شارژ سکه (خرید سکه)", b"buycoins")])
    await event.respond("\n".join(lines), buttons=rows)


async def buy_product_with_coins(event):
    uid = event.sender_id
    i = int(event.data.decode().split(":")[1])
    prods = get_shop_products()
    if i >= len(prods):
        return
    p = prods[i]
    cost = int(p["coins"])
    if not (uid == ADMIN_ID and ADMIN_ID != 0) and get_coins(uid) < cost:
        await event.respond(
            f"❌ سکه‌ات کافی نیست!\n"
            f"قیمت **{p['name']}**: `{cost:,} سکه`\n"
            f"موجودی فعلی تو: **{coins_text(uid)}**",
            buttons=[[Button.inline("🪙 خرید سکه", b"buycoins")]],
        )
        return

    add_coins(uid, -cost)
    days = int(p.get("days", 0))
    if days > 0:
        await activate(uid, days)
        await send_purchase_log(
            "خرید اشتراک از فروشگاه سکه",
            uid,
            p["name"],
            f"{cost:,} سکه",
            bot_client=bot,
        )
        await event.respond(
            f"✅ **{p['name']}** با **{cost:,} سکه** فعال شد!\n"
            f"⏳ اشتراک باقی‌مانده: **{left_text(uid)}**\n"
            f"🪙 موجودی باقی‌مانده: **{coins_text(uid)}**"
        )
    else:
        await send_purchase_log(
            "خرید محصول سفارشی از فروشگاه سکه",
            uid,
            p["name"],
            f"{cost:,} سکه",
            bot_client=bot,
        )
        if owner_id():
            try:
                await cur_bot().send_message(
                    owner_id(),
                    f"🛍 **سفارش جدید از فروشگاه سکه**\n"
                    f"👤 کاربر: `{uid}`\n"
                    f"📦 محصول: **{p['name']}**\n"
                    f"🪙 مبلغ کسرشده: `{cost:,} سکه`",
                )
            except Exception:
                pass
        await event.respond(
            f"✅ سفارش **{p['name']}** با موفقیت ثبت شد و `{cost:,} سکه` کسر گردید.\n"
            f"🪙 موجودی باقی‌مانده: **{coins_text(uid)}**\n"
            "سفارش برای مدیر ربات ارسال شد."
        )


FA_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


@bot.on(events.NewMessage(func=lambda e: e.is_group and e.chat_id == game_group_for(e.client)))
async def on_game_group_message(event):
    raw = (event.raw_text or "").strip().translate(FA_DIGITS)
    uid = event.sender_id
    if not uid:
        return

    if raw == "جدول":
        await event.reply(await top_coins_text())
        return

    m_tr = re.match(r"^انتقال\s+(\d+)$", raw)
    if m_tr:
        rep = await event.get_reply_message()
        if not rep or not rep.sender_id:
            await event.reply("روی پیام کسی که می‌خوای سکه بدی ریپلای کن و بنویس: `انتقال 50`")
            return
        to = int(rep.sender_id)
        amt = int(m_tr.group(1))
        ok, err = do_transfer(uid, to, amt)
        if not ok:
            await event.reply(err)
            return
        await event.reply(f"✅ **{amt:,} سکه** منتقل شد.\n🪙 موجودی تو: **{coins_text(uid)}**")
        return

    if raw == "موجودی":
        target_uid = uid
        reply = await event.get_reply_message()
        if reply and reply.sender_id:
            r_sender = await reply.get_sender()
            if r_sender and not getattr(r_sender, "bot", False):
                target_uid = int(reply.sender_id)
        try:
            ent = await cur_bot().get_entity(target_uid)
            uname = ((getattr(ent, "first_name", "") or "") + " " + (getattr(ent, "last_name", "") or "")).strip() or str(target_uid)
        except Exception:
            uname = str(target_uid)

        await event.reply(
            f"🪪 **{uname}**\n"
            f"⏳ زمان باقی‌مانده: **{left_text(target_uid)}**\n"
            f"🪙 سکه باقی‌مانده: **{coins_text(target_uid)}**"
        )
        return

    m = re.match(r"^بازی\s+(\d+)$", raw)
    if m:
        bet = int(m.group(1))
        if bet < 1 or bet > 100000:
            await event.reply("❌ مبلغ بازی باید بین ۱ تا ۱۰۰,۰۰۰ سکه باشد.")
            return
        if not (uid == ADMIN_ID and ADMIN_ID != 0) and get_coins(uid) < bet:
            await event.reply(f"❌ سکه‌ات کافی نیست! موجودی فعلی: **{coins_text(uid)}**")
            return

        sender = await event.get_sender()
        creator_name = ((getattr(sender, "first_name", "") or "") + " " + (getattr(sender, "last_name", "") or "")).strip() or str(uid)

        msg = await event.reply(
            f"🎲 **بازی {bet:,} سکه‌ای**\n"
            f"👤 سازنده: **{creator_name}**\n"
            f"⏳ منتظر حریف...",
            buttons=[
                [Button.inline("✖️ لغو", f"cg:cancel:{uid}".encode()), Button.inline("➕ پیوستن", f"cg:join:{uid}:{bet}".encode())]
            ],
        )
        active_coin_games[(event.chat_id, msg.id)] = {
            "creator": uid,
            "creator_name": creator_name,
            "bet": bet,
            "chat_id": event.chat_id,
            "done": False,
        }


@bot.on(events.CallbackQuery(pattern=r"^cg:"))
async def on_coin_game_cb(event):
    data = event.data.decode().split(":")
    action = data[1]
    creator_id = int(data[2])
    clicker_id = event.sender_id
    game = active_coin_games.get((event.chat_id, event.message_id))

    if not game or game.get("done"):
        await event.answer("این بازی تمام شده یا معتبر نیست.", alert=True)
        return

    if action == "cancel":
        if clicker_id not in ({creator_id} | ({ADMIN_ID} if ADMIN_ID else set())):
            await event.answer("فقط سازنده بازی می‌تواند آن را لغو کند.", alert=True)
            return
        game["done"] = True
        active_coin_games.pop((event.chat_id, event.message_id), None)
        await event.answer("لغو شد")
        await event.edit(f"✖️ بازی **{game['bet']:,} سکه‌ای** توسط سازنده لغو شد.", buttons=None)
        return

    if action == "join":
        if clicker_id == creator_id:
            await event.answer("نمی‌توانی با خودت بازی کنی!", alert=True)
            return
        bet = game["bet"]
        if not (creator_id == ADMIN_ID and ADMIN_ID != 0) and get_coins(creator_id) < bet:
            game["done"] = True
            active_coin_games.pop((event.chat_id, event.message_id), None)
            await event.answer("سکه سازنده کافی نیست!", alert=True)
            await event.edit("❌ بازی لغو شد (موجودی سازنده ناکافی بود).", buttons=None)
            return
        if not (clicker_id == ADMIN_ID and ADMIN_ID != 0) and get_coins(clicker_id) < bet:
            await event.answer(f"سکه‌ات برای این بازی ({bet:,} سکه) کافی نیست!", alert=True)
            return

        game["done"] = True
        active_coin_games.pop((event.chat_id, event.message_id), None)
        await event.answer("🎲 در حال انداختن تاس...")

        try:
            j_ent = await cur_bot().get_entity(clicker_id)
            joiner_name = ((getattr(j_ent, "first_name", "") or "") + " " + (getattr(j_ent, "last_name", "") or "")).strip() or str(clicker_id)
        except Exception:
            joiner_name = str(clicker_id)

        d1 = random.randint(1, 6)
        d2 = random.randint(1, 6)
        while d1 == d2:
            d2 = random.randint(1, 6)

        if d1 > d2:
            win_id, win_name, lose_id, lose_name, win_d, lose_d = (
                creator_id, game["creator_name"], clicker_id, joiner_name, d1, d2
            )
        else:
            win_id, win_name, lose_id, lose_name, win_d, lose_d = (
                clicker_id, joiner_name, creator_id, game["creator_name"], d2, d1
            )

        add_coins(win_id, bet)
        add_coins(lose_id, -bet)

        await event.edit(
            f"🏁 **پایان بازی**\n"
            f"🏆 برنده: **{win_name}** (+{bet:,} سکه)\n"
            f"💔 بازنده: **{lose_name}** (-{bet:,} سکه)\n"
            f"🎲 تاس: **{win_d}** در برابر **{lose_d}**",
            buttons=None,
        )


def _agent_wrapper(agent_uid, callback):
    async def wrapped(event):
        token = CUR_AGENT.set(agent_uid)
        try:
            await callback(event)
        finally:
            CUR_AGENT.reset(token)
    return wrapped


async def start_agent_bot(agent_uid):
    agent_uid = int(agent_uid)
    a = agents_cfg.get(agent_uid)
    if not a or not a.get("token") or not is_active_agent(agent_uid):
        return False
    old = agent_clients.pop(agent_uid, None)
    if old:
        try:
            await old.disconnect()
        except Exception:
            pass
    # نام نشست به توکن وابسته است تا تغییر توکن درست کار کند
    tag = hashlib.sha256(a["token"].encode()).hexdigest()[:8]
    client = TelegramClient(os.path.join(DATA_DIR, f"agent_{agent_uid}_{tag}"), API_ID, API_HASH)
    agent_clients[agent_uid] = client
    for callback, builder in bot.list_event_handlers():
        if callback.__name__ not in MAIN_ONLY_HANDLERS:
            client.add_event_handler(_agent_wrapper(agent_uid, callback), copy.copy(builder))
    try:
        await client.start(bot_token=a["token"])
    except Exception as e:
        print("agent bot start error:", e)
        agent_clients.pop(agent_uid, None)
        try:
            await client.disconnect()
        except Exception:
            pass
        return False
    return True


async def give_trial(event):
    uid = event.sender_id
    aid = CUR_AGENT.get()
    days = AGENT_TRIAL_HOURS / 24 if aid else TRIAL_DAYS
    label = f"تست رایگان {AGENT_TRIAL_HOURS:g} ساعته" if aid else f"تست رایگان {TRIAL_DAYS} روزه"
    if days <= 0:
        return
    if subs.get(uid, {}).get("trial"):
        await event.respond("🎁 تست رایگان رو قبلاً گرفتی. برای ادامه سکه بخر و از فروشگاه اشتراک بگیر.")
        return
    subs.setdefault(uid, {})["trial"] = True
    set_home(uid, aid)
    await activate(uid, days)
    if days <= 1:
        subs[uid]["warned"] = True  # برای تست کوتاه اخطار «کمتر از ۱ روز» نفرست
        save_subs()
    await send_purchase_log("دریافت تست رایگان", uid, label, 0, is_trial=True)
    await event.respond(agent_brand().get("trial") or "حالا دکمهٔ «🚀 ساخت سلف» رو بزن (یا /login).")


async def show_status(event):
    uid = event.sender_id
    run = "🟢 روشن" if uid in selves else "⚪ خاموش"
    btns = [
        [Button.inline("🪙 خرید سکه", b"buycoins"), Button.inline("🛒 فروشگاه (خرید با سکه)", b"cshop")]
    ]
    btn_buy = buy_now_button()
    if btn_buy:
        btns.append([btn_buy])
    await event.respond(
        f"📊 **وضعیت حساب شما**\n"
        f"🪙 موجودی سکه: **{coins_text(uid)}**\n"
        f"⏳ اشتراک سلف: **{left_text(uid)}**\n"
        f"🤖 وضعیت سلف: {run}",
        buttons=btns,
    )


def clock_buttons(uid):
    cfg = clock_cfg.get(uid, {})
    on, cur = cfg.get("enabled"), cfg.get("font", 1)
    rows = [[Button.inline("🔴 خاموش کردن ساعت" if on else "🟢 روشن کردن ساعت", b"ck:off" if on else b"ck:on")]]
    now, row = datetime.now(TEHRAN), []
    for n in sorted(DIGIT_FONTS):
        row.append(Button.inline(("✅ " if n == cur else "") + fmt_time(now, n), f"ck:f:{n}".encode()))
        if len(row) == 3:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    return rows


async def show_clock_panel(event, edit=False):
    uid = event.sender_id
    if uid not in selves:
        await event.respond("اول سلفت رو بساز: /login")
        return
    if edit:
        try:
            await event.edit(CLOCK_TEXT, buttons=clock_buttons(uid))
        except Exception:
            pass
    else:
        await event.respond(CLOCK_TEXT, buttons=clock_buttons(uid))


async def clock_action(event):
    uid = event.sender_id
    s = selves.get(uid)
    if not s:
        await event.answer("اول سلفت رو بساز", alert=True)
        return
    parts = event.data.decode().split(":")
    try:
        if parts[1] == "on":
            await s.clock_enable()
        elif parts[1] == "off":
            await s.clock_disable()
        elif parts[1] == "f":
            await s.set_font(int(parts[2]))
        await event.answer("✅")
    except Exception as e:
        print("clock panel error:", e)
        await event.answer("❌ خطا، دوباره امتحان کن", alert=True)
        return
    await show_clock_panel(event, edit=True)


def keypad_buttons():
    return [
        [Button.inline("1", b"otp:d:1"), Button.inline("2", b"otp:d:2"), Button.inline("3", b"otp:d:3")],
        [Button.inline("4", b"otp:d:4"), Button.inline("5", b"otp:d:5"), Button.inline("6", b"otp:d:6")],
        [Button.inline("7", b"otp:d:7"), Button.inline("8", b"otp:d:8"), Button.inline("9", b"otp:d:9")],
        [Button.inline("⌫", b"otp:del"), Button.inline("0", b"otp:d:0"), Button.inline("✅", b"otp:ok")],
        [Button.inline("کد نیومد؟ دوباره بفرست 🔄", b"otp:resend")],
        [Button.inline("❌ لغو ورود", b"otp:cancel")],
    ]


def keypad_text(code_str=""):
    shown = " ".join(code_str) if code_str else "—"
    return (
        "🔢 **کد ورود را وارد کنید**\n\n"
        "تلگرام یک کد ورود به حساب شما فرستاد. کد را با دکمه‌های زیر وارد کنید و بعد ✅ را بزنید.\n\n"
        "🔔 کد به تلگرام همین شماره (روی دستگاه دیگر) فرستاده شد — نه اینجا، نه پیامک.\n\n"
        f"کد: `{shown}`\n\n"
        "🔒 کد اینجا نمایش داده نمی‌شود تا تلگرام حساب شما را محدود نکند."
    )


async def cleanup_phone_login(uid, logout_client=False):
    st = phone_login_state.pop(uid, None)
    logging_in.discard(uid)
    pending_pass.pop(uid, None)
    if not st:
        return
    c = st.get("client")
    if c:
        try:
            if logout_client:
                await c.log_out()
        except Exception:
            pass
        try:
            await c.disconnect()
        except Exception:
            pass


async def finish_login_session(uid, client, reply_target):
    uid = int(uid)
    sessions[uid] = client.session.save()
    await save_sessions()
    selves[uid] = UserSelf(client, uid)
    phone_login_state.pop(uid, None)
    logging_in.discard(uid)
    await reply_target.respond("🎉 سلفت روشن شد! از «🎛 پنل کنترل سلف» یا `.help` استفاده کن.")


async def do_login(event):
    uid = event.sender_id
    if uid in selves:
        await event.respond("✅ سلف تو از قبل روشنه. از «🎛 پنل کنترل سلف» یا `.help` استفاده کن.")
        return
    if uid in logging_in or uid in phone_login_state:
        await event.respond("⏳ ورود در حال انجامه. شماره یا کد رو وارد کن یا /cancel بزن.")
        return
    if not has_sub(uid):
        btns = [
            [Button.inline("🪙 خرید سکه", b"buycoins"), Button.inline("🛒 فروشگاه (خرید با سکه)", b"cshop")]
        ]
        btn_buy = buy_now_button()
        if btn_buy:
            btns.append([btn_buy])
        await event.respond(
            "🔒 برای ساخت سلف اشتراک فعال لازمه.\n"
            f"🪙 موجودی سکه شما: **{coins_text(uid)}**\n"
            "از فروشگاه با سکه‌هایت اشتراک بگیر یا تست رایگان رو بزن:",
            buttons=btns,
        )
        return

    logging_in.add(uid)
    phone_login_state[uid] = {"agent": CUR_AGENT.get(), "step": "phone", "client": None, "phone": "", "phone_code_hash": "", "code": ""}
    await event.respond("📱 شماره تلفن حسابت را با کد کشور بفرست (مثلاً `+989123456789`):\n\nانصراف: `/cancel`")


@bot.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id in phone_login_state and e.sender_id not in pending_pass and phone_login_state[e.sender_id].get("agent", 0) == agent_id_of(e.client)))
async def on_phone_input(event):
    uid = event.sender_id
    st = phone_login_state.get(uid)
    if not st or st.get("step") != "phone":
        return
    raw = (event.raw_text or "").strip()
    if raw.startswith("/"):
        return

    phone = re.sub(r"[^\d+]", "", raw)
    if not phone.startswith("+") and phone.isdigit():
        phone = "+" + phone
    if not re.match(r"^\+\d{7,15}$", phone):
        await event.respond("❌ فرمت شماره درست نیست. با کد کشور بفرست (مثل `+989123456789`).")
        return

    client = TelegramClient(StringSession(), API_ID, API_HASH)
    try:
        await client.connect()
        sent = await client.send_code_request(phone)
        st["client"] = client
        st["phone"] = phone
        st["phone_code_hash"] = sent.phone_code_hash
        st["code"] = ""
        st["step"] = "code"
        msg = await event.respond(keypad_text(""), buttons=keypad_buttons())
        st["msg_id"] = msg.id
    except Exception as e:
        print("send_code error:", e)
        try:
            await client.disconnect()
        except Exception:
            pass
        await cleanup_phone_login(uid, logout_client=False)
        await event.respond(f"❌ ارسال کد انجام نشد: {e}\nدوباره تلاش کن.")


@bot.on(events.CallbackQuery(pattern=r"^otp:"))
async def on_otp_keypad(event):
    uid = event.sender_id
    st = phone_login_state.get(uid)
    if not st or st.get("step") != "code":
        await event.answer("نشست ورود فعال نیست.", alert=True)
        return

    action = event.data.decode()
    code = st.get("code", "")

    if action.startswith("otp:d:"):
        digit = action.split(":")[2]
        if len(code) < 8:
            code += digit
            st["code"] = code
        await event.answer()
        try:
            await event.edit(keypad_text(code), buttons=keypad_buttons())
        except Exception:
            pass
        return

    if action == "otp:del":
        st["code"] = code[:-1]
        await event.answer()
        try:
            await event.edit(keypad_text(st["code"]), buttons=keypad_buttons())
        except Exception:
            pass
        return

    if action == "otp:cancel":
        await event.answer("لغو شد")
        await cleanup_phone_login(uid, logout_client=False)
        try:
            await event.edit("❌ ورود لغو شد.")
        except Exception:
            pass
        return

    if action == "otp:resend":
        client = st.get("client")
        try:
            sent = await client.send_code_request(st["phone"])
            st["phone_code_hash"] = sent.phone_code_hash
            st["code"] = ""
            await event.answer("کد جدید ارسال شد ✅", alert=True)
            await event.edit(keypad_text(""), buttons=keypad_buttons())
        except Exception as e:
            await event.answer(f"خطا: {e}", alert=True)
        return

    if action == "otp:ok":
        if not code:
            await event.answer("ابتدا کد را وارد کنید.", alert=True)
            return
        await event.answer("در حال بررسی کد…")
        client = st.get("client")
        try:
            await client.sign_in(phone=st["phone"], code=code, phone_code_hash=st["phone_code_hash"])
            await finish_login_session(uid, client, event)
        except SessionPasswordNeededError:
            st["step"] = "2fa"
            fut = asyncio.get_event_loop().create_future()
            pending_pass[uid] = fut
            await event.respond("🔑 رمز دومرحله‌ای (2FA) حسابت را بفرست. بعد از دریافت، پیامت پاک می‌شه.")
            try:
                pw = await asyncio.wait_for(fut, 120)
            except asyncio.TimeoutError:
                await cleanup_phone_login(uid, logout_client=False)
                await event.respond("⌛ زمان وارد کردن رمز دومرحله‌ای تموم شد. دوباره شروع کن.")
                return
            finally:
                pending_pass.pop(uid, None)
            try:
                await client.sign_in(password=pw)
                await finish_login_session(uid, client, event)
            except Exception as e:
                await cleanup_phone_login(uid, logout_client=False)
                await event.respond(f"❌ رمز دومرحله‌ای اشتباه بود یا خطا رخ داد: {e}")
        except Exception as e:
            st["code"] = ""
            try:
                await event.edit(keypad_text(""), buttons=keypad_buttons())
            except Exception:
                pass
            await event.respond(f"❌ کد اشتباه بود یا منقضی شده: {e}\nدوباره کد را وارد کن یا «کد نیومد؟ دوباره بفرست 🔄» را بزن.")


async def do_logout(event):
    uid = event.sender_id
    await cleanup_phone_login(uid, logout_client=False)
    s = selves.pop(uid, None)
    if not s:
        if uid in sessions:
            try:
                c = TelegramClient(StringSession(sessions[uid]), API_ID, API_HASH)
                await c.connect()
                await c.log_out()
                await c.disconnect()
            except Exception as e:
                print("logout error:", e)
            sessions.pop(uid, None); await save_sessions()
            auto_cfg.pop(uid, None); save_auto()
            clock_cfg.pop(uid, None); save_clock()
            await event.respond("🗑 سلف تو کامل حذف شد.")
            return
        await event.respond("سلفی برات روشن نیست.")
        return
    try:
        if s.clock_cfg.get("enabled"):
            await s.c(functions.account.UpdateProfileRequest(last_name=s.clock_cfg.get("base", "")))
        if s.extra.get("bio_clock", {}).get("enabled"):
            await s.c(functions.account.UpdateProfileRequest(about=s.extra["bio_clock"].get("base", "")[:70]))
        await s.c.log_out()
    except Exception as e:
        print("logout error:", e)
    await s.stop()
    sessions.pop(uid, None); await save_sessions()
    auto_cfg.pop(uid, None); save_auto()
    clock_cfg.pop(uid, None); save_clock()
    await event.respond("🗑 سلف تو کامل حذف شد.")


async def expiry_watcher():
    try:
        while True:
            await asyncio.sleep(60)
            now = time.time()
            for uid in list(selves):
                if uid == ADMIN_ID and ADMIN_ID != 0:
                    continue
                s = subs.get(uid, {})
                exp = float(s.get("expires", 0) or 0)
                try:
                    if exp <= now:
                        old = selves.pop(uid)
                        try:  # برگرداندن فامیلی و بیو قبل از خاموش شدن
                            if old.clock_cfg.get("enabled"):
                                await old.c(functions.account.UpdateProfileRequest(last_name=old.clock_cfg.get("base", "")))
                            if old.extra.get("bio_clock", {}).get("enabled"):
                                await old.c(functions.account.UpdateProfileRequest(about=old.extra["bio_clock"].get("base", "")[:70]))
                        except Exception as e:
                            print("expire restore error:", e)
                        await old.stop()
                        btns = [[Button.inline("🛒 تمدید با سکه", b"cshop")]]
                        btn_buy = buy_now_button()
                        if btn_buy:
                            btns.append([btn_buy])
                        await bot_for(uid).send_message(uid, "⌛ اشتراکت تموم شد و سلف خاموش شد.\nتمدید با سکه: /shop", buttons=btns)
                    elif exp - now < 86400 and not s.get("warned"):
                        s["warned"] = True
                        save_subs()
                        btns = [[Button.inline("🛒 تمدید با سکه", b"cshop")]]
                        btn_buy = buy_now_button()
                        if btn_buy:
                            btns.append([btn_buy])
                        await bot_for(uid).send_message(uid, "⏰ کمتر از ۱ روز تا پایان اشتراکت مونده. تمدید با سکه: /shop", buttons=btns)
                except Exception as e:
                    print("watcher error:", e)

            for uid, a in list(agents_cfg.items()):
                if not a.get("enabled"):
                    continue
                exp = float(a.get("expires", 0) or 0)
                try:
                    if exp <= now:
                        a["enabled"] = False
                        save_agents()
                        c = agent_clients.pop(uid, None)
                        if c:
                            try:
                                await c.disconnect()
                            except Exception:
                                pass
                        await bot.send_message(uid, "⌛ نمایندگیت تموم شد و ربات نمایندگیت خاموش شد.")
                    elif exp - now < 86400 and not a.get("warned"):
                        a["warned"] = True
                        save_agents()
                        await bot.send_message(uid, "⏰ کمتر از ۱ روز تا پایان نمایندگیت مونده.")
                except Exception as e:
                    print("agent watcher error:", e)
    except asyncio.CancelledError:
        return


async def auto_backup_loop():
    if AUTO_BACKUP_HOURS <= 0 or not ADMIN_ID:
        return
    try:
        await asyncio.sleep(120)
        while True:
            try:
                data = build_full_backup_payload()
                buf = io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2, default=str).encode())
                buf.name = f"voltnet_auto_backup_{int(time.time())}.json"
                await bot.send_file(ADMIN_ID, buf, caption="🗄 بکاپ خودکار VoltNet")
            except Exception as e:
                print("auto backup error:", e)
            await asyncio.sleep(AUTO_BACKUP_HOURS * 3600)
    except asyncio.CancelledError:
        return


def _resolve_uid(request, body=None):
    if body and body.get("uid") is not None:
        try:
            return int(body.get("uid"))
        except (ValueError, TypeError):
            return 0
    try:
        return int(request.query.get("uid", "0"))
    except (ValueError, TypeError):
        return 0


async def api_status(request):
    uid = _resolve_uid(request)
    s = selves.get(uid)
    if not s:
        return web.json_response({
            "logged_in": False,
            "coins": get_coins(uid),
            "sub_left": left_text(uid) if uid in subs else None,
        })
    data = await s.status_dict()
    data["logged_in"] = True
    data["sub_left"] = left_text(uid)
    return web.json_response(data)


async def api_toggle_clock(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no self"}, status=404)
    if body.get("enabled"):
        await s.clock_enable()
        if "font" in body:
            await s.set_font(int(body["font"]))
    else:
        await s.clock_disable()
    return web.json_response({"ok": True})


async def api_toggle_afk(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no self"}, status=404)
    if body.get("enabled"):
        s.afk = body.get("text") or "الان آنلاین نیستم"
        s.afk_since = time.time()
        s.replied = set()
    else:
        s.afk = None
    return web.json_response({"ok": True})


async def api_miniapp_status(request):
    uid = _resolve_uid(request)
    if not uid:
        return web.json_response({"error": "missing_uid"}, status=400)
    s = selves.get(uid)
    if not s:
        return web.json_response({
            "uid": uid,
            "coins": get_coins(uid),
            "logged_in": False,
            "has_session": uid in sessions,
            "has_sub": has_sub(uid),
            "sub_left": left_text(uid),
            "clock": clock_cfg.get(uid, {"enabled": False, "font": 1, "base": ""}),
            "afk": False,
            "afk_text": "",
            "tasks": auto_cfg.get(uid, {}),
            "notes": get_extra(uid).get("notes", []),
            "cmds": get_extra(uid).get("cmds", {}),
            "unlimited_users": True,
            "active_users": len(selves),
            "wheel": {"cost": wheel_cost(), "slots": WHEEL_SLOTS},
        })
    data = await s.status_dict()
    data["uid"] = uid
    data["logged_in"] = True
    data["has_session"] = uid in sessions
    data["has_sub"] = has_sub(uid)
    data["sub_left"] = left_text(uid)
    data["notes"] = s.extra.get("notes", [])
    data["cmds"] = s.extra.get("cmds", {})
    data["unlimited_users"] = True
    data["active_users"] = len(selves)
    data["wheel"] = {"cost": wheel_cost(), "slots": WHEEL_SLOTS}
    return web.json_response(data)


async def api_miniapp_auto(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no_self", "message": "سلف شما روشن نیست."}, status=404)

    action = body.get("action")
    name = (body.get("name") or "").strip().lower()

    if action == "set":
        text = (body.get("text") or "").strip()
        every = max(60, int(body.get("every", 600)))
        chat_raw = str(body.get("chat") or "").strip()
        if not name or not text:
            return web.json_response({"error": "bad_params"}, status=400)
        chat_val = s.tasks.get(name, {}).get("chat")
        if chat_raw:
            target = re.sub(r"^(https?://)?t\.me/", "", chat_raw).lstrip("@")
            try:
                ent = await s.c.get_entity(int(target) if target.lstrip("-").isdigit() else target)
                chat_val = utils.get_peer_id(ent)
            except Exception:
                return web.json_response({"error": "chat_not_found", "message": "چت/گروه پیدا نشد."}, status=400)
        s.tasks[name] = {
            "text": text,
            "every": every,
            "chat": chat_val,
            "enabled": bool(body.get("enabled", False)) and bool(chat_val),
        }
        save_auto()
        if s.tasks[name]["enabled"]:
            s.start_auto(name)
        else:
            s.stop_auto(name)
        return web.json_response({"ok": True, "tasks": s.tasks})

    if action == "toggle":
        t = s.tasks.get(name)
        if not t:
            return web.json_response({"error": "not_found"}, status=404)
        enable = bool(body.get("enabled"))
        if enable and not t.get("chat"):
            return web.json_response({"error": "no_chat", "message": "ابتدا چت/گروه را مشخص کنید."}, status=400)
        t["enabled"] = enable
        save_auto()
        if enable:
            s.start_auto(name)
        else:
            s.stop_auto(name)
        return web.json_response({"ok": True, "tasks": s.tasks})

    if action == "del":
        s.stop_auto(name)
        s.tasks.pop(name, None)
        save_auto()
        return web.json_response({"ok": True, "tasks": s.tasks})

    return web.json_response({"error": "unknown_action"}, status=400)


async def api_miniapp_tool(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no_self", "message": "ابتدا سلف را روشن کنید."}, status=404)

    tool = body.get("tool")
    payload = body.get("payload")

    if tool == "calc":
        try:
            res = safe_eval(ast.parse(str(payload or ""), mode="eval"))
            return web.json_response({"ok": True, "result": str(res)})
        except Exception:
            return web.json_response({"ok": False, "error": "عبارت ریاضی نامعتبر است."}, status=400)

    if tool == "font":
        txt = str(payload or "").strip()
        if not txt:
            return web.json_response({"ok": False, "error": "متن انگلیسی وارد کنید."}, status=400)
        return web.json_response({"ok": True, "variants": [make_font(txt, u, l) for u, l in FONTS]})

    if tool == "dice":
        return web.json_response({"ok": True, "result": f"🎲 تاس: {random.randint(1, 6)}"})

    if tool == "roll":
        n = int(payload) if str(payload or "").isdigit() and 1 <= int(str(payload)) <= 1000 else 100
        return web.json_response({"ok": True, "result": f"🎯 شانس (۱ تا {n}): {random.randint(1, n)}"})

    if tool == "flip":
        return web.json_response({"ok": True, "result": f"🪙 {random.choice(['شیر', 'خط'])}"})

    if tool == "unit":
        try:
            parts = str(payload or "").split()
            val, f_u, t_u = float(parts[0]), parts[1], parts[2]
            res = convert_unit(val, f_u, t_u)
            return web.json_response({"ok": True, "result": f"{val} {f_u} = {round(res, 4)} {t_u}"})
        except Exception:
            return web.json_response({"ok": False, "error": "فرمت درست: 10 km mile یا 36 c f"}, status=400)

    if tool == "note_add":
        txt = str(payload or "").strip()
        if not txt:
            return web.json_response({"ok": False, "error": "متن یادداشت خالی است."}, status=400)
        s.extra.setdefault("notes", []).append(txt)
        save_extra()
        return web.json_response({"ok": True, "notes": s.extra["notes"]})

    if tool == "note_del":
        try:
            idx = int(payload) - 1
        except (ValueError, TypeError):
            idx = -1
        notes = s.extra.setdefault("notes", [])
        if 0 <= idx < len(notes):
            notes.pop(idx)
            save_extra()
            return web.json_response({"ok": True, "notes": notes})
        return web.json_response({"ok": False, "error": "شماره نامعتبر است."}, status=400)

    if tool == "tr":
        txt = str(payload or "").strip()
        if not txt:
            return web.json_response({"ok": False, "error": "متنی برای ترجمه وارد کنید."}, status=400)
        try:
            res = await asyncio.to_thread(translate_text_sync, txt, "fa")
            return web.json_response({"ok": True, "result": res})
        except Exception as e:
            return web.json_response({"ok": False, "error": f"خطا در ترجمه: {e}"}, status=500)

    return web.json_response({"error": "unknown_tool"}, status=400)


async def api_miniapp_feature(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no_self"}, status=404)
    feat = body.get("feature")
    if feat == "ghost":
        cur = bool(s.extra.get("ghost_mode"))
        s.extra["ghost_mode"] = not cur
        if not cur:
            s.extra["auto_seen_pv"] = False
    elif feat == "antispam_pv":
        s.extra["antispam_pv"] = not bool(s.extra.get("antispam_pv"))
    elif feat == "night_mode":
        nm = s.extra.setdefault("night_mode", {})
        nm["enabled"] = not bool(nm.get("enabled"))
        s.night_replied.clear()
    elif feat == "save_sd":
        s.extra["save_sd"] = not bool(s.extra.get("save_sd", True))
    elif feat == "antidel_media":
        s.extra["antidel_media"] = not bool(s.extra.get("antidel_media"))
        if s.extra["antidel_media"]:
            s.extra["antidel"] = True
    elif feat == "autotr":
        at = s.extra.setdefault("autotr", {"enabled": False, "lang": "fa"})
        at["enabled"] = not bool(at.get("enabled"))
    elif feat == "autotr_lang":
        lg = str(body.get("lang") or "")
        if lg not in TR_LANGS:
            return web.json_response({"error": "bad_lang"}, status=400)
        s.extra.setdefault("autotr", {"enabled": False, "lang": "fa"})["lang"] = lg
    else:
        return web.json_response({"error": "unknown_feature"}, status=400)
    save_extra()
    return web.json_response({"ok": True})


async def api_app_login(request):
    body = await request.json()
    key = (body.get("key") or "").strip()
    uid, err = app_lookup(key)
    if err == "invalid":
        return web.json_response({"error": "invalid key"}, status=401)
    if err == "expired":
        return web.json_response({"error": "subscription expired"}, status=402)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "self not running; use /login in bot"}, status=404)
    data = await s.status_dict()
    data["key"] = key
    data["sub_left"] = left_text(uid)
    return web.json_response(data)


async def api_app_clock(request):
    body = await request.json()
    uid, err = app_lookup((body.get("key") or "").strip())
    if err:
        return web.json_response({"error": err}, status=401 if err == "invalid" else 402)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "self not running"}, status=404)
    if body.get("enabled"):
        await s.clock_enable()
        if "font" in body:
            await s.set_font(int(body["font"]))
    else:
        await s.clock_disable()
    return web.json_response({"ok": True, "clock": s.clock_cfg})


async def api_app_afk(request):
    body = await request.json()
    uid, err = app_lookup((body.get("key") or "").strip())
    if err:
        return web.json_response({"error": err}, status=401 if err == "invalid" else 402)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "self not running"}, status=404)
    if body.get("enabled"):
        s.afk = body.get("text") or "الان آنلاین نیستم"
        s.afk_since = time.time()
        s.replied = set()
    else:
        s.afk = None
    return web.json_response({"ok": True, "afk": bool(s.afk), "afk_text": s.afk or ""})


async def api_app_auto(request):
    body = await request.json()
    uid, err = app_lookup((body.get("key") or "").strip())
    if err:
        return web.json_response({"error": err}, status=401 if err == "invalid" else 402)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "self not running"}, status=404)
    action, name = body.get("action"), (body.get("name") or "").strip().lower()
    if action == "set":
        text = (body.get("text") or "").strip()
        every = max(60, int(body.get("every", 600)))
        chat_raw = str(body.get("chat") or "").strip()
        if not name or not text:
            return web.json_response({"error": "bad params"}, status=400)
        chat_val = s.tasks.get(name, {}).get("chat")
        if chat_raw:
            target = re.sub(r"^(https?://)?t\.me/", "", chat_raw).lstrip("@")
            try:
                ent = await s.c.get_entity(int(target) if target.lstrip("-").isdigit() else target)
                chat_val = utils.get_peer_id(ent)
            except Exception:
                return web.json_response({"error": "chat not found"}, status=400)
        s.tasks[name] = {
            "text": text, "every": every, "chat": chat_val,
            "enabled": bool(body.get("enabled", False)) and bool(chat_val),
        }
        save_auto()
        if s.tasks[name]["enabled"]:
            s.start_auto(name)
        else:
            s.stop_auto(name)
        return web.json_response({"ok": True, "tasks": s.tasks})
    if action == "toggle":
        t = s.tasks.get(name)
        if not t:
            return web.json_response({"error": "not found"}, status=404)
        enable = bool(body.get("enabled"))
        if enable and not t.get("chat"):
            return web.json_response({"error": "set chat first"}, status=400)
        t["enabled"] = enable
        save_auto()
        if enable:
            s.start_auto(name)
        else:
            s.stop_auto(name)
        return web.json_response({"ok": True, "tasks": s.tasks})
    if action == "del":
        s.stop_auto(name)
        s.tasks.pop(name, None)
        save_auto()
        return web.json_response({"ok": True, "tasks": s.tasks})
    return web.json_response({"error": "unknown action"}, status=400)


async def api_app_feature(request):
    body = await request.json()
    uid, err = app_lookup((body.get("key") or "").strip())
    if err:
        return web.json_response({"error": err}, status=401 if err == "invalid" else 402)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "self not running"}, status=404)
    feat = body.get("feature")
    if feat == "ghost":
        cur = bool(s.extra.get("ghost_mode"))
        s.extra["ghost_mode"] = not cur
        if not cur:
            s.extra["auto_seen_pv"] = False
    elif feat == "antispam_pv":
        s.extra["antispam_pv"] = not bool(s.extra.get("antispam_pv"))
    elif feat == "night_mode":
        nm = s.extra.setdefault("night_mode", {})
        nm["enabled"] = not bool(nm.get("enabled"))
        s.night_replied.clear()
    elif feat == "save_sd":
        s.extra["save_sd"] = not bool(s.extra.get("save_sd", True))
    elif feat == "antidel_media":
        s.extra["antidel_media"] = not bool(s.extra.get("antidel_media"))
        if s.extra["antidel_media"]:
            s.extra["antidel"] = True
    elif feat == "autotr":
        at = s.extra.setdefault("autotr", {"enabled": False, "lang": "fa"})
        at["enabled"] = not bool(at.get("enabled"))
    elif feat == "autotr_lang":
        lg = str(body.get("lang") or "")
        if lg not in TR_LANGS:
            return web.json_response({"error": "bad_lang"}, status=400)
        s.extra.setdefault("autotr", {"enabled": False, "lang": "fa"})["lang"] = lg
    else:
        return web.json_response({"error": "unknown feature"}, status=400)
    save_extra()
    return web.json_response({"ok": True})


async def api_game_play(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    game, name = body.get("game"), str(body.get("name") or uid)[:40]
    if game == "dice":
        n = random.randint(1, 6); win = n >= 4; val = str(n)
    elif game == "roll":
        n = random.randint(1, 100); win = n >= 50; val = str(n)
    elif game == "flip":
        choice = random.choice(["شیر", "خط"]); win = choice == "شیر"; val = choice
    else:
        return web.json_response({"error": "unknown game"}, status=400)
    st = leaderboard.setdefault(uid, {"name": name, "plays": 0, "wins": 0})
    st["name"] = name
    st["plays"] += 1
    if win:
        st["wins"] += 1
    save_leaderboard()
    return web.json_response({"win": win, "val": val, "stats": st})


async def api_leaderboard(request):
    top = sorted(leaderboard.values(), key=lambda x: (-x.get("wins", 0), -x.get("plays", 0)))[:10]
    return web.json_response({"top": top})


@web.middleware
async def cors_middleware(request, handler):
    if request.method == "OPTIONS":
        resp = web.Response(status=200)
    else:
        resp = await handler(request)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Sig"
    return resp


SIGNED_PATHS = ("/api/status", "/api/clock", "/api/afk", "/api/miniapp/", "/api/game/play")

# امضای لینک را روی همه درخواست‌های مینی‌اپ می‌گذارد
SIG_SCRIPT = """<script>(function(){var s=new URLSearchParams(location.search).get("sig")||"";
var f=window.fetch.bind(window);window.fetch=function(u,o){o=o||{};
if(String(u).indexOf("/api/")===0){o.headers=Object.assign({},o.headers,{"X-Sig":s});}return f(u,o);};})();</script>"""


@web.middleware
async def auth_middleware(request, handler):
    """جلوگیری از کنترل سلف دیگران فقط با دانستن آیدی"""
    if request.method != "OPTIONS" and request.path.startswith(SIGNED_PATHS):
        body = None
        if request.method == "POST":
            try:
                body = await request.json()
                assert isinstance(body, dict)
            except Exception:
                return web.json_response({"error": "bad_json"}, status=400)
        uid = _resolve_uid(request, body)
        sig = request.headers.get("X-Sig", "")
        if not uid or not hmac.compare_digest(sig.encode(), miniapp_sig(uid).encode()):
            return web.json_response({"error": "unauthorized", "message": "مینی‌اپ را از دکمه داخل ربات باز کن."}, status=401)
    return await handler(request)


async def _daily_apply(s, body):
    lst = s.extra.setdefault("daily", [])
    act = body.get("action")
    if act == "add":
        ok, msg = daily_add(s, str(body.get("time") or ""), str(body.get("text") or ""), "me", "me")
        if not ok:
            return web.json_response({"error": "bad", "message": msg}, status=400)
    elif act == "del":
        try:
            i = int(body.get("index"))
        except Exception:
            return web.json_response({"error": "bad_index"}, status=400)
        if not (0 <= i < len(lst)):
            return web.json_response({"error": "bad_index"}, status=400)
        lst.pop(i)
        save_extra()
    else:
        return web.json_response({"error": "bad_action"}, status=400)
    return web.json_response({"ok": True, "daily": lst})


async def api_miniapp_daily(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no_self"}, status=404)
    return await _daily_apply(s, body)


async def api_app_daily(request):
    body = await request.json()
    uid, err = app_lookup((body.get("key") or "").strip())
    if err:
        return web.json_response({"error": err}, status=401 if err == "invalid" else 402)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no_self"}, status=404)
    return await _daily_apply(s, body)


# ============ گردونه شانس ============
WHEEL_SLOTS = [0, 5, 10, 15, 0, 5, 20, 10, 50, 100]
WHEEL_WEIGHTS = {0: 30, 5: 25, 10: 20, 15: 12, 20: 8, 50: 4, 100: 1}
wheel_last = {}
_sysrand = secrets.SystemRandom()


def wheel_cost():
    try:
        return max(1, int(sys_cfg.get("wheel_cost", 10)))
    except Exception:
        return 10


def wheel_pick():
    vals = list(WHEEL_WEIGHTS.keys())
    prize = _sysrand.choices(vals, weights=[WHEEL_WEIGHTS[v] for v in vals], k=1)[0]
    idx = _sysrand.choice([i for i, v in enumerate(WHEEL_SLOTS) if v == prize])
    return prize, idx


async def api_miniapp_wheel(request):
    body = await request.json()
    uid = _resolve_uid(request, body)
    if not uid:
        return web.json_response({"error": "missing_uid"}, status=400)
    now = time.time()
    if now - wheel_last.get(uid, 0) < 4:
        return web.json_response({"error": "too_fast", "message": "چند ثانیه صبر کن"}, status=429)
    cost = wheel_cost()
    is_admin = uid == ADMIN_ID and ADMIN_ID != 0
    if not is_admin and get_coins(uid) < cost:
        return web.json_response({"error": "no_coins", "message": f"برای چرخوندن {cost} سکه لازمه"}, status=402)
    wheel_last[uid] = now
    add_coins(uid, -cost)
    prize, idx = wheel_pick()
    if prize:
        add_coins(uid, prize)
    return web.json_response({"ok": True, "prize": prize, "index": idx, "cost": cost,
                              "coins": get_coins(uid), "slots": WHEEL_SLOTS})


@bot.on(events.NewMessage(pattern=r"^/setwheel(?:\s+(\d+))?$", func=lambda e: e.is_private))
async def on_setwheel(event):
    if event.sender_id != ADMIN_ID or ADMIN_ID == 0:
        return
    v = event.pattern_match.group(1)
    if v and int(v) > 0:
        sys_cfg["wheel_cost"] = int(v)
        save_sys_cfg()
    await event.respond(f"🎡 هزینه هر چرخش گردونه: {wheel_cost()} سکه\nتغییر: `/setwheel 20`")




async def serve_miniapp(request):
    html = EMBEDDED_MINIAPP_HTML
    if os.environ.get("MINIAPP_FILE") == "1" and os.path.exists(MINIAPP_PATH):
        with open(MINIAPP_PATH, "r", encoding="utf-8") as f:
            html = f.read()
    return web.Response(text=html.replace("<head>", "<head>" + SIG_SCRIPT, 1), content_type="text/html")


async def start_http():
    if not web:
        return
    app = web.Application(middlewares=[cors_middleware, auth_middleware])
    app.router.add_get("/", serve_miniapp)
    app.router.add_get("/miniapp", serve_miniapp)
    app.router.add_get("/miniapp.html", serve_miniapp)
    app.router.add_get("/api/status", api_status)
    app.router.add_post("/api/clock", api_toggle_clock)
    app.router.add_post("/api/afk", api_toggle_afk)
    app.router.add_get("/api/miniapp/status", api_miniapp_status)
    app.router.add_post("/api/miniapp/auto", api_miniapp_auto)
    app.router.add_post("/api/miniapp/tool", api_miniapp_tool)
    app.router.add_post("/api/miniapp/feature", api_miniapp_feature)
    app.router.add_post("/api/miniapp/daily", api_miniapp_daily)
    app.router.add_post("/api/miniapp/wheel", api_miniapp_wheel)
    app.router.add_post("/api/app/daily", api_app_daily)
    app.router.add_post("/api/app/login", api_app_login)
    app.router.add_post("/api/app/clock", api_app_clock)
    app.router.add_post("/api/app/afk", api_app_afk)
    app.router.add_post("/api/app/auto", api_app_auto)
    app.router.add_post("/api/app/feature", api_app_feature)
    app.router.add_post("/api/game/play", api_game_play)
    app.router.add_get("/api/leaderboard", api_leaderboard)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", HTTP_PORT).start()
    print(f"🌐 HTTP + MiniApp on :{HTTP_PORT}")


async def main():
    global sessions, subs, auto_cfg, clock_cfg, extra_cfg, agents_cfg, leaderboard, appkeys, sys_cfg, game_coins
    sessions = _load(SESSIONS_FILE)
    subs = _load(SUBS_FILE)
    auto_cfg = _load(AUTO_FILE)
    clock_cfg = _load(CLOCK_FILE)
    extra_cfg = _load(EXTRA_FILE)
    agents_cfg = _load(AGENTS_FILE)
    leaderboard = _load(LEADER_FILE)
    appkeys = load_appkeys()
    sys_cfg = load_sys_cfg()
    game_coins = load_game_coins()
    load_plus_data()

    for u in list(extra_cfg):
        for k, v in appkeys.items():
            if v == u:
                extra_cfg[u]["appkey"] = k

    if ADMIN_ID and ADMIN_ID != 0:
        add_days(ADMIN_ID, 3650)

    await bot.start(bot_token=BOT_TOKEN)
    await start_http()
    await load_all()

    for uid, a in list(agents_cfg.items()):
        if a.get("enabled") and a.get("token") and is_active_agent(uid):
            try:
                await start_agent_bot(uid)
            except Exception as e:
                print("agent bot error:", uid, e)

    if NO_VOLUME and ADMIN_ID:
        try:
            await bot.send_message(
                ADMIN_ID,
                "⚠️ **Volume وصل نیست!** با هر دیپلوی همه‌ی اطلاعات پاک می‌شه.\n"
                "تو Railway یه Volume با مسیر `/data` به سرویس وصل کن، بعد `/backupall` بزن و بکاپ رو نگه دار.",
            )
        except Exception as e:
            print("volume warn error:", e)
    asyncio.create_task(expiry_watcher())
    asyncio.create_task(auto_backup_loop())
    print("🤖 VoltNet Self is running...")
    await bot.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
