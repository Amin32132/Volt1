# -*- coding: utf-8 -*-
# VoltNet Self — ربات مدیر سلف چندکاربره + فروش اشتراک + مینی‌اپ
# ساخته‌شده با Telethon + aiohttp
#
# نصب:  pip install telethon aiohttp qrcode
# اجرا:  python voltnet.py   (یا روی Railway دیپلویش کن)

import asyncio
import ast
import io
import json
import operator
import os
import random
import re
import secrets
import time
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

from telethon import TelegramClient, events, functions, types, Button, utils
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError, FloodWaitError, AdminRequiredError, ChatAdminRequiredError

try:
    import qrcode
except ImportError:
    qrcode = None

try:
    from gtts import gTTS
except ImportError:
    gTTS = None

try:
    import aiohttp
    from aiohttp import web
except ImportError:
    aiohttp = None
    web = None

# ============ تنظیمات اصلی — این چند خط رو پر کن ============
API_ID = int(os.environ.get("API_ID", "123456"))
API_HASH = os.environ.get("API_HASH", "put_your_api_hash_here")
BOT_TOKEN = os.environ.get("BOT_TOKEN", "put_bot_token_here")
ADMIN_ID = int(os.environ.get("ADMIN_ID", "0"))

CARD_NUMBER = os.environ.get("CARD_NUMBER", "6037-0000-0000-0000")
CARD_OWNER = os.environ.get("CARD_OWNER", "نام صاحب کارت")
TRIAL_DAYS = 1
PLANS = [
    {"name": "۷ روزه", "days": 7, "price": 30000},
    {"name": "۳۰ روزه", "days": 30, "price": 90000},
    {"name": "۹۰ روزه", "days": 90, "price": 220000},
]
MAX_USERS = 50
HTTP_PORT = int(os.environ.get("PORT", "8080"))
MINI_APP_URL = os.environ.get("MINI_APP_URL", "")  # بعد از دیپلوی، آدرس ریلوی‌ت + /app رو اینجا بذار
MINIAPP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "miniapp.html")
# =============================================================

TEHRAN = timezone(timedelta(hours=3, minutes=30))
bot = TelegramClient("voltnet_manager", API_ID, API_HASH)

selves = {}
sessions = {}
subs = {}
auto_cfg = {}
clock_cfg = {}
logging_in = set()
pending_pass = {}
pending_receipt = {}

phone_login_states = {}    # uid -> {"client", "phone", "phone_code_hash", "code", "msg_id", "bot_client"}
awaiting_phone_input = {}  # uid -> bot_client

agents_cfg = {}          # نمایندگی‌ها: uid -> تنظیمات
agent_clients = {}       # uid -> نمونهٔ کلاینتِ رباتِ نمایندگی (فقط در حافظه)
agent_pending_receipt = {}  # uid مشتری -> {"agent": uid نماینده, "plan": شمارهٔ پلن}
leaderboard = {}         # uid -> {"name","wins","plays"} برای بازی‌های مینی‌اپ
appkeys = {}             # کلید(رشته) -> uid ، برای ورود از برنامهٔ اندروید

SESSIONS_FILE = "sessions.json"
SUBS_FILE = "subs.json"
AUTO_FILE = "auto.json"
CLOCK_FILE = "clock.json"
AGENTS_FILE = "agents.json"
LEADER_FILE = "leaderboard.json"
APPKEYS_FILE = "appkeys.json"
EXTRA_FILE = "extra.json"   # یادداشت، یادآوری، زمان‌بندی، دستور اختصاصی، خوش‌آمد، آمار

extra_cfg = {}


def get_extra(uid):
    return extra_cfg.setdefault(uid, {
        "notes": [], "reminders": [], "sched": [], "cmds": {},
        "welcome": {}, "stats": {}, "lang": "fa",
    })


# ---------------------------------------------------------------
#  ذخیره‌سازی ساده روی دیسک (JSON)
# ---------------------------------------------------------------

def _load(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return {int(k): v for k, v in json.load(f).items()}
    return {}


def _save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump({str(k): v for k, v in data.items()}, f, ensure_ascii=False)
    try:
        os.chmod(path, 0o600)
    except Exception:
        pass


def save_sessions(): _save(SESSIONS_FILE, sessions)
def save_subs(): _save(SUBS_FILE, subs)
def save_auto(): _save(AUTO_FILE, auto_cfg)
def save_clock(): _save(CLOCK_FILE, clock_cfg)
def save_extra(): _save(EXTRA_FILE, extra_cfg)
def save_agents(): _save(AGENTS_FILE, agents_cfg)
def save_leaderboard(): _save(LEADER_FILE, leaderboard)


def load_appkeys():
    # کلیدها رشتهٔ تصادفی‌ان، نه عدد — پس از _load عمومی (که کلیدها رو int می‌کنه) استفاده نمی‌کنیم
    if os.path.exists(APPKEYS_FILE):
        try:
            with open(APPKEYS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_appkeys():
    with open(APPKEYS_FILE, "w", encoding="utf-8") as f:
        json.dump(appkeys, f, ensure_ascii=False)
    try:
        os.chmod(APPKEYS_FILE, 0o600)
    except Exception:
        pass


def new_appkey():
    return secrets.token_urlsafe(18)


def get_appkey(uid):
    return get_extra(uid).get("appkey")


def set_appkey(uid, key):
    e = get_extra(uid)
    old = e.get("appkey")
    if old and old in appkeys:
        appkeys.pop(old, None)
    e["appkey"] = key
    appkeys[key] = uid
    save_extra()
    save_appkeys()


def ensure_appkey(uid):
    e = get_extra(uid)
    if not e.get("appkey"):
        set_appkey(uid, new_appkey())
    return e["appkey"]


def app_lookup(key):
    """برمی‌گردونه (uid, خطا). خطا یکی از این‌هاست: None (سالم)، 'invalid'، 'expired'."""
    uid = appkeys.get(key)
    if uid is None:
        return None, "invalid"
    if not has_sub(uid):
        return uid, "expired"
    return uid, None


def is_active_agent(uid):
    a = agents_cfg.get(uid)
    return bool(a and a.get("enabled") and a.get("expires", 0) > time.time())


def has_sub(uid):
    return uid == ADMIN_ID or subs.get(uid, {}).get("expires", 0) > time.time()


def add_days(uid, days):
    s = subs.setdefault(uid, {})
    s["expires"] = max(s.get("expires", 0), time.time()) + days * 86400
    s["warned"] = False
    save_subs()


def left_text(uid):
    if uid == ADMIN_ID:
        return "نامحدود (ادمین)"
    sec = subs.get(uid, {}).get("expires", 0) - time.time()
    if sec <= 0:
        return "تمام شده"
    return f"{int(sec // 86400)} روز و {int(sec % 86400 // 3600)} ساعت"


# ---------------------------------------------------------------
#  ابزارهای مشترک سلف (فونت ساعت، ماشین‌حساب، ...)
# ---------------------------------------------------------------

HELP = (
    "🤖 **راهنمای VoltNet Self**\n\n"
    "`.help` ← همین راهنما\n"
    "`.ping` ← سرعت پاسخ\n"
    "`.clock on` / `.clock off` ← ساعت کنار فامیلی (وقت تهران)\n"
    "`.clock font` / `.clock font 5` ← فونت رقم‌های ساعت\n"
    "`.afk دلیل` / `.back` ← منشی خودکار در پیوی\n"
    "`.font متن` ← فونت‌های شیک (انگلیسی)\n"
    "`.type متن` ← تایپ شدن حرف‌به‌حرف\n"
    "`.del 5` ← پاک کردن ۵ پیام آخر خودت\n"
    "`.save` ← ریپلای روی پیام، ذخیره در Saved Messages\n"
    "`.calc 2+2*5` ← ماشین‌حساب\n"
    "`.id` / `.info` ← آیدی و اطلاعات کاربر (ریپلای کن)\n"
    "`.tts متن` ← تبدیل متن فارسی به پیام صوتی\n\n"
    "⚙️ **کارهای خودکار**\n"
    "`.auto set fish /fish 600` ← تعریف کار (اسم، دستور، هر چند ثانیه)\n"
    "`.auto fish on [@گروه]` / `.auto fish off`\n"
    "`.auto list` / `.auto del fish`\n\n"
    "🧮 **محاسبه و تبدیل**\n"
    "`.unit 10 km mile` ← تبدیل واحد (طول/وزن/دما: c f k)\n"
    "`.ex 100 usd eur` ← تبدیل ارز زنده\n"
    "`.ex 100 usd toman` ← دلار/یورو/طلا به تومان (منبع آزاد، تقریبی)\n"
    "`.date` ← تاریخ شمسی و میلادی امروز\n"
    "`.time london` ← ساعت جهانی یک شهر\n\n"
    "🧰 **ابزار و سرگرمی**\n"
    "`.qr متن یا لینک` ← ساخت تصویر QR\n"
    "`.mail new` ← ساخت یه ایمیل موقت\n"
    "`.mail` / `.mail inbox` ← دیدن پیام‌های رسیده\n"
    "`.mail read شماره` ← خوندن کامل یه پیام\n"
    "`.dice` / `.roll 100` / `.flip` ← تاس، شانس، شیر‌یاخط\n"
    "`.note add متن` / `.note list` / `.note del شماره` ← یادداشت\n"
    "`.remind 10 متن` ← یادآوری بعد از چند دقیقه\n"
    "`.sched 21:30 متن` ← ارسال برنامه‌ریزی‌شدهٔ یک‌بار\n\n"
    "👮 **مدیریت گروه** (باید ادمین باشی)\n"
    "`.ban` / `.unban` / `.mute` / `.unmute` ← ریپلای روی پیام فرد\n"
    "`.pin` ← ریپلای و سنجاق کردن\n"
    "`.purge 20` ← پاک کردن ۲۰ پیام اخیر گروه\n"
    "`.welcome on متن` / `.welcome off` ← خوش‌آمدگویی به عضو جدید\n"
    "`.stats` ← تعداد پیام‌های ثبت‌شده در این چت\n\n"
    "🔐 **امنیت و بکاپ**\n"
    "`.sessions` ← لیست نشست‌های فعال حساب\n"
    "`.endsessions` ← بستن همهٔ نشست‌های دیگه\n"
    "`.backup` ← فرستادن بکاپ تنظیمات به Saved Messages\n\n"
    "🧩 **دستور اختصاصی**\n"
    "`.cmd add سلام متن‌پاسخ` ← ساخت دستور خودت\n"
    "`.cmd list` / `.cmd del سلام`\n\n"
    "⚠️ نرخ تومان از یه منبع آزاد و رایگانه، فقط تقریبیه نه رسمی/بانکی.\n"
    "موارد زیر هم عمداً اضافه نشدن: تاریخ قمری (تقریبیه، دقیق نمی‌شه حسابش کرد)،\n"
    "اتصال API دلخواه و پلاگین اجرای کد (خطر امنیتی)، خواندن QR (نیاز به کتابخونهٔ ناپایدار داره)."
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
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right = safe_eval(node.left), safe_eval(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 100:
            raise ValueError("big")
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


# ---------------------------------------------------------------
#  تبدیل تاریخ (میلادی ← شمسی) — با کتابخونهٔ jdatetime (دقیق و تست‌شده)
# ---------------------------------------------------------------

try:
    import jdatetime
except ImportError:
    jdatetime = None

JALALI_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                 "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]


def jalali_str(dt):
    if not jdatetime:
        return "❌ ماژول jdatetime نصب نیست."
    j = jdatetime.date.fromgregorian(day=dt.day, month=dt.month, year=dt.year)
    return f"{j.day} {JALALI_MONTHS[j.month - 1]} {j.year}"


# ---------------------------------------------------------------
#  ساعت جهانی — چند شهر پرکاربرد
# ---------------------------------------------------------------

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


# ---------------------------------------------------------------
#  تبدیل واحد — جدول ثابت، بدون نیاز به اینترنت
# ---------------------------------------------------------------

UNIT_FACTORS = {
    # طول، نسبت به متر
    "m": 1.0, "متر": 1.0, "km": 1000.0, "کیلومتر": 1000.0, "cm": 0.01, "سانتی متر": 0.01,
    "mm": 0.001, "mile": 1609.344, "مایل": 1609.344, "yard": 0.9144, "foot": 0.3048,
    "ft": 0.3048, "inch": 0.0254,
    # وزن، نسبت به کیلوگرم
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
    same_group = any(f in g and t in g for g in UNIT_GROUPS)
    if not same_group:
        raise ValueError("incompatible units")
    return value * UNIT_FACTORS[f] / UNIT_FACTORS[t]


CMD_RE = r"^\.(\w+)(?:\s+([\s\S]+))?$"


# ---------------------------------------------------------------
#  یک سلف برای یک کاربر
# ---------------------------------------------------------------

class UserSelf:
    def __init__(self, client, uid):
        self.c = client
        self.uid = uid
        self.tasks = auto_cfg.setdefault(uid, {})
        self.auto_handles = {}
        self.clock_cfg = clock_cfg.setdefault(uid, {"enabled": False, "font": 1, "base": ""})
        self.clock_task = None
        self.afk = None
        self.afk_since = 0
        self.replied = set()
        self.extra = get_extra(uid)
        client.add_event_handler(self.on_cmd, events.NewMessage(outgoing=True, pattern=CMD_RE))
        client.add_event_handler(self.on_incoming, events.NewMessage(incoming=True))
        client.add_event_handler(self.on_chat_join, events.ChatAction)
        self.misc_task = asyncio.create_task(self.misc_loop())
        for name, t in self.tasks.items():
            if t.get("enabled") and t.get("chat"):
                self.start_auto(name)
        if self.clock_cfg.get("enabled"):
            self.start_clock()

    async def stop(self):
        if self.clock_task:
            self.clock_task.cancel()
        if getattr(self, "misc_task", None):
            self.misc_task.cancel()
        for h in self.auto_handles.values():
            h.cancel()
        self.auto_handles.clear()
        try:
            await self.c.disconnect()
        except Exception:
            pass

    async def flash(self, event, text, seconds=3):
        await event.edit(text)
        await asyncio.sleep(seconds)
        await event.delete()

    # ----- ساعت -----

    def start_clock(self):
        if self.clock_task:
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
        if self.clock_task:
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
            await asyncio.sleep(60 - datetime.now(TEHRAN).second + 0.5)

    # ----- کارهای خودکار -----

    def start_auto(self, name):
        old = self.auto_handles.pop(name, None)
        if old:
            old.cancel()
        self.auto_handles[name] = asyncio.create_task(self.auto_loop(name))

    def stop_auto(self, name):
        h = self.auto_handles.pop(name, None)
        if h:
            h.cancel()

    async def auto_loop(self, name):
        await asyncio.sleep(random.uniform(2, 8))
        while True:
            t = self.tasks.get(name)
            if not t or not t.get("enabled") or not t.get("chat"):
                return
            try:
                await self.c.send_message(t["chat"], t["text"])
            except Exception as e:
                print("auto error:", name, e)
            await asyncio.sleep(t["every"] * random.uniform(0.9, 1.3))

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
            if name not in self.tasks and len(self.tasks) >= 10:
                await self.flash(event, "❌ حداکثر ۱۰ کار می‌تونی تعریف کنی")
                return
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
                    await self.flash(event, "❌ این گروه رو پیدا نکردم. باید عضوش باشی.", 6)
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
            await self.flash(event, usage, 5)

    # ----- دستورها -----

    async def on_cmd(self, event):
        cmd = event.pattern_match.group(1).lower()
        arg = (event.pattern_match.group(2) or "").strip()

        if cmd == "help":
            await event.edit(HELP)

        elif cmd == "ping":
            start = time.time()
            await event.edit("🏓 ...")
            await event.edit(f"🏓 پینگ: `{int((time.time() - start) * 1000)}` ms")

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

        elif cmd == "del":
            n = min(int(arg) if arg.isdigit() else 1, 100)
            msgs = await self.c.get_messages(event.chat_id, limit=n + 1, from_user="me")
            await self.c.delete_messages(event.chat_id, msgs)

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
            name = ((getattr(user, "first_name", "") or "") + " " + (getattr(user, "last_name", "") or "")).strip()
            username = getattr(user, "username", None)
            await event.edit(
                f"👤 **اطلاعات کاربر**\nنام: {name or '-'}\n"
                f"یوزرنیم: {('@' + username) if username else '-'}\nآیدی: `{user.id}`")

        elif cmd == "tts":
            if not arg:
                await self.flash(event, "بنویس: `.tts سلام دنیا`")
                return
            if not gTTS:
                await event.edit("❌ ماژول gTTS نصب نیست. `pip install gTTS` رو روی سرور بزن.")
                return
            await event.edit("🎙 در حال ساخت پیام صوتی…")
            ogg_path = None
            mp3_path = None
            try:
                mp3_path = f"tts_{self.uid}_{int(time.time())}.mp3"
                await asyncio.to_thread(lambda: gTTS(text=arg[:500], lang="fa").save(mp3_path))
                ogg_path = mp3_path.replace(".mp3", ".ogg")
                proc = await asyncio.create_subprocess_exec(
                    "ffmpeg", "-y", "-i", mp3_path, "-c:a", "libopus", ogg_path,
                    stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                await proc.wait()
                send_path = ogg_path if proc.returncode == 0 and os.path.exists(ogg_path) else mp3_path
                reply = await event.get_reply_message()
                await self.c.send_file(
                    event.chat_id, send_path, voice_note=(send_path == ogg_path),
                    reply_to=reply.id if reply else None)
                await event.delete()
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

        elif cmd == "ex":
            parts = arg.split()
            if len(parts) != 3:
                await event.edit("❌ مثال: `.ex 100 usd eur`\nبرای تومان: `.ex 100 usd toman`")
                return
            amount, frm, to = parts[0], parts[1].upper(), parts[2].upper()
            if to in ("TOMAN", "TMN", "IRR", "RIAL", "تومان"):
                await self._ex_toman(event, amount, frm)
                return
            if not aiohttp:
                await event.edit("❌ ماژول aiohttp نصب نیست.")
                return
            try:
                async with aiohttp.ClientSession() as s:
                    async with s.get(f"https://api.frankfurter.app/latest?amount={float(amount)}&from={frm}&to={to}",
                                      timeout=aiohttp.ClientTimeout(total=10)) as r:
                        if r.status != 200:
                            raise ValueError("bad status")
                        data = await r.json()
                res = data["rates"][to]
                await event.edit(f"💱 `{amount} {frm}` = `{round(res, 2)} {to}`")
            except Exception:
                await event.edit("❌ نرخ پیدا نشد. کد ارز رو چک کن (مثل USD, EUR, GBP).")

        elif cmd == "date":
            now = datetime.now(TEHRAN)
            await event.edit(f"📅 شمسی: **{jalali_str(now)}**\n📅 میلادی: {now.strftime('%Y-%m-%d')}")

        elif cmd == "time":
            if not arg:
                await self.flash(event, "بنویس: `.time tehran` یا `.time london`")
                return
            tz_name = CITY_TZ.get(arg.strip().lower()) or CITY_TZ.get(arg.strip())
            if not tz_name:
                await event.edit("❌ این شهر رو ندارم. مثلاً: تهران، لندن، دبی، توکیو، نیویورک، مسکو، پاریس")
                return
            now = datetime.now(ZoneInfo(tz_name))
            await event.edit(f"🌍 ساعت {arg}: **{now.strftime('%H:%M:%S')}** ({now.strftime('%Y-%m-%d')})")

        elif cmd == "qr":
            if not arg:
                await self.flash(event, "بنویس: `.qr https://example.com`")
                return
            img = make_qr(arg)
            await self.c.send_file(event.chat_id, img, reply_to=event.id)
            await event.delete()

        elif cmd == "mail":
            await self.mail_cmd(event, arg)

        elif cmd == "dice":
            await event.edit(f"🎲 عدد تاس: **{random.randint(1, 6)}**")

        elif cmd == "roll":
            n = int(arg) if arg.isdigit() and 1 <= int(arg) <= 1000 else 100
            await event.edit(f"🎯 عدد شانس (۱ تا {n}): **{random.randint(1, n)}**")

        elif cmd == "flip":
            await event.edit(f"🪙 {random.choice(['شیر', 'خط'])}")

        elif cmd == "note":
            a = arg.split(maxsplit=1)
            sub = a[0] if a else "list"
            if sub == "add" and len(a) > 1:
                self.extra["notes"].append(a[1])
                save_extra()
                await self.flash(event, "✅ یادداشت ذخیره شد")
            elif sub == "del" and len(a) > 1 and a[1].isdigit():
                idx = int(a[1]) - 1
                if 0 <= idx < len(self.extra["notes"]):
                    self.extra["notes"].pop(idx)
                    save_extra()
                    await self.flash(event, "🗑 حذف شد")
                else:
                    await self.flash(event, "❌ شماره نامعتبره")
            else:
                if not self.extra["notes"]:
                    await event.edit("یادداشتی نداری.\n`.note add متن` / `.note del شماره`")
                else:
                    lines = [f"{i + 1}. {n}" for i, n in enumerate(self.extra["notes"])]
                    await event.edit("📝 **یادداشت‌ها**\n" + "\n".join(lines))

        elif cmd == "remind":
            parts = arg.split(maxsplit=1)
            if len(parts) != 2 or not parts[0].isdigit():
                await self.flash(event, "بنویس: `.remind 10 یادت باشه فلان کار`  (عدد = دقیقه دیگر)")
                return
            due = time.time() + int(parts[0]) * 60
            self.extra["reminders"].append({"due": due, "text": parts[1], "chat": event.chat_id})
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
            self.extra["sched"].append({"due": target.timestamp(), "text": text, "chat": event.chat_id})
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
            except (AdminRequiredError, ChatAdminRequiredError):
                await event.edit("❌ تو این گروه ادمین نیستی")
            except Exception as e:
                await event.edit(f"❌ نشد: {e}")

        elif cmd == "pin":
            reply = await event.get_reply_message()
            if not reply:
                await self.flash(event, "روی پیام ریپلای کن و `.pin` بزن")
                return
            try:
                await self.c.pin_message(event.chat_id, reply.id, notify=False)
                await self.flash(event, "📌 سنجاق شد")
            except (AdminRequiredError, ChatAdminRequiredError):
                await event.edit("❌ تو این گروه ادمین نیستی")

        elif cmd == "purge":
            n = min(int(arg) if arg.isdigit() else 10, 200)
            try:
                msgs = await self.c.get_messages(event.chat_id, limit=n + 1)
                await self.c.delete_messages(event.chat_id, msgs)
            except Exception as e:
                await event.edit(f"❌ نشد: {e}")

        elif cmd == "welcome":
            a = arg.split(maxsplit=1)
            chat_key = str(event.chat_id)
            if a and a[0] == "off":
                self.extra["welcome"].pop(chat_key, None)
                save_extra()
                await self.flash(event, "⚪ خوش‌آمد خاموش شد")
            elif a and a[0] == "on" and len(a) > 1:
                self.extra["welcome"][chat_key] = a[1]
                save_extra()
                await self.flash(event, "✅ پیام خوش‌آمد تنظیم شد")
            else:
                await self.flash(event, "بنویس: `.welcome on متن خوش‌آمد` یا `.welcome off`", 6)

        elif cmd == "stats":
            chat_key = str(event.chat_id)
            n = self.extra["stats"].get(chat_key, 0)
            await event.edit(f"📊 تعداد پیام‌های ثبت‌شده در این چت: **{n}**")

        elif cmd == "sessions":
            try:
                auths = await self.c(functions.account.GetAuthorizationsRequest())
                lines = ["🔐 **نشست‌های فعال**"]
                for a in auths.authorizations:
                    cur = " (همین)" if a.current else ""
                    lines.append(f"- {a.device_model} / {a.platform}{cur}")
                await event.edit("\n".join(lines))
            except Exception as e:
                await event.edit(f"❌ نشد: {e}")

        elif cmd == "endsessions":
            try:
                await self.c(functions.auth.ResetAuthorizationsRequest())
                await event.edit("✅ همهٔ نشست‌های دیگه بسته شدن")
            except Exception as e:
                await event.edit(f"❌ نشد: {e}")

        elif cmd == "backup":
            data = {"clock": self.clock_cfg, "auto": self.tasks, "extra": self.extra}
            buf = io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode())
            buf.name = "voltnet_backup.json"
            await self.c.send_file("me", buf)
            await self.flash(event, "✅ بکاپ به پیام‌های ذخیره‌شده فرستاده شد")

        elif cmd == "cmd":
            a = arg.split(maxsplit=2)
            if a and a[0] == "add" and len(a) == 3:
                self.extra["cmds"][a[1].lower()] = a[2]
                save_extra()
                await self.flash(event, f"✅ دستور `.{a[1]}` ساخته شد")
            elif a and a[0] == "del" and len(a) >= 2:
                self.extra["cmds"].pop(a[1].lower(), None)
                save_extra()
                await self.flash(event, "🗑 حذف شد")
            elif a and a[0] == "list":
                if not self.extra["cmds"]:
                    await event.edit("دستور اختصاصی نداری.\n`.cmd add اسم متن‌پاسخ`")
                else:
                    await event.edit("🧩 **دستورهای اختصاصی**\n" + "\n".join(f"`.{k}`" for k in self.extra["cmds"]))
            else:
                await self.flash(event, "بنویس: `.cmd add نام متن`، `.cmd del نام`، `.cmd list`", 6)

        elif cmd in self.extra.get("cmds", {}):
            await event.edit(self.extra["cmds"][cmd])

    async def _ex_toman(self, event, amount, frm):
        if not aiohttp:
            await event.edit("❌ ماژول aiohttp نصب نیست.")
            return
        if frm not in ("USD", "EUR", "GOLD", "GOLD18"):
            await event.edit("❌ فعلاً فقط `USD`، `EUR` و `GOLD` (طلای ۱۸ عیار، گرمی) به تومان پشتیبانی می‌شه.")
            return
        wanted = {
            "USD": ["usd_irr_free", "usd_irr", "price_dollar_rl", "usd"],
            "EUR": ["eur_irr_free", "eur_irr", "price_eur", "eur"],
            "GOLD": ["gold_18k_irr", "geram18", "gold18"],
            "GOLD18": ["gold_18k_irr", "geram18", "gold18"],
        }[frm]
        try:
            async with aiohttp.ClientSession() as s:
                async with s.get("https://iran-market.github.io/data/popular.json",
                                  timeout=aiohttp.ClientTimeout(total=10)) as r:
                    if r.status != 200:
                        raise ValueError("bad status")
                    data = await r.json()
            rows = data.get("data", data if isinstance(data, list) else [])
            price = None
            for row in rows:
                sym = str(row.get("symbol", "")).lower()
                if sym in wanted or any(w in sym for w in wanted):
                    for key in ("price", "p", "value"):
                        if key in row:
                            price = row[key]
                            break
                    if price is not None:
                        break
            if price is None:
                raise ValueError("symbol not found")
            total = float(amount) * float(price)
            await event.edit(f"💱 `{amount} {frm}` ≈ `{int(total):,}` تومان\n"
                              f"(منبع: بازار آزاد، فقط تقریبیه و لحظه‌به‌لحظه تغییر می‌کنه)")
        except Exception as e:
            print("ex_toman error:", e)
            await event.edit("❌ نرخ تومان الان در دسترس نیست. این یه منبع رایگان جامعه‌محوره و گاهی قطع می‌شه.")

    # ----- ایمیل موقت (1secmail، رایگان و بدون نیاز به کلید) -----

    MAIL_DOMAINS = ["1secmail.com", "1secmail.org", "1secmail.net"]

    async def mail_cmd(self, event, arg):
        if not aiohttp:
            await event.edit("❌ ماژول aiohttp نصب نیست.")
            return
        a = arg.split()
        sub = a[0] if a else "inbox"
        box = self.extra.get("tempmail")

        if sub == "new":
            login = "u" + "".join(random.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(10))
            domain = random.choice(self.MAIL_DOMAINS)
            self.extra["tempmail"] = {"login": login, "domain": domain}
            save_extra()
            await event.edit(f"📧 ایمیل موقتت ساخته شد:\n`{login}@{domain}`\n\n"
                              f"برای دیدن پیام‌ها: `.mail` یا `.mail inbox`")
            return

        if not box:
            await self.flash(event, "اول بساز: `.mail new`", 6)
            return

        login, domain = box["login"], box["domain"]

        if sub == "read" and len(a) > 1 and a[1].isdigit():
            try:
                async with aiohttp.ClientSession() as s:
                    url = (f"https://www.1secmail.com/api/v1/?action=readMessage"
                           f"&login={login}&domain={domain}&id={a[1]}")
                    async with s.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
                        msg = await r.json()
                if not msg or "error" in msg:
                    raise ValueError("not found")
                body = (msg.get("textBody") or msg.get("body") or "(بدون متن)")[:1500]
                await event.edit(f"✉️ **از:** {msg.get('from','-')}\n"
                                  f"**موضوع:** {msg.get('subject','-')}\n\n{body}")
            except Exception:
                await event.edit("❌ این پیام پیدا نشد.")
            return

        # inbox / پیش‌فرض
        try:
            async with aiohttp.ClientSession() as s:
                url = f"https://www.1secmail.com/api/v1/?action=getMessages&login={login}&domain={domain}"
                async with s.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
                    messages = await r.json()
            if not messages:
                await event.edit(f"📭 صندوق `{login}@{domain}` خالیه.\n(هر چند ثانیه دوباره `.mail` بزن)")
                return
            lines = [f"📬 **صندوق** `{login}@{domain}`"]
            for m in messages[:10]:
                lines.append(f"`{m['id']}` از {m.get('from','-')} — {m.get('subject','-')}")
            lines.append("\nبرای خوندن کامل: `.mail read شماره`")
            await event.edit("\n".join(lines))
        except Exception:
            await event.edit("❌ سرویس ایمیل موقت الان در دسترس نیست.")

    async def misc_loop(self):
        tick = 0
        while True:
            await asyncio.sleep(20)
            tick += 1
            if tick % 6 == 0:
                save_extra()
            now = time.time()
            changed = False
            for key in ("reminders", "sched"):
                due_items = [x for x in self.extra.get(key, []) if x["due"] <= now]
                if not due_items:
                    continue
                for item in due_items:
                    try:
                        prefix = "⏰ یادآوری: " if key == "reminders" else ""
                        await self.c.send_message(item["chat"], prefix + item["text"])
                    except Exception as e:
                        print("misc_loop send error:", e)
                    self.extra[key].remove(item)
                changed = True
            if changed:
                save_extra()

    async def on_chat_join(self, event):
        chat_key = str(event.chat_id)
        text = self.extra.get("welcome", {}).get(chat_key)
        if not text or not event.user_joined and not event.user_added:
            return
        try:
            await self.c.send_message(event.chat_id, text)
        except Exception as e:
            print("welcome error:", e)

    async def on_incoming(self, event):
        chat_key = str(event.chat_id)
        stats = self.extra.setdefault("stats", {})
        stats[chat_key] = stats.get(chat_key, 0) + 1

        if not self.afk or not event.is_private:
            return
        sender = await event.get_sender()
        if not sender or getattr(sender, "bot", False) or sender.id == 777000:
            return
        if sender.id in self.replied:
            return
        self.replied.add(sender.id)
        mins = int((time.time() - self.afk_since) / 60)
        await event.reply(f"سلام 👋\nالان آنلاین نیستم.\n📌 {self.afk}\n⏱ {mins} دقیقه است که نیستم.")

    # ----- خلاصهٔ وضعیت، برای مینی‌اپ -----

    async def status_dict(self):
        me = await self.c.get_me()
        return {
            "id": me.id,
            "first_name": me.first_name or "",
            "last_name": me.last_name or "",
            "username": me.username,
            "phone": me.phone,
            "clock": self.clock_cfg,
            "afk": bool(self.afk),
            "afk_text": self.afk or "",
            "tasks": self.tasks,
        }


# ---------------------------------------------------------------
#  راه‌اندازی سلف‌های ذخیره‌شده
# ---------------------------------------------------------------

async def start_user(uid, string_session):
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
            if not await start_user(uid, s):
                sessions.pop(uid, None)
        except Exception as e:
            print("خطا در بالا آوردن", uid, e)
        await asyncio.sleep(1)
    save_sessions()
    print(f"✅ {len(selves)} سلف فعال شد")


# ---------------------------------------------------------------
#  ربات مدیر: فروش، لاگین، پنل ساعت
# ---------------------------------------------------------------

START_TEXT = (
    "⚡️ **VoltNet Self**\n\n"
    "سلف حرفه‌ای تلگرام با ساعت کنار اسم، پاسخ خودکار، کارهای خودکار و ابزارهای بیشتر.\n\n"
    "🔐 **قبل از شروع بدون:**\n"
    "• ورود با شماره تلفن و کد ورود (کیبورد شیشه‌ای امن) انجام می‌شه.\n"
    "• هر موقع خواستی /logout بزن تا کامل حذف بشه.\n"
    "• پیشنهاد: رمز دومرحله‌ای (2FA) داشته باش."
)


def main_buttons(uid=None):
    rows = []
    if MINI_APP_URL:
        link = MINI_APP_URL + (f"?uid={uid}" if uid else "")
        rows.append([Button.url("📱 مینی‌اپ VoltNet", link)])
    rows += [
        [Button.inline("🚀 ساخت سلف", b"login")],
        [Button.inline("💳 خرید اشتراک", b"buy"), Button.inline("📊 وضعیت من", b"status")],
        [Button.inline("⏰ ساعت کنار اسم", b"ckp")],
    ]
    if TRIAL_DAYS > 0:
        rows.insert(2, [Button.inline(f"🎁 تست رایگان {TRIAL_DAYS} روزه", b"trial")])
    rows.append([Button.inline("🗑 حذف سلف من", b"logout")])
    return rows


@bot.on(events.NewMessage(pattern=r"^/start$", func=lambda e: e.is_private))
async def on_start(event):
    await event.respond(START_TEXT, buttons=main_buttons(event.sender_id))


@bot.on(events.NewMessage(pattern=r"^/status$", func=lambda e: e.is_private))
async def on_status_cmd(event):
    await show_status(event)


@bot.on(events.NewMessage(pattern=r"^/users$", func=lambda e: e.is_private))
async def on_users(event):
    if event.sender_id != ADMIN_ID:
        return
    lines = [f"👥 سلف فعال: {len(selves)} از {MAX_USERS}", ""]
    for uid in list(subs)[:40]:
        on = "🟢" if uid in selves else "⚪"
        lines.append(f"{on} `{uid}` ← {left_text(uid)}")
    lines.append("\nافزودن دستی اشتراک: `/add آیدی روز`")
    await event.respond("\n".join(lines))


@bot.on(events.NewMessage(pattern=r"^/add (\d+) (\d+)$", func=lambda e: e.is_private))
async def on_add(event):
    if event.sender_id != ADMIN_ID:
        return
    uid, days = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    await activate(uid, days)
    await event.respond(f"✅ {days} روز به `{uid}` اضافه شد.")


@bot.on(events.NewMessage(pattern=r"^/addagent (\d+) (\d+)$", func=lambda e: e.is_private))
async def on_addagent(event):
    if event.sender_id != ADMIN_ID:
        return
    uid, days = int(event.pattern_match.group(1)), int(event.pattern_match.group(2))
    a = agents_cfg.setdefault(uid, {"commission": 20, "sales": [], "token": None, "card_num": "", "card_owner": ""})
    a["enabled"] = True
    a["expires"] = max(a.get("expires", 0), time.time()) + days * 86400
    a["warned"] = False
    save_agents()
    await event.respond(f"✅ `{uid}` به مدت {days} روز نماینده شد.")
    try:
        await bot.send_message(
            uid,
            f"🎉 نمایندگی VoltNet Self برات فعال شد ({days} روز)!\n\n"
            "۱) از @BotFather یه ربات جدید با اسم دلخواه خودت بساز و توکنشو بگیر\n"
            "۲) اینجا بفرست: `/setbottoken توکن`\n"
            "۳) شماره کارتت رو بده: `/setcard شماره‌کارت نام‌صاحب‌کارت`\n"
            "۴) وضعیتت: `/agentstatus`")
    except Exception:
        pass


@bot.on(events.NewMessage(pattern=r"^/agents$", func=lambda e: e.is_private))
async def on_agents(event):
    if event.sender_id != ADMIN_ID:
        return
    if not agents_cfg:
        await event.respond("نماینده‌ای ثبت نشده.\nافزودن: `/addagent آیدی روز`")
        return
    lines = ["🧑‍💼 **نماینده‌ها**"]
    for uid, a in agents_cfg.items():
        st = "🟢" if is_active_agent(uid) else "⚪"
        rev = sum(s["amount"] for s in a.get("sales", []))
        left = max(0, int((a.get("expires", 0) - time.time()) // 86400))
        lines.append(f"{st} `{uid}` — {a.get('commission', 20)}٪ — فروش: {rev:,} ت — {left} روز مونده")
    await event.respond("\n".join(lines))


@bot.on(events.NewMessage(pattern=r"^/setcommission (\d+) (\d+)$", func=lambda e: e.is_private))
async def on_setcommission(event):
    if event.sender_id != ADMIN_ID:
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
        await event.respond("❌ نمایندگیت فعال نیست. از ادمین بخواه فعالش کنه.")
        return
    agents_cfg[uid]["token"] = event.pattern_match.group(1).strip()
    save_agents()
    msg = await event.respond("⏳ در حال راه‌اندازی ربات نمایندگیت…")
    ok = await start_agent_bot(uid)
    await msg.edit("✅ ربات نمایندگیت روشن شد! مشتری‌هات می‌تونن باهاش `/start` بزنن." if ok else
                    "❌ این توکن کار نکرد. از @BotFather یه توکن معتبر بگیر و دوباره `/setbottoken` بزن.")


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
    rev = sum(s["amount"] for s in a.get("sales", []))
    commission_amount = rev * a.get("commission", 20) // 100
    st = "🟢 فعال" if is_active_agent(uid) else "⚪ غیرفعال/تمام‌شده"
    left = max(0, int((a.get("expires", 0) - time.time()) // 86400))
    await event.respond(
        f"🧑‍💼 **وضعیت نمایندگی**\nوضعیت: {st}\nروز باقی‌مانده: {left}\n"
        f"ربات نمایندگی: {'روشن' if uid in agent_clients else 'خاموش'}\n"
        f"تعداد فروش: {len(a.get('sales', []))}\nمجموع فروش: {rev:,} تومان\n"
        f"سهم تو ({a.get('commission', 20)}٪ از فروش): {commission_amount:,} تومان")


@bot.on(events.NewMessage(pattern=r"^/backupall$", func=lambda e: e.is_private))
async def on_backupall(event):
    if event.sender_id != ADMIN_ID:
        return
    await event.respond("📦 در حال آماده‌سازی بکاپ کامل…")
    data = {
        "sessions": sessions, "subs": subs, "auto": auto_cfg, "clock": clock_cfg,
        "extra": extra_cfg, "agents": agents_cfg, "leaderboard": leaderboard,
        "appkeys": appkeys,
    }
    buf = io.BytesIO(json.dumps(data, ensure_ascii=False, indent=2).encode())
    buf.name = f"voltnet_full_backup_{int(time.time())}.json"
    await bot.send_file(
        ADMIN_ID, buf,
        caption="📦 بکاپ کامل VoltNet Self\nاین فایل رو جایی امن نگه دار.\n\n"
                "برای بازگردانی (رو همین اکانت یا یه ربات/سرور جدید):\n"
                "رو همین فایل ریپلای کن و `/restoreall` بزن.")


@bot.on(events.NewMessage(pattern=r"^/restoreall$", func=lambda e: e.is_private))
async def on_restoreall(event):
    if event.sender_id != ADMIN_ID:
        return
    reply = await event.get_reply_message()
    if not reply or not reply.document:
        await event.respond("❌ اول روی فایل بکاپ (همونی که `/backupall` داد) ریپلای کن، بعد `/restoreall` بزن.")
        return
    msg = await event.respond("⏳ در حال بازگردانی…")
    try:
        raw = await reply.download_media(file=bytes)
        data = json.loads(raw.decode("utf-8"))

        def conv(d):
            return {int(k): v for k, v in d.items()}

        sessions.clear(); sessions.update(conv(data.get("sessions", {})))
        subs.clear(); subs.update(conv(data.get("subs", {})))
        auto_cfg.clear(); auto_cfg.update(conv(data.get("auto", {})))
        clock_cfg.clear(); clock_cfg.update(conv(data.get("clock", {})))
        extra_cfg.clear(); extra_cfg.update(conv(data.get("extra", {})))
        agents_cfg.clear(); agents_cfg.update(conv(data.get("agents", {})))
        leaderboard.clear(); leaderboard.update(conv(data.get("leaderboard", {})))
        appkeys.clear(); appkeys.update(data.get("appkeys", {}))
        save_sessions(); save_subs(); save_auto(); save_clock()
        save_extra(); save_agents(); save_leaderboard(); save_appkeys()

        await msg.edit("⏳ بکاپ لود شد، الان سلف‌ها و ربات‌های نمایندگی رو روشن می‌کنم…")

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

        await msg.edit(
            f"✅ بازگردانی کامل شد.\n"
            f"👥 {len(sessions)} حساب، 🧑‍💼 {len(agents_cfg)} نماینده، 🟢 {len(selves)} سلف روشن.\n\n"
            "نکته: اگه سشن قدیمی (سروری که قبلاً باز بوده) هنوز جایی روشنه، اول اونو خاموش کن "
            "تا با این یکی تداخل نکنه.")
    except Exception as e:
        print("restoreall error:", e)
        await msg.edit(f"❌ بازگردانی انجام نشد: {e}")


@bot.on(events.NewMessage(pattern=r"^/buy$", func=lambda e: e.is_private))
async def on_buy(event):
    await show_plans(event)


@bot.on(events.NewMessage(pattern=r"^/cancel$", func=lambda e: e.is_private))
async def on_cancel(event):
    uid = event.sender_id
    pending_receipt.pop(uid, None)
    await cleanup_phone_login(uid)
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


@bot.on(events.NewMessage(pattern=r"^/appkey$", func=lambda e: e.is_private))
async def on_appkey(event):
    uid = event.sender_id
    key = ensure_appkey(uid)
    await event.respond(
        f"🔑 **کلید برنامهٔ اندروید**\n`{key}`\n\n"
        "این کلید رو تو برنامه وارد کن تا به سلفت وصل بشه.\n"
        "⚠️ این کلید فقط مال خودته و معادل رمز عبورته — به کسی ندش.\n"
        "تا وقتی اشتراکت فعاله کار می‌کنه؛ اگه تموم بشه برنامه میگه «کلید منقضی شده».",
        buttons=[[Button.inline("🔁 ساخت کلید جدید (کلید قبلی غیرفعال می‌شه)", b"newkey")]])


@bot.on(events.NewMessage(pattern=r"^/newappkey$", func=lambda e: e.is_private))
async def on_newappkey(event):
    uid = event.sender_id
    set_appkey(uid, new_appkey())
    await event.respond(f"✅ کلید جدید ساخته شد:\n`{get_appkey(uid)}`\n\nکلید قبلی همین الان از کار افتاد.")


@bot.on(events.CallbackQuery)
async def on_button(event):
    data = event.data
    if data == b"login":
        await event.answer(); await do_login(event)
    elif data == b"logout":
        await event.answer(); await do_logout(event)
    elif data == b"buy":
        await event.answer(); await show_plans(event)
    elif data == b"trial":
        await event.answer(); await give_trial(event)
    elif data == b"status":
        await event.answer(); await show_status(event)
    elif data == b"ckp":
        await event.answer(); await show_clock_panel(event)
    elif data.startswith(b"ck:"):
        await clock_action(event)
    elif data.startswith(b"plan:"):
        await event.answer(); await choose_plan(event)
    elif data.startswith((b"ok:", b"no:")):
        await admin_decide(event)
    elif data == b"newkey":
        await event.answer()
        set_appkey(event.sender_id, new_appkey())
        await event.respond(f"✅ کلید جدید ساخته شد:\n`{get_appkey(event.sender_id)}`\n\nکلید قبلی از کار افتاد.")
    elif data.startswith(b"otp:"):
        await handle_otp_keypad(event, bot)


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


@bot.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id in awaiting_phone_input))
async def on_phone_input_main(event):
    await handle_phone_received(event, bot)


@bot.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id in pending_receipt))
async def on_receipt(event):
    text = event.raw_text or ""
    if text.startswith("/"):
        return
    if not (event.photo or text):
        return
    uid = event.sender_id
    i = pending_receipt.pop(uid)
    p = PLANS[i]
    sender = await event.get_sender()
    uname = f"@{sender.username}" if getattr(sender, "username", None) else "-"
    await bot.forward_messages(ADMIN_ID, event.message)
    await bot.send_message(
        ADMIN_ID,
        f"🧾 درخواست خرید\n👤 `{uid}` ({uname})\n📦 {p['name']} — {p['price']:,} تومان",
        buttons=[[Button.inline("✅ تایید", f"ok:{uid}:{i}".encode()),
                  Button.inline("❌ رد", f"no:{uid}".encode())]])
    await event.respond("✅ رسیدت برای ادمین رفت. بعد از بررسی خبرت می‌کنم.")


# ---------------- توابع کمکی فروش/لاگین/ساعت ----------------

async def activate(uid, days):
    add_days(uid, days)
    if uid in sessions and uid not in selves:
        try:
            await start_user(uid, sessions[uid])
        except Exception as e:
            print("restart error:", e)
    try:
        await bot.send_message(uid, f"🎉 اشتراکت فعال شد. باقی‌مانده: {left_text(uid)}")
    except Exception:
        pass


async def show_plans(event):
    rows = [[Button.inline(f"{p['name']} — {p['price']:,} تومان", f"plan:{i}".encode())]
            for i, p in enumerate(PLANS)]
    await event.respond("💳 **خرید اشتراک**\nیکی از پلن‌ها رو انتخاب کن:", buttons=rows)


async def choose_plan(event):
    uid = event.sender_id
    i = int(event.data.decode().split(":")[1])
    if i >= len(PLANS):
        return
    p = PLANS[i]
    pending_receipt[uid] = i
    await event.respond(
        f"💳 پلن **{p['name']}**\nمبلغ: **{p['price']:,}** تومان\n\n"
        f"کارت‌به‌کارت کن به:\n`{CARD_NUMBER}`\n👤 {CARD_OWNER}\n\n"
        "📸 بعد از پرداخت، عکس رسید (یا شماره پیگیری) رو همین‌جا بفرست.\nانصراف: /cancel")


async def admin_decide(event):
    if event.sender_id != ADMIN_ID:
        await event.answer("فقط ادمین", alert=True)
        return
    parts = event.data.decode().split(":")
    uid = int(parts[1])
    if parts[0] == "ok":
        days = PLANS[int(parts[2])]["days"]
        await activate(uid, days)
        await event.edit(f"✅ تایید شد: `{uid}` ← {days} روز")
    else:
        try:
            await bot.send_message(uid, "❌ پرداختت تایید نشد.")
        except Exception:
            pass
        await event.edit(f"❌ رد شد: `{uid}`")


async def start_agent_bot(agent_uid):
    a = agents_cfg.get(agent_uid)
    if not a or not a.get("token"):
        return False
    old = agent_clients.pop(agent_uid, None)
    if old:
        try:
            await old.disconnect()
        except Exception:
            pass
    client = TelegramClient(f"agent_{agent_uid}", API_ID, API_HASH)
    try:
        await client.start(bot_token=a["token"])
    except Exception as e:
        print("agent bot start error:", e)
        return False

    @client.on(events.NewMessage(pattern=r"^/start$", func=lambda e: e.is_private))
    async def a_start(event):
        rows = [[Button.inline("💳 خرید اشتراک", b"a:buy")],
                [Button.inline("📊 وضعیت من", b"a:status")],
                [Button.inline("🔑 ورود به سلف", b"a:login")]]
        await event.respond("⚡ به ربات سلف خوش اومدی!\nاز اینجا اشتراک بخر و سلفتو بساز.", buttons=rows)

    @client.on(events.NewMessage(pattern=r"^/login$", func=lambda e: e.is_private))
    async def a_login(event):
        await do_login(event, bot_client=client)

    @client.on(events.NewMessage(pattern=r"^/cancel$", func=lambda e: e.is_private))
    async def a_cancel(event):
        uid = event.sender_id
        agent_pending_receipt.pop(uid, None)
        await cleanup_phone_login(uid)
        await event.respond("انصراف داده شد.")

    @client.on(events.NewMessage(pattern=r"^/logout$", func=lambda e: e.is_private))
    async def a_logout(event):
        await do_logout(event)

    @client.on(events.NewMessage(pattern=r"^/status$", func=lambda e: e.is_private))
    async def a_status(event):
        await show_status(event)

    @client.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id in pending_pass))
    async def a_password(event):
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

    @client.on(events.NewMessage(func=lambda e: e.is_private and e.sender_id in awaiting_phone_input))
    async def a_phone_input(event):
        await handle_phone_received(event, client)

    @client.on(events.CallbackQuery)
    async def a_callback(event):
        data = event.data.decode()
        cfg = agents_cfg.get(agent_uid, {})
        if data == "a:buy":
            await event.answer()
            rows = [[Button.inline(f"{p['name']} — {p['price']:,} تومان", f"a:plan:{i}".encode())]
                    for i, p in enumerate(PLANS)]
            await event.respond("💳 یکی از پلن‌ها رو انتخاب کن:", buttons=rows)
        elif data == "a:status":
            await event.answer(); await show_status(event)
        elif data == "a:login":
            await event.answer(); await do_login(event, bot_client=client)
        elif data.startswith("otp:"):
            await handle_otp_keypad(event, client)
        elif data.startswith("a:plan:"):
            await event.answer()
            i = int(data.split(":")[2])
            if i >= len(PLANS):
                return
            p = PLANS[i]
            agent_pending_receipt[event.sender_id] = {"agent": agent_uid, "plan": i}
            card = cfg.get("card_num") or "— نماینده هنوز شماره کارت نذاشته —"
            owner = cfg.get("card_owner") or "-"
            await event.respond(
                f"💳 پلن **{p['name']}**\nمبلغ: **{p['price']:,}** تومان\n\n"
                f"کارت‌به‌کارت کن به:\n`{card}`\n👤 {owner}\n\n"
                "📸 بعد از پرداخت، عکس رسید رو همین‌جا بفرست.")
        elif data.startswith("a:ok:") or data.startswith("a:no:"):
            if event.sender_id != agent_uid:
                await event.answer("فقط نماینده", alert=True)
                return
            parts = data.split(":")
            customer_uid = int(parts[2])
            if parts[1] == "ok":
                plan_i = int(parts[3])
                p = PLANS[plan_i]
                await activate(customer_uid, p["days"])
                cfg.setdefault("sales", []).append({"uid": customer_uid, "amount": p["price"], "ts": time.time()})
                save_agents()
                try:
                    await client.send_message(customer_uid, f"🎉 اشتراکت فعال شد. باقی‌مانده: {left_text(customer_uid)}")
                except Exception:
                    pass
                await event.edit(f"✅ تایید شد: `{customer_uid}`")
            else:
                try:
                    await client.send_message(customer_uid, "❌ پرداختت تایید نشد.")
                except Exception:
                    pass
                await event.edit(f"❌ رد شد: `{customer_uid}`")

    @client.on(events.NewMessage(func=lambda e: (
        e.is_private and e.sender_id in agent_pending_receipt and
        agent_pending_receipt[e.sender_id]["agent"] == agent_uid)))
    async def a_receipt(event):
        text = event.raw_text or ""
        if text.startswith("/") or not (event.photo or text):
            return
        info = agent_pending_receipt.pop(event.sender_id)
        p = PLANS[info["plan"]]
        try:
            await client.forward_messages(agent_uid, event.message)
            await client.send_message(
                agent_uid,
                f"🧾 درخواست خرید از `{event.sender_id}`\nپلن: {p['name']} — {p['price']:,} تومان",
                buttons=[[Button.inline("✅ تایید", f"a:ok:{event.sender_id}:{info['plan']}".encode()),
                          Button.inline("❌ رد", f"a:no:{event.sender_id}".encode())]])
            await event.respond("✅ رسیدت برای نماینده رفت. منتظر تاییدش باش.")
        except Exception as e:
            print("agent receipt error:", e)
            await event.respond("❌ یه مشکلی پیش اومد، دوباره امتحان کن.")

    agent_clients[agent_uid] = client
    return True


async def give_trial(event):
    uid = event.sender_id
    if TRIAL_DAYS <= 0:
        return
    if subs.get(uid, {}).get("trial"):
        await event.respond("🎁 تست رایگان رو قبلاً گرفتی. برای ادامه /buy را بزن.")
        return
    subs.setdefault(uid, {})["trial"] = True
    await activate(uid, TRIAL_DAYS)
    await event.respond("حالا دکمهٔ «🚀 ساخت سلف» رو بزن (یا /login).")


async def show_status(event):
    uid = event.sender_id
    run = "🟢 روشن" if uid in selves else "⚪ خاموش"
    await event.respond(f"📊 اشتراک: {left_text(uid)}\nسلف: {run}\n\nخرید یا تمدید: /buy")


def clock_buttons(uid):
    cfg = clock_cfg.get(uid, {})
    on, cur = cfg.get("enabled"), cfg.get("font", 1)
    rows = [[Button.inline("🔴 خاموش کردن ساعت" if on else "🟢 روشن کردن ساعت", b"ck:off" if on else b"ck:on")]]
    now, row = datetime.now(TEHRAN), []
    for n in sorted(DIGIT_FONTS):
        row.append(Button.inline(("✅ " if n == cur else "") + fmt_time(now, n), f"ck:f:{n}".encode()))
        if len(row) == 3:
            rows.append(row); row = []
    if row:
        rows.append(row)
    return rows


async def show_clock_panel(event, edit=False):
    uid = event.sender_id
    if uid not in selves:
        await event.respond("اول سلفت رو بساز: /login")
        return
    text = "⏰ **ساعت کنار اسم**\nفقط فامیلی حسابت عوض می‌شه، هر دقیقه، به وقت تهران."
    if edit:
        try:
            await event.edit(text, buttons=clock_buttons(uid))
        except Exception:
            pass
    else:
        await event.respond(text, buttons=clock_buttons(uid))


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
        await event.answer("❌ خطا", alert=True)
        return
    await show_clock_panel(event, edit=True)


# ---------------------------------------------------------------
#  ورود با شماره تلفن و کیبورد شیشه‌ای کد ورود (بدون QR Code)
# ---------------------------------------------------------------

def _keypad_view(uid):
    st = phone_login_states.get(uid) or {}
    code = st.get("code", "")
    shown = " ".join(code) if code else "—"
    rows = [
        [
            Button.inline("1️⃣ 1", b"otp:d:1"),
            Button.inline("2️⃣ 2", b"otp:d:2"),
            Button.inline("3️⃣ 3", b"otp:d:3"),
        ],
        [
            Button.inline("4️⃣ 4", b"otp:d:4"),
            Button.inline("5️⃣ 5", b"otp:d:5"),
            Button.inline("6️⃣ 6", b"otp:d:6"),
        ],
        [
            Button.inline("7️⃣ 7", b"otp:d:7"),
            Button.inline("8️⃣ 8", b"otp:d:8"),
            Button.inline("9️⃣ 9", b"otp:d:9"),
        ],
        [
            Button.inline("⌫", b"otp:back"),
            Button.inline("0️⃣ 0", b"otp:d:0"),
            Button.inline("✅", b"otp:ok"),
        ],
        [
            Button.inline("کد نیومد؟ دوباره بفرست 🔄", b"otp:resend"),
        ],
        [
            Button.inline("❌ لغو ورود", b"otp:cancel"),
        ],
    ]
    text = (
        "🔢 **کد ورود را وارد کنید**\n\n"
        "تلگرام یک کد ورود به حساب شما فرستاد. کد را با دکمه‌های زیر وارد کنید و بعد ✅ را بزنید.\n\n"
        "🔔 کد به تلگرام همین شماره (روی دستگاه دیگر) فرستاده شد — نه اینجا، نه پیامک.\n\n"
        f"**کد:** `{shown}`\n\n"
        "🔒 کد اینجا نمایش داده نمی‌شود تا تلگرام حساب شما را محدود نکند."
    )
    return text, rows


async def cleanup_phone_login(uid):
    awaiting_phone_input.pop(uid, None)
    st = phone_login_states.pop(uid, None)
    if st:
        logging_in.discard(uid)
        c = st.get("client")
        if c:
            try:
                await c.disconnect()
            except Exception:
                pass


async def do_login(event, bot_client=None):
    uid = event.sender_id
    active_bot = bot_client or bot
    if uid in selves:
        await event.respond("✅ سلف تو از قبل روشنه. `.help` را در تلگرام بزن.")
        return
    if uid in logging_in or uid in phone_login_states or uid in awaiting_phone_input:
        await event.respond("⏳ ورود در حال انجامه. برای لغو /cancel بزن.")
        return
    if not has_sub(uid):
        await event.respond("🔒 برای ساخت سلف اشتراک لازمه.\n🎁 تست رایگان یا 💳 خرید: /start یا /buy را بزن.")
        return
    if len(selves) >= MAX_USERS:
        await event.respond("😔 ظرفیت فعلاً پره. بعداً امتحان کن.")
        return

    awaiting_phone_input[uid] = active_bot
    await event.respond(
        "📱 **شماره تلفن حسابت رو با کد کشور بفرست**\n"
        "مثال: `+989123456789`\n\n"
        "انصراف: /cancel"
    )


async def handle_phone_received(event, bot_client):
    uid = event.sender_id
    raw = (event.raw_text or "").strip()
    if raw.startswith("/"):
        return

    phone = re.sub(r"[\s\-()]", "", raw)
    if not re.match(r"^\+?\d{7,15}$", phone):
        await event.respond("❌ شماره معتبر نیست. با کد کشور بفرست (مثل `+989123456789`) یا /cancel بزن.")
        return
    if not phone.startswith("+"):
        phone = "+" + phone

    awaiting_phone_input.pop(uid, None)
    logging_in.add(uid)
    wait_msg = await event.respond("⏳ در حال ارسال کد ورود به تلگرام…")
    client = TelegramClient(StringSession(), API_ID, API_HASH)
    try:
        await client.connect()
        sent = await client.send_code_request(phone)
        phone_login_states[uid] = {
            "client": client,
            "phone": phone,
            "phone_code_hash": sent.phone_code_hash,
            "code": "",
            "bot_client": bot_client,
        }
        try:
            await wait_msg.delete()
        except Exception:
            pass
        text, buttons = _keypad_view(uid)
        msg = await bot_client.send_message(event.chat_id, text, buttons=buttons)
        phone_login_states[uid]["msg_id"] = msg.id
    except FloodWaitError as e:
        logging_in.discard(uid)
        try:
            await client.disconnect()
        except Exception:
            pass
        await wait_msg.edit(f"⏳ تلگرام محدودیت زمانی (`{e.seconds}` ثانیه) گذاشته. کمی بعد دوباره /login بزن.")
    except Exception as e:
        logging_in.discard(uid)
        try:
            await client.disconnect()
        except Exception:
            pass
        print("send_code error:", e)
        await wait_msg.edit("❌ ارسال کد انجام نشد. شماره رو چک کن و دوباره /login بزن.")


async def _finish_phone_login(uid, client, bot_client, chat_id, msg_id=None):
    sessions[uid] = client.session.save()
    save_sessions()
    selves[uid] = UserSelf(client, uid)
    phone_login_states.pop(uid, None)
    logging_in.discard(uid)
    if msg_id:
        try:
            await bot_client.edit_message(chat_id, msg_id, "✅ کد تایید شد!", buttons=None)
        except Exception:
            pass
    await bot_client.send_message(chat_id, "🎉 سلفت روشن شد! در تلگرام بنویس `.help`")


async def handle_otp_keypad(event, bot_client):
    uid = event.sender_id
    st = phone_login_states.get(uid)
    if not st:
        await event.answer("نشست ورود منقضی شده. دوباره /login بزن.", alert=True)
        return

    parts = event.data.decode().split(":")
    action = parts[1]

    if action == "d":
        digit = parts[2]
        if len(st["code"]) < 8:
            st["code"] += digit
        await event.answer()
        text, buttons = _keypad_view(uid)
        try:
            await event.edit(text, buttons=buttons)
        except Exception:
            pass

    elif action == "back":
        if st["code"]:
            st["code"] = st["code"][:-1]
        await event.answer()
        text, buttons = _keypad_view(uid)
        try:
            await event.edit(text, buttons=buttons)
        except Exception:
            pass

    elif action == "resend":
        try:
            sent = await st["client"].send_code_request(st["phone"])
            st["phone_code_hash"] = sent.phone_code_hash
            st["code"] = ""
            await event.answer("🔄 کد جدید فرستاده شد.", alert=True)
            text, buttons = _keypad_view(uid)
            await event.edit(text, buttons=buttons)
        except FloodWaitError as e:
            await event.answer(f"⏳ {e.seconds} ثانیه صبر کن.", alert=True)
        except Exception as e:
            print("resend code error:", e)
            await event.answer("❌ خطا در ارسال مجدد کد.", alert=True)

    elif action == "cancel":
        await cleanup_phone_login(uid)
        await event.answer("لغو شد.")
        try:
            await event.edit("❌ ورود لغو شد.", buttons=None)
        except Exception:
            pass

    elif action == "ok":
        code = st["code"].strip()
        if not code:
            await event.answer("اول کد را با دکمه‌ها وارد کن.", alert=True)
            return
        await event.answer("⏳ در حال بررسی کد…")
        client = st["client"]
        msg_id = st.get("msg_id")
        try:
            await client.sign_in(phone=st["phone"], code=code, phone_code_hash=st["phone_code_hash"])
            await _finish_phone_login(uid, client, bot_client, event.chat_id, msg_id)
        except SessionPasswordNeededError:
            phone_login_states.pop(uid, None)
            try:
                await event.edit("🔑 رمز دومرحله‌ای حسابت رو بفرست. بعد از دریافت، پیامت پاک می‌شه.", buttons=None)
            except Exception:
                pass
            fut = asyncio.get_event_loop().create_future()
            pending_pass[uid] = fut
            try:
                pw = await asyncio.wait_for(fut, 120)
                await client.sign_in(password=pw)
                await _finish_phone_login(uid, client, bot_client, event.chat_id, None)
            except asyncio.TimeoutError:
                logging_in.discard(uid)
                try:
                    await client.disconnect()
                except Exception:
                    pass
                await bot_client.send_message(event.chat_id, "⌛ زمان تموم شد. دوباره /login بزن.")
            except Exception as e:
                logging_in.discard(uid)
                try:
                    await client.disconnect()
                except Exception:
                    pass
                print("2fa login error:", e)
                await bot_client.send_message(event.chat_id, "❌ رمز دومرحله‌ای اشتباه بود. دوباره /login بزن.")
            finally:
                pending_pass.pop(uid, None)
        except Exception as e:
            st["code"] = ""
            print("sign_in code error:", e)
            await event.answer("❌ کد اشتباه یا منقضی شده.", alert=True)
            text, buttons = _keypad_view(uid)
            try:
                await event.edit(text, buttons=buttons)
            except Exception:
                pass


async def do_logout(event):
    uid = event.sender_id
    await cleanup_phone_login(uid)
    s = selves.pop(uid, None)
    if not s:
        if uid in sessions:
            try:
                c = TelegramClient(StringSession(sessions[uid]), API_ID, API_HASH)
                await c.connect()
                await c.log_out()
            except Exception as e:
                print("logout error:", e)
            sessions.pop(uid, None); save_sessions()
            auto_cfg.pop(uid, None); save_auto()
            clock_cfg.pop(uid, None); save_clock()
            await event.respond("🗑 سلف تو کامل حذف شد.")
            return
        await event.respond("سلفی برات روشن نیست.")
        return
    try:
        if s.clock_cfg.get("enabled"):
            await s.c(functions.account.UpdateProfileRequest(last_name=s.clock_cfg.get("base", "")))
        await s.c.log_out()
    except Exception as e:
        print("logout error:", e)
    await s.stop()
    sessions.pop(uid, None); save_sessions()
    auto_cfg.pop(uid, None); save_auto()
    clock_cfg.pop(uid, None); save_clock()
    await event.respond("🗑 سلف تو کامل حذف شد.")


async def expiry_watcher():
    while True:
        await asyncio.sleep(600)
        now = time.time()
        for uid in list(selves):
            if uid == ADMIN_ID:
                continue
            s = subs.get(uid, {})
            exp = s.get("expires", 0)
            try:
                if exp <= now:
                    await selves.pop(uid).stop()
                    await bot.send_message(uid, "⌛ اشتراکت تموم شد و سلف خاموش شد.\nتمدید: /buy")
                elif exp - now < 86400 and not s.get("warned"):
                    s["warned"] = True
                    save_subs()
                    await bot.send_message(uid, "⏰ کمتر از ۱ روز تا پایان اشتراکت مونده. تمدید: /buy")
            except Exception as e:
                print("watcher error:", e)

        for uid, a in list(agents_cfg.items()):
            if not a.get("enabled"):
                continue
            exp = a.get("expires", 0)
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
                    await bot.send_message(uid, "⌛ نمایندگیت تموم شد و ربات نمایندگیت خاموش شد.\nتمدید رو از ادمین بخواه.")
                elif exp - now < 86400 and not a.get("warned"):
                    a["warned"] = True
                    save_agents()
                    await bot.send_message(uid, "⏰ کمتر از ۱ روز تا پایان نمایندگیت مونده.")
            except Exception as e:
                print("agent watcher error:", e)


# ---------------------------------------------------------------
#  مینی‌اپ — یک API کوچک HTTP که miniapp.html ازش می‌خونه
#  (احراز هویت واقعی initData تلگرام در مرحلهٔ بعد اضافه می‌شه؛
#   فعلاً فقط برای اتصال محلی/تست است و نباید به‌تنهایی عمومی منتشر بشه)
# ---------------------------------------------------------------

async def api_status(request):
    try:
        uid = int(request.query.get("uid", "0"))
    except ValueError:
        return web.json_response({"error": "bad uid"}, status=400)
    s = selves.get(uid)
    if not s:
        return web.json_response({"logged_in": False, "sub_left": left_text(uid) if uid in subs else None})
    data = await s.status_dict()
    data["logged_in"] = True
    data["sub_left"] = left_text(uid)
    return web.json_response(data)


async def api_toggle_clock(request):
    body = await request.json()
    uid = int(body.get("uid", 0))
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
    uid = int(body.get("uid", 0))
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


# ---------------------------------------------------------------
#  API مخصوص برنامهٔ اندروید — ورود با «کلید»، نه با آیدی خام
# ---------------------------------------------------------------

async def api_app_login(request):
    body = await request.json()
    key = (body.get("key") or "").strip()
    if not key:
        return web.json_response({"error": "invalid"}, status=404)
    uid, err = app_lookup(key)
    if err == "invalid":
        return web.json_response({"error": "invalid"}, status=404)
    if err == "expired":
        return web.json_response({"error": "expired"}, status=403)
    s = selves.get(uid)
    data = await s.status_dict() if s else {}
    data["logged_in"] = uid in selves
    data["sub_left"] = left_text(uid)
    return web.json_response(data)


async def api_app_action(request):
    body = await request.json()
    key = (body.get("key") or "").strip()
    uid, err = app_lookup(key)
    if err == "invalid":
        return web.json_response({"error": "invalid"}, status=404)
    if err == "expired":
        return web.json_response({"error": "expired"}, status=403)
    s = selves.get(uid)
    if not s:
        return web.json_response({"error": "no_self"}, status=404)
    action = body.get("action")
    if action == "clock":
        if body.get("enabled"):
            await s.clock_enable()
            if "font" in body:
                await s.set_font(int(body["font"]))
        else:
            await s.clock_disable()
    elif action == "afk":
        if body.get("enabled"):
            s.afk = body.get("text") or "الان آنلاین نیستم"
            s.afk_since = time.time()
            s.replied = set()
        else:
            s.afk = None
    else:
        return web.json_response({"error": "unknown_action"}, status=400)
    return web.json_response({"ok": True})


@web.middleware
async def cors_middleware(request, handler):
    # مینی‌اپ معمولاً رو یه دامنهٔ دیگه (مثل GitHub Pages) هاست می‌شه، نه رو همین سرور؛
    # بدون این هدرها مرورگر درخواست‌های fetch رو مسدود می‌کنه و صفحه هیچ‌وقت لود نمی‌شه.
    if request.method == "OPTIONS":
        resp = web.Response()
    else:
        try:
            resp = await handler(request)
        except web.HTTPException as e:
            resp = e
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


async def api_game_play(request):
    body = await request.json()
    uid = int(body.get("uid", 0))
    game = body.get("game", "dice")
    name = (body.get("name") or str(uid))[:32]
    if game == "flip":
        val, win = random.choice(["شیر", "خط"]), random.random() < 0.5
    elif game == "roll":
        val = random.randint(1, 100)
        win = val >= 80
    else:
        val = random.randint(1, 6)
        win = val >= 5
    entry = leaderboard.setdefault(uid, {"name": name, "wins": 0, "plays": 0})
    entry["name"] = name
    entry["plays"] += 1
    if win:
        entry["wins"] += 1
    save_leaderboard()
    return web.json_response({"result": val, "win": win, "wins": entry["wins"], "plays": entry["plays"]})


async def api_leaderboard(request):
    top = sorted(
        ({"name": v["name"], "wins": v["wins"], "plays": v["plays"]} for v in leaderboard.values()),
        key=lambda x: (-x["wins"], x["plays"]))[:10]
    return web.json_response({"top": top})


async def serve_miniapp(request):
    if not os.path.exists(MINIAPP_PATH):
        return web.Response(text="miniapp.html پیدا نشد؛ باید کنار voltnet.py باشه.", status=404)
    return web.FileResponse(MINIAPP_PATH)


async def start_http_server():
    if web is None:
        print("⚠️ aiohttp نصب نیست؛ API مینی‌اپ غیرفعاله (pip install aiohttp)")
        return
    app = web.Application(middlewares=[cors_middleware])
    app.router.add_get("/", serve_miniapp)
    app.router.add_get("/app", serve_miniapp)
    app.router.add_get("/api/status", api_status)
    app.router.add_post("/api/clock", api_toggle_clock)
    app.router.add_post("/api/afk", api_toggle_afk)
    app.router.add_post("/api/app/login", api_app_login)
    app.router.add_post("/api/app/action", api_app_action)
    app.router.add_post("/api/game", api_game_play)
    app.router.add_get("/api/leaderboard", api_leaderboard)
    app.router.add_route("OPTIONS", "/{tail:.*}", lambda r: web.Response())
    app.router.add_get("/health", lambda r: web.Response(text="ok"))
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", HTTP_PORT)
    await site.start()
    print(f"✅ API مینی‌اپ روی پورت {HTTP_PORT} بالا اومد")


# ---------------------------------------------------------------

async def main():
    sessions.update(_load(SESSIONS_FILE))
    subs.update(_load(SUBS_FILE))
    auto_cfg.update(_load(AUTO_FILE))
    clock_cfg.update(_load(CLOCK_FILE))
    extra_cfg.update(_load(EXTRA_FILE))
    agents_cfg.update(_load(AGENTS_FILE))
    leaderboard.update(_load(LEADER_FILE))
    appkeys.update(load_appkeys())

    await bot.start(bot_token=BOT_TOKEN)
    await load_all()
    await start_http_server()
    bot.loop.create_task(expiry_watcher())
    for uid, a in list(agents_cfg.items()):
        if a.get("enabled") and a.get("token") and is_active_agent(uid):
            try:
                await start_agent_bot(uid)
            except Exception as e:
                print("agent bot restart error:", uid, e)
    print("✅ VoltNet Self روشن شد. در تلگرام به ربات خودت /start بزن.")
    await bot.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(main())
