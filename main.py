# -*- coding: utf-8 -*-
# VoltNet Self — نسخه جامع یکپارچه (Volume + Clean Restore + مانیتور قطع سلف + نمایندگی برنددار + گزارش آنی + antidel هدفمند)

import asyncio
import ast
import base64
import hashlib
import io
import json
import operator
import os
import random
import re
import secrets
import shutil
import string
import time
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from telethon import Button, TelegramClient, events, functions, utils
from telethon.errors import (
    AuthKeyUnregisteredError,
    ChatAdminRequiredError,
    FloodWaitError,
    MessageNotModifiedError,
    RPCError,
    SessionPasswordNeededError,
    UserDeactivatedBanError,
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

try:
    import jdatetime
except ImportError:
    jdatetime = None

# ============ تنظیمات اصلی و مسیر Volume ============
API_ID = int(os.environ.get("API_ID", "123456"))
API_HASH = os.environ.get("API_HASH", "put_your_api_hash_here")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "put_bot_token_here")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))
LOG_CHANNEL_ENV = os.environ.get("LOG_CHANNEL", "").strip()
MAIN_BOT_USERNAME_ENV = os.environ.get("MAIN_BOT_USERNAME", "").strip().lstrip("@")

# مسیر ذخیره‌سازی دائمی (Volume در Railway روی /data مانت شود)
_default_data_dir = "/data" if os.path.isdir("/data") else os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", _default_data_dir).strip() or _default_data_dir
os.makedirs(DATA_DIR, exist_ok=True)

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

DEFAULT_AGENT_PLANS = [
    {"id": "ap1", "name": "نمایندگی ۳۰ روزه", "days": 30, "price": 250000, "commission": 25},
    {"id": "ap2", "name": "نمایندگی ۹۰ روزه", "days": 90, "price": 600000, "commission": 30},
]

HTTP_PORT = int(os.environ.get("PORT", "8080"))
MINI_APP_URL = os.environ.get("MINI_APP_URL", "").strip()
MINIAPP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "miniapp.html")

EMBEDDED_MINIAPP_HTML = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>VoltNet MiniApp</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: #07090f;
      --card: rgba(17, 23, 39, 0.88);
      --border: rgba(56, 189, 248, 0.22);
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent2: #a855f7;
    }
    * { box-sizing: border-box; font-family: Vazirmatn, system-ui, -apple-system, sans-serif; }
    body {
      margin: 0; padding: 16px;
      background: radial-gradient(circle at top right, rgba(168,85,247,0.16), transparent 45%),
                  radial-gradient(circle at top left, rgba(56,189,248,0.18), transparent 45%),
                  var(--bg);
      color: var(--text); min-height: 100vh;
    }
    .wrap { max-width: 680px; margin: 0 auto; }
    .hero, .card {
      background: var(--card); border: 1px solid var(--border); border-radius: 18px;
      padding: 16px; margin-bottom: 12px; backdrop-filter: blur(12px);
    }
    .hero-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
    .badge {
      background: rgba(56,189,248,0.14); color: var(--accent);
      border: 1px solid rgba(56,189,248,0.35); padding: 4px 10px; border-radius: 999px; font-size: 12px;
    }
    .grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin-top: 12px; }
    .stat { background: rgba(15, 23, 42, 0.8); border: 1px solid rgba(148,163,184,0.15); border-radius: 14px; padding: 12px; }
    .stat .k { color: var(--muted); font-size: 12px; }
    .stat .v { font-size: 16px; font-weight: 700; margin-top: 4px; }
    .tabs { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 6px; margin-bottom: 12px; }
    .tab {
      border: 1px solid var(--border); background: rgba(15,23,42,0.75); color: var(--muted);
      padding: 8px 14px; border-radius: 12px; cursor: pointer; white-space: nowrap; font-size: 13px;
    }
    .tab.active { background: linear-gradient(135deg, rgba(56,189,248,0.22), rgba(168,85,247,0.22)); color: #fff; border-color: var(--accent); }
    .card { display: none; }
    .card.active { display: block; }
    input, select {
      width: 100%; background: rgba(2, 6, 23, 0.75); color: var(--text);
      border: 1px solid rgba(148,163,184,0.25); border-radius: 12px; padding: 10px 12px;
      margin-top: 6px; margin-bottom: 10px; font-size: 14px;
    }
    button {
      background: linear-gradient(135deg, #0284c7, #7e22ce); color: #fff; border: 0;
      border-radius: 12px; padding: 10px 14px; cursor: pointer; font-weight: 600; font-size: 13px;
    }
    button.sec { background: rgba(30, 41, 59, 0.95); border: 1px solid rgba(148,163,184,0.25); }
    button.danger { background: rgba(185, 28, 28, 0.85); }
    .row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .item {
      background: rgba(15, 23, 42, 0.75); border: 1px solid rgba(148,163,184,0.15);
      border-radius: 12px; padding: 10px 12px; margin-top: 8px;
      display: flex; justify-content: space-between; align-items: center; gap: 8px;
    }
    .out {
      background: rgba(2, 6, 23, 0.85); border: 1px solid rgba(56,189,248,0.2);
      border-radius: 12px; padding: 12px; margin-top: 10px; white-space: pre-wrap; font-size: 13px;
    }
    .toast {
      position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
      background: #0f172a; border: 1px solid var(--accent); color: #fff;
      padding: 10px 16px; border-radius: 12px; font-size: 13px; display: none; z-index: 99;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hero">
      <div class="hero-top">
        <div>
          <strong style="font-size:18px;">⚡ VoltNet MiniApp</strong>
          <div style="color:var(--muted);font-size:12px;" id="uidLabel">شناسه: در حال دریافت...</div>
        </div>
        <span class="badge">نامحدود کاربران</span>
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
    </div>

    <div class="card" id="tab-auto">
      <h3>افزودن / ویرایش کار خودکار</h3>
      <input id="autoName" placeholder="نام کوتاه (مثلاً fish)" />
      <input id="autoCmd" placeholder="متن یا دستور (مثلاً /fish)" />
      <input id="autoEvery" type="number" value="600" placeholder="بازه به ثانیه (حداقل ۶۰)" />
      <input id="autoChat" placeholder="آیدی یا @یوزرنیم گروه/چت" />
      <button onclick="saveAutoTask()">ذخیره و فعال‌سازی</button>
      <div id="autoList" style="margin-top:12px;"></div>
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
  </div>
  <div class="toast" id="toast"></div>
  <script>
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
        renderAuto(d.tasks || {});
        renderNotes(d.notes || []);
      } catch (e) { console.error(e); }
    }
    function renderAuto(tasks) {
      const box = document.getElementById("autoList");
      const keys = Object.keys(tasks);
      if (!keys.length) { box.innerHTML = "<div style='color:var(--muted)'>کاری ثبت نشده.</div>"; return; }
      box.innerHTML = keys.map(k => {
        const t = tasks[k];
        return `<div class="item">
          <div><b>${k}</b> → <code>${t.text}</code> (${t.every}s) ${t.enabled ? "🟢" : "⚪"}</div>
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
          <span>${i + 1}. ${n}</span>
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

# نمایندگی با برند اختصاصی
agents_cfg = {}
agent_clients = {}
agent_pending_receipt = {}
agent_apply_state = {}
pending_agent_buy = {}

leaderboard = {}
appkeys = {}
game_coins = {}
active_coin_games = {}

plus_users = {}
plus_daily = {}
plus_ref_done = {}

# مسیر فایل‌های دائمی داخل Volume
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


async def safe_edit(event, text, buttons=None):
    try:
        await event.edit(text, buttons=buttons)
    except MessageNotModifiedError:
        pass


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
        "antidel_targets": [],
        "antispam_pv": False,
        "antispam_group": False,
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
        os.makedirs(os.path.dirname(path), exist_ok=True)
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
        os.makedirs(os.path.dirname(PLUS_FILE), exist_ok=True)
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
        os.makedirs(os.path.dirname(SYS_FILE), exist_ok=True)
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
        os.makedirs(os.path.dirname(GAME_COINS_FILE), exist_ok=True)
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


def get_agent_plans():
    plans = sys_cfg.get("agent_plans")
    if not isinstance(plans, list) or not plans:
        sys_cfg["agent_plans"] = [dict(x) for x in DEFAULT_AGENT_PLANS]
        save_sys_cfg()
    return sys_cfg["agent_plans"]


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
    url = get_main_bot_url()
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
    brand_name="VoltNet (ربات اصلی)",
):
    target = get_log_channel()
    if not target:
        return
    src_client = bot_client or bot
    try:
        b_ent = await bot.get_entity(int(buyer_id))
        b_name = ((getattr(b_ent, "first_name", "") or "") + " " + (getattr(b_ent, "last_name", "") or "")).strip() or "-"
        b_user = f"@{b_ent.username}" if getattr(b_ent, "username", None) else "-"
    except Exception:
        b_name, b_user = "-", "-"

    try:
        me_bot = await src_client.get_me()
        bot_id = getattr(me_bot, "id", 0)
        bot_user = f"@{me_bot.username}" if getattr(me_bot, "username", None) else "-"
    except Exception:
        bot_id, bot_user = 0, "-"

    if isinstance(amount_label, (int, float)):
        amount_str = "۰ تومان (تست رایگان)" if is_trial or amount_label == 0 else f"{int(amount_label):,} تومان"
    else:
        amount_str = str(amount_label)
    now_str = datetime.now(TEHRAN).strftime("%Y-%m-%d %H:%M:%S")

    msg = (
        f"🧾 **گزارش آنی {event_type}**\n\n"
        f"🏷 **برند / پنل فروش:** {brand_name}\n"
        f"👤 **خریدار:** {b_name} ({b_user}) | آیدی: `{buyer_id}`\n"
        f"📦 **سرویس / محصول:** {service_name}\n"
        f"💰 **مبلغ / ارزش:** {amount_str}\n"
        f"🤖 **ربات ثبت‌کننده:** {bot_user} (`{bot_id}`)\n"
        f"🕒 **زمان:** {now_str}"
    )
    try:
        await bot.send_message(target, msg)
    except Exception as e:
        print("log channel send error:", e)


async def notify_self_disconnected(uid, reason=""):
    uid = int(uid)
    try:
        ent = await bot.get_entity(uid)
        uname = ((getattr(ent, "first_name", "") or "") + " " + (getattr(ent, "last_name", "") or "")).strip() or str(uid)
        u_tag = f"@{ent.username}" if getattr(ent, "username", None) else "-"
    except Exception:
        uname, u_tag = str(uid), "-"

    owner_agent_id = subs.get(uid, {}).get("agent_id")
    brand_info = ""
    if owner_agent_id and owner_agent_id in agents_cfg:
        bname = agents_cfg[owner_agent_id].get("brand_name") or "نماینده"
        brand_info = f"\n🏷 **نماینده مربوطه:** {bname} (`{owner_agent_id}`)"

    reason_line = f"\n📋 **علت:** `{reason}`" if reason else ""
    alert_text = (
        f"⚠️ **هشدار قطع شدن سلف (اکانت امانت)**\n\n"
        f"سلف کاربر **{uname}** ({u_tag}) با آیدی `{uid}` به‌صورت ناگهانی قطع شد!{brand_info}{reason_line}\n\n"
        "💡 کاربر می‌تواند از طریق ربات با `/login` دوباره متصل شود."
    )

    if ADMIN_ID:
        try:
            await bot.send_message(ADMIN_ID, alert_text)
        except Exception as e:
            print("admin disconnect notify error:", e)

    if owner_agent_id and owner_agent_id != ADMIN_ID:
        try:
            await bot.send_message(int(owner_agent_id), alert_text)
        except Exception:
            pass

    try:
        await bot.send_message(
            uid,
            "⚠️ **هشدار:** اتصال سلف روی اکانت شما قطع شد!\n"
            "اگر نشست را از تلگرام نبسته‌اید، دوباره دکمه «🚀 ساخت سلف» یا `/login` را بزنید تا سلف روشن شود.",
            buttons=[[Button.inline("🚀 اتصال مجدد سلف", b"login")]],
        )
    except Exception:
        pass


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
        os.makedirs(os.path.dirname(APPKEYS_FILE), exist_ok=True)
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


def add_days(uid, days, agent_id=None):
    uid = int(uid)
    s = subs.setdefault(uid, {})
    s["expires"] = max(float(s.get("expires", 0) or 0), time.time()) + float(days) * 86400.0
    s["warned"] = False
    if agent_id is not None:
        s["agent_id"] = int(agent_id)
    save_subs()


def left_text(uid):
    uid = int(uid)
    if uid == ADMIN_ID and ADMIN_ID != 0:
        return "نامحدود (ادمین)"
    sec = float(subs.get(uid, {}).get("expires", 0) or 0) - time.time()
    if sec <= 0:
        return "تمام شده"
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
    "`.antispamgroup on` / `.antispamgroup off` ← ضداسپم و ضدلینک در گروه\n"
    "`.clock on` / `.clock off` ← ساعت کنار فامیلی (وقت تهران)\n"
    "`.clock font` / `.clock font 5` ← فونت رقم‌های ساعت\n"
    "`.bio on متن` / `.bio off` ← ساعت زنده در بیو\n"
    "`.antidel add آیدی_یا_یوزرنیم` / `.antidel del آیدی` / `.antidel list` / `.antidel clear` ← انتخاب چت یا فرد زیر نظر برای ثبت حذف/ویرایش\n"
    "`.antidel on` / `.antidel off` ← روشن یا خاموش کردن ثبت حذف/ویرایش\n"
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
        self.extra.setdefault("antidel_targets", [])
        self.extra.setdefault("snippets", {})
        self.extra.setdefault("todo", [])
        self.extra.setdefault("watch_words", [])
        self.extra.setdefault("watch_enabled", True)
        self.extra.setdefault("antispam_pv", False)
        self.extra.setdefault("antispam_group", False)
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
        self.msg_cache = {}
        self.pv_msg_times = {}
        self.pv_spam_warned = set()
        self.grp_msg_times = {}
        self.disconnected_reported = False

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

    async def handle_unexpected_disconnect(self, reason="قطع ارتباط یا خروج نشست"):
        if self.disconnected_reported:
            return
        self.disconnected_reported = True
        selves.pop(self.uid, None)
        sessions.pop(self.uid, None)
        await save_sessions()
        await self.stop()
        await notify_self_disconnected(self.uid, reason=reason)

    async def stop(self):
        for task in (self.clock_task, self.bio_task, self.online_task, getattr(self, "misc_task", None)):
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

    async def resolve_antidel_target(self, event, raw_arg):
        tok = (raw_arg or "").strip()
        if tok:
            cleaned = re.sub(r"^(https?://)?t\.me/", "", tok).lstrip("@")
            if cleaned.lstrip("-").isdigit():
                return int(cleaned)
            ent = await self.c.get_entity(cleaned)
            return int(utils.get_peer_id(ent))
        reply = await event.get_reply_message()
        if reply and reply.sender_id and event.is_private:
            return int(reply.sender_id)
        if event.chat_id:
            try:
                chat = await event.get_chat()
                return int(utils.get_peer_id(chat)) if chat else int(event.chat_id)
            except Exception:
                return int(event.chat_id)
        return None

    def is_antidel_watched(self, chat_id, sender_id=None):
        if not self.extra.get("antidel", True):
            return False
        targets = {int(x) for x in self.extra.get("antidel_targets", [])}
        if not targets:
            return False
        ids_to_check = set()
        if chat_id is not None:
            ids_to_check.add(int(chat_id))
            try:
                ids_to_check.add(int(utils.get_peer_id(int(chat_id))))
            except Exception:
                pass
        if sender_id is not None:
            ids_to_check.add(int(sender_id))
        return bool(ids_to_check & targets)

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
                except (AuthKeyUnregisteredError, UserDeactivatedBanError):
                    await self.handle_unexpected_disconnect("نشست اکانت بسته یا ابطال شد")
                    return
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
                except (AuthKeyUnregisteredError, UserDeactivatedBanError):
                    await self.handle_unexpected_disconnect("نشست اکانت بسته یا ابطال شد")
                    return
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
                except (AuthKeyUnregisteredError, UserDeactivatedBanError):
                    await self.handle_unexpected_disconnect("نشست اکانت بسته یا ابطال شد")
                    return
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
                except (AuthKeyUnregisteredError, UserDeactivatedBanError):
                    await self.handle_unexpected_disconnect("نشست اکانت بسته یا ابطال شد")
                    return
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

    async def on_cmd(self, event):
        cmd = event.pattern_match.group(1).lower()
        arg = (event.pattern_match.group(2) or "").strip()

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

        if cmd == "plus":
            await event.edit(PLUS_HELP)
        elif cmd == "help":
            await event.edit(HELP)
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
        elif cmd == "antispamgroup":
            low = arg.lower()
            if low == "on":
                self.extra["antispam_group"] = True
                save_extra()
                await self.flash(event, "🛡 ضداسپم و ضدلینک گروه روشن شد")
            elif low == "off":
                self.extra["antispam_group"] = False
                save_extra()
                await self.flash(event, "⚪ ضداسپم گروه خاموش شد")
            else:
                st = "روشن" if self.extra.get("antispam_group") else "خاموش"
                await self.flash(event, f"ضداسپم گروه: {st}\nبنویس: `.antispamgroup on` یا `.antispamgroup off`", 5)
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
        elif cmd == "antidel":
            parts = arg.split(maxsplit=1)
            sub = parts[0].lower() if parts else ""
            rest = parts[1].strip() if len(parts) > 1 else ""
            targets = self.extra.setdefault("antidel_targets", [])

            if sub == "on":
                self.extra["antidel"] = True
                save_extra()
                await self.flash(event, "✅ ثبت حذف/ویرایش روشن شد (فقط برای لیست انتخابی).")
            elif sub == "off":
                self.extra["antidel"] = False
                save_extra()
                await self.flash(event, "⚪ ثبت حذف/ویرایش خاموش شد.")
            elif sub == "add":
                try:
                    tid = await self.resolve_antidel_target(event, rest)
                except Exception:
                    tid = None
                if not tid:
                    await self.flash(event, "❌ آیدی، `@یوزرنیم` بده یا در چت ریپلای کن: `.antidel add آیدی`", 6)
                    return
                if tid not in targets:
                    targets.append(tid)
                    save_extra()
                await self.flash(event, f"✅ چت/فرد `{tid}` به لیست زیر نظر اضافه شد.", 5)
            elif sub == "del":
                try:
                    tid = await self.resolve_antidel_target(event, rest)
                except Exception:
                    tid = None
                if not tid and rest.lstrip("-").isdigit():
                    tid = int(rest)
                if tid in targets:
                    targets.remove(tid)
                    save_extra()
                    await self.flash(event, f"🗑 چت/فرد `{tid}` از لیست زیر نظر حذف شد.", 5)
                else:
                    await self.flash(event, "❌ این شناسه در لیست زیر نظر نیست.", 4)
            elif sub == "clear":
                targets.clear()
                save_extra()
                await self.flash(event, "🧹 لیست چت‌ها/افراد زیر نظر پاک شد.", 4)
            elif sub == "list":
                st = "روشن" if self.extra.get("antidel", True) else "خاموش"
                if not targets:
                    await event.edit(
                        f"👁 وضعیت کلی: **{st}**\n"
                        "لیست زیر نظر خالی است (هیچ چتی به‌صورت عمومی به Saved Messages فرستاده نمی‌شود).\n"
                        "افزودن: `.antidel add @username` یا `.antidel add -1001234567890`"
                    )
                else:
                    await event.edit(
                        f"👁 وضعیت کلی: **{st}**\n"
                        "چت‌ها و افراد زیر نظر:\n" + "\n".join(f"• `{x}`" for x in targets)
                    )
            else:
                st = "روشن" if self.extra.get("antidel", True) else "خاموش"
                await self.flash(
                    event,
                    f"وضعیت: {st} | تعداد زیر نظر: {len(targets)}\n"
                    "`.antidel add آیدی_یا_یوزرنیم` (یا ریپلای)\n"
                    "`.antidel del آیدی_یا_یوزرنیم`\n"
                    "`.antidel list` / `.antidel clear`\n"
                    "`.antidel on` / `.antidel off`",
                    8,
                )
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
            mp3_path = os.path.join(DATA_DIR, f"tts_{self.uid}_{int(time.time())}.mp3")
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
            await self.c.send_file(event.chat_id, img, reply_to=event.id)
            try:
                await event.delete()
            except Exception:
                pass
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
            return "\n".join(
