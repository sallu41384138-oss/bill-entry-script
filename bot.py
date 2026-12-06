import os
from dotenv import load_dotenv
import requests
import telebot
from telebot import types
from threading import Thread
from flask import Flask

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEB_APP_URL = os.getenv("WEB_APP_URL")

if not BOT_TOKEN or not WEB_APP_URL:
    raise RuntimeError(".env file-e BOT_TOKEN ebong WEB_APP_URL set korun.")

# ================= RENDER PORT FIX =================
app = Flask('')

@app.route('/')
def home():
    return "Bot is running!"

def run():
    # Render এর জন্য ডিফল্ট পোর্ট ১০০০০ বা ৮০৮০
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

def keep_alive():
    t = Thread(target=run)
    t.start()
# ===================================================

MONTHS = ["jan", "feb", "mar", "apr", "may", "jun",
          "jul", "aug", "sep", "oct", "nov", "dec"]

MONTH_BN = {
    "jan": "জানুয়ারি", "feb": "ফেব্রুয়ারি", "mar": "মার্চ",
    "apr": "এপ্রিল", "may": "মে", "jun": "জুন",
    "jul": "জুলাই", "aug": "আগস্ট", "sep": "সেপ্টেম্বর",
    "oct": "অক্টোবর", "nov": "নভেম্বর", "dec": "ডিসেম্বর",
}

MONTH_ALIASES = {
    "jan": "jan", "ian": "jan", "january": "jan",
    "feb": "feb", "february": "feb",
    "mar": "mar", "march": "mar",
    "apr": "apr", "app": "apr", "april": "apr",
    "may": "may",
    "jun": "jun", "iun": "jun", "june": "jun",
    "jul": "jul", "july": "jul",
    "aug": "aug", "august": "aug",
    "sep": "sep", "sap": "sep", "september": "sep",
    "oct": "oct", "october": "oct",
    "nov": "nov", "november": "nov",
    "dec": "dec", "december": "dec",
}

FIELD_BN = {"name": "নাম", "mob": "মোবাইল", "address": "ঠিকানা"}

MONTH_BADGE = {
    "jan": "🟦", "feb": "🟪", "mar": "🟩", "apr": "🟨",
    "may": "🟧", "jun": "🟥", "jul": "🟦", "aug": "🟪",
    "sep": "🟩", "oct": "🟨", "nov": "🟧", "dec": "🟥",
}

FIELD_BADGE = {"name": "🪪", "mob": "📱", "address": "🏠"}

MAIN_BTN_FIND   = "🔍 ইউজার খুঁজুন"
MAIN_BTN_BILL   = "💵 সিঙ্গেল বিল"
MAIN_BTN_MBILL  = "📋 মাল্টি বিল"
MAIN_BTN_EDIT   = "✏️ তথ্য/বিল এডিট"
MAIN_BTN_REPORT = "📊 রিপোর্ট"
MAIN_BTN_CANCEL = "❌ বাতিল"

bot = telebot.TeleBot(BOT_TOKEN)
user_state = {}


# ---------------- helpers ----------------
def post_sheet(payload):
    r = requests.post(WEB_APP_URL, json=payload, timeout=25)
    r.raise_for_status()
    try:
        return r.json()
    except ValueError:
        return {"ok": False, "msg": "সার্ভার থেকে ভুল রেসপন্স এসেছে।"}

def normalize_month(token):
    return MONTH_ALIASES.get((token or "").strip().lower())

def is_amount(token):
    cleaned = (token or "").replace(",", "").strip()
    try:
        float(cleaned)
        return True
    except ValueError:
        return False

def cell(val):
    if val is None or str(val).strip() == "":
        return "❌"
    return str(val)


# ---------------- reply keyboard ----------------
def main_reply_keyboard():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(MAIN_BTN_FIND, MAIN_BTN_BILL, MAIN_BTN_MBILL, MAIN_BTN_EDIT)
    kb.add(MAIN_BTN_REPORT, MAIN_BTN_CANCEL)
    return kb


# ---------------- inline: main menu ----------------
def main_menu_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🔍  ইউজার খুঁজুন", callback_data="menu_find"),
        types.InlineKeyboardButton("💵  সিঙ্গেল বিল", callback_data="menu_bill"),
        types.InlineKeyboardButton("📋  মাল্টি বিল", callback_data="menu_mbill"),
        types.InlineKeyboardButton("✏️  তথ্য/বিল এডিট", callback_data="menu_edit"),
    )
    kb.add(types.InlineKeyboardButton("📊  রিপোর্ট", callback_data="menu_report"))
    return kb


# ---------------- inline: profile edit panel ----------------
def profile_panel_keyboard(uid, data):
    months = data.get("months", {}) or {}
    kb = types.InlineKeyboardMarkup(row_width=2)

    kb.add(
        types.InlineKeyboardButton(f"{FIELD_BADGE['name']} নাম: {data.get('name','-')}   ✏️", callback_data=f"pfield:{uid}:name"),
        types.InlineKeyboardButton(f"{FIELD_BADGE['mob']} মোবাইল: {data.get('mob','-')}   ✏️", callback_data=f"pfield:{uid}:mob"),
        types.InlineKeyboardButton(f"{FIELD_BADGE['address']} ঠিকানা: {data.get('address','-')}   ✏️", callback_data=f"pfield:{uid}:address"),
    )

    for i in range(0, 12, 2):
        row = []
        for m in MONTHS[i:i+2]:
            val = cell(months.get(m, ""))
            status = "✅" if val != "❌" else "❌"
            row.append(types.InlineKeyboardButton(
                f"{MONTH_BADGE[m]} {MONTH_BN[m]} ({m.upper()})\n{status} {val}   ✏️",
                callback_data=f"medit:{uid}:{m}"
            ))
        kb.add(*row)

    kb.add(
        types.InlineKeyboardButton("🔄  রিফ্রেশ", callback_data=f"prefresh:{uid}"),
        types.InlineKeyboardButton("⬅️  মূল মেনু", callback_data="back_menu"),
    )
    return kb


def profile_panel_text(uid, data):
    months = data.get("months", {}) or {}
    filled = sum(1 for m in MONTHS if str(months.get(m, "")).strip() != "")
    total = 0
    for m in MONTHS:
        try:
            v = str(months.get(m, "")).replace(",", "").strip()
            if v != "":
                total += float(v)
        except ValueError:
            pass
    return (
        f"🪪 **প্রোফাইল — আইডি {uid}**\n"
        f"👤 নাম: {data.get('name','-')}\n"
        f"📱 মোবাইল: {data.get('mob','-')}\n"
        f"🏠 ঠিকানা: {data.get('address','-')}\n"
        f"──────────────\n"
        f"📅 বিল এন্ট্রি: **{filled}/12** মাস পূরণ\n"
        f"💵 মোট: **{total:g}**\n"
        f"──────────────\n"
        f"যেকোনো ফিল্ডের ✏️ চেপে সরাসরি এডিট করুন।"
    )


# ---------------- inline: month pick ----------------
def month_keyboard(prefix):
    kb = types.InlineKeyboardMarkup(row_width=3)
    btns = [
        types.InlineKeyboardButton(f"{MONTH_BADGE[m]} {MONTH_BN[m]}\n({m.upper()})", callback_data=f"{prefix}:{m}")
        for m in MONTHS
    ]
    kb.add(*btns)
    kb.add(types.InlineKeyboardButton("⬅️  মূল মেনু", callback_data="back_menu"))
    return kb


def multi_month_keyboard(selected_months):
    kb = types.InlineKeyboardMarkup(row_width=3)
    btns = []
    for m in MONTHS:
        mark = "✅" if m in selected_months else "▫️"
        btns.append(types.InlineKeyboardButton(f"{mark}{MONTH_BADGE[m]} {MONTH_BN[m]}", callback_data=f"mtoggle:{m}"))
    kb.add(*btns)
    kb.add(types.InlineKeyboardButton("✔️  সিলেক্টেড মাস দিয়ে এগিয়ে যান", callback_data="mdone"))
    kb.add(types.InlineKeyboardButton("📝  লাইনেই মাস লিখব (Skip)", callback_data="mskip"))
    kb.add(
        types.InlineKeyboardButton("🔄  রিসেট", callback_data="mreset"),
        types.InlineKeyboardButton("⬅️  মূল মেনু", callback_data="back_menu"),
    )
    return kb


def edit_field_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🪪  নাম", callback_data="efield:name"),
        types.InlineKeyboardButton("📱  মোবাইল", callback_data="efield:mob"),
        types.InlineKeyboardButton("🏠  ঠিকানা", callback_data="efield:address"),
        types.InlineKeyboardButton("🗓️  মাসের বিল", callback_data="efield:month"),
    )
    kb.add(types.InlineKeyboardButton("⬅️  মূল মেনু", callback_data="back_menu"))
    return kb


def report_keyboard():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🔄  আরেকজনের রিপোর্ট", callback_data="menu_report"),
        types.InlineKeyboardButton("⬅️  মূল মেনু", callback_data="back_menu"),
    )
    return kb


# ---------------- commands ----------------
@bot.message_handler(commands=["start", "menu"])
def cmd_start(message):
    user_state.pop(message.chat.id, None)
    bot.send_message(
        message.chat.id,
        "📊 **নেট বিল বট**\nনিচের বাটন থেকে কাজ বেছে নিন — `/start` লেখার দরকার নেই।",
        reply_markup=main_reply_keyboard(),
        parse_mode="Markdown",
    )

@bot.message_handler(commands=["cancel"])
def cmd_cancel(message):
    user_state.pop(message.chat.id, None)
    bot.send_message(message.chat.id, "❌ বাতিল হয়েছে।", reply_markup=main_reply_keyboard())


# ---------------- callback ----------------
@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    chat_id = call.message.chat.id
    data = call.data
    bot.answer_callback_query(call.id)

    if data == "back_menu":
        user_state.pop(chat_id, None)
        bot.edit_message_text("📊 **নেট বিল মেনু** — যা করতে চান নিচের বাটনে চাপুন:", chat_id, call.message.message_id, reply_markup=main_menu_keyboard(), parse_mode="Markdown")
        return

    if data == "menu_find":
        user_state[chat_id] = {"step": "find_id"}
        bot.send_message(chat_id, "🔍 ইউজার আইডি লিখুন (যেমন: `28001`):", parse_mode="Markdown")
        return

    if data == "menu_bill":
        user_state[chat_id] = {"step": "bill_month"}
        bot.edit_message_text("💵 কোন মাসের সিঙ্গেল বিল দেবেন?", chat_id, call.message.message_id, reply_markup=month_keyboard("bmonth"))
        return

    if data.startswith("bmonth:"):
        month = data.split(":", 1)[1]
        user_state[chat_id] = {"step": "bill_id_amt", "month": month}
        bot.send_message(chat_id, f"💵 মাস: **{MONTH_BN[month]} ({month.upper()})**\nআইডি এবং টাকা লিখুন (যেমন: `28001 500`):", parse_mode="Markdown")
        return

    if data == "menu_mbill":
        user_state[chat_id] = {"step": "mbill_months", "months": []}
        bot.edit_message_text("📋 মাস সিলেক্ট করুন অথবা সরাসরি **লাইনেই মাস লিখে** এগিয়ে যান:", chat_id, call.message.message_id, reply_markup=multi_month_keyboard([]), parse_mode="Markdown")
        return

    if data.startswith("mtoggle:"):
        m = data.split(":", 1)[1]
        st = user_state.get(chat_id) or {"step": "mbill_months", "months": []}
        user_state[chat_id] = st
        selected = st.setdefault("months", [])
        if m in selected:
            selected.remove(m)
        else:
            selected.append(m)
        chosen = ", ".join(f"{MONTH_BN[x]} ({x.upper()})" for x in selected) if selected else "কোনো মাস সিলেক্ট করা হয়নি"
        bot.edit_message_text(f"📋 সিলেক্টেড মাস: **{chosen}**\nআরও সিলেক্ট করুন বা এগিয়ে যান:", chat_id, call.message.message_id, reply_markup=multi_month_keyboard(selected), parse_mode="Markdown")
        return

    if data == "mreset":
        user_state[chat_id] = {"step": "mbill_months", "months": []}
        bot.edit_message_text("📋 সিলেকশন রিসেট হয়েছে। মাস সিলেক্ট করুন বা লাইনেই মাস লিখুন:", chat_id, call.message.message_id, reply_markup=multi_month_keyboard([]), parse_mode="Markdown")
        return

    if data == "mskip":
        user_state[chat_id] = {"step": "mbill_list", "months": []}
        bot.send_message(chat_id, "📋 প্রতি লাইনে **আইডি, টাকা এবং মাস** লিখুন:\n`28353 500 feb`\n`28354 800 jan`", parse_mode="Markdown")
        return

    if data == "mdone":
        st = user_state.get(chat_id) or {}
        selected = st.get("months", [])
        if not selected:
            bot.answer_callback_query(call.id, "⚠️ মাস সিলেক্ট করুন অথবা 'লাইনেই মাস লিখব (Skip)' চাপুন!", show_alert=True)
            return
        st["step"] = "mbill_list"
        chosen = ", ".join(f"{MONTH_BN[x]} ({x.upper()})" for x in selected)
        bot.send_message(chat_id, f"📋 মাস: **{chosen}**\nপ্রতি লাইনে লিখুন:\n• `28353 500 feb`\n• `28353 500` (সিলেক্টেড মাসে বসবে)", parse_mode="Markdown")
        return

    if data == "menu_edit":
        user_state[chat_id] = {"step": "edit_id"}
        bot.send_message(chat_id, "✏️ আইডি লিখুন (যেমন: `28001`):", parse_mode="Markdown")
        return

    if data.startswith("efield:"):
        field = data.split(":", 1)[1]
        st = user_state.get(chat_id) or {}
        if "id" not in st:
            bot.send_message(chat_id, "⚠️ আগে আইডি দিন।"); return
        st["field"] = field
        if field == "month":
            st["step"] = "edit_month_pick"
            bot.edit_message_text(f"✏️ আইডি **{st['id']}** — কোন মাসের বিল?", chat_id, call.message.message_id, reply_markup=month_keyboard("emonth"), parse_mode="Markdown")
        else:
            st["step"] = "edit_value"
            bot.send_message(chat_id, f"✏️ আইডি **{st['id']}** এর নতুন **{FIELD_BN.get(field,field)}** লিখুন:", parse_mode="Markdown")
        return

    if data.startswith("emonth:"):
        month = data.split(":", 1)[1]
        st = user_state.get(chat_id) or {}
        if "id" not in st:
            bot.send_message(chat_id, "⚠️ আগে আইডি দিন।"); return
        st["field"] = month
        st["step"] = "edit_value"
        bot.send_message(chat_id, f"✏️ আইডি **{st['id']}** এর **{MONTH_BN[month]} ({month.upper()})** বিলের নতুন টাকা লিখুন:", parse_mode="Markdown")
        return

    if data == "menu_report":
        user_state[chat_id] = {"step": "report_id"}
        bot.send_message(chat_id, "📊 যে ইউজারের রিপোর্ট দেখবেন তার আইডি লিখুন (যেমন: `28001`):", parse_mode="Markdown")
        return

    if data.startswith("medit:"):
        _, uid, m = data.split(":", 2)
        user_state[chat_id] = {"step": "panel_set_value", "uid": uid, "field": m, "kind": "month"}
        bot.send_message(chat_id, f"✏️ আইডি **{uid}** — **{MONTH_BN[m]} ({m.upper()})** এর নতুন টাকা লিখুন (খালি করতে `0` বা `-`):", parse_mode="Markdown")
        return

    if data.startswith("pfield:"):
        _, uid, field = data.split(":", 2)
        user_state[chat_id] = {"step": "panel_set_value", "uid": uid, "field": field, "kind": "field"}
        bot.send_message(chat_id, f"✏️ আইডি **{uid}** এর নতুন **{FIELD_BN.get(field, field)}** লিখুন:", parse_mode="Markdown")
        return

    if data.startswith("prefresh:"):
        uid = data.split(":", 1)[1]
        res = post_sheet({"action": "report", "id": uid})
        if not res.get("ok"):
            bot.answer_callback_query(call.id, f"❌ {res.get('msg')}", show_alert=True)
            return
        bot.edit_message_text(profile_panel_text(uid, res), chat_id, call.message.message_id, reply_markup=profile_panel_keyboard(uid, res), parse_mode="Markdown")
        return


# ---------------- multi-bill line parser ----------------
def parse_mbill_line(line, selected_months):
    tokens = line.split()
    if len(tokens) < 2:
        return []
    uid = tokens[0]
    rest = tokens[1:]
    has_explicit_month = any(normalize_month(t) is not None for t in rest)

    entries = []
    if has_explicit_month:
        current_amt = None
        for t in rest:
            m = normalize_month(t)
            if m:
                if current_amt is not None:
                    entries.append({"id": uid, "month": m, "amount": current_amt})
                    current_amt = None
            elif is_amount(t):
                current_amt = t.replace(",", "").strip()
    else:
        if not selected_months:
            return []
        amts = [t.replace(",", "").strip() for t in rest if is_amount(t)]
        if not amts:
            return []
        if len(amts) == 1:
            for m in selected_months:
                entries.append({"id": uid, "month": m, "amount": amts[0]})
        else:
            for idx, m in enumerate(selected_months):
                if idx < len(amts):
                    entries.append({"id": uid, "month": m, "amount": amts[idx]})
    return entries


# ---------------- text handler ----------------
@bot.message_handler(func=lambda m: True)
def on_text(message):
    chat_id = message.chat.id
    text = (message.text or "").strip()

    if text in (MAIN_BTN_FIND, MAIN_BTN_BILL, MAIN_BTN_MBILL, MAIN_BTN_EDIT, MAIN_BTN_REPORT, MAIN_BTN_CANCEL):
        user_state.pop(chat_id, None)
        if text == MAIN_BTN_CANCEL:
            bot.send_message(chat_id, "❌ বাতিল হয়েছে।", reply_markup=main_reply_keyboard()); return
        if text == MAIN_BTN_FIND:
            user_state[chat_id] = {"step": "find_id"}
            bot.send_message(chat_id, "🔍 ইউজার আইডি লিখুন (যেমন: `28001`):", parse_mode="Markdown"); return
        if text == MAIN_BTN_BILL:
            user_state[chat_id] = {"step": "bill_month"}
            bot.send_message(chat_id, "💵 কোন মাসের সিঙ্গেল বিল দেবেন?", reply_markup=month_keyboard("bmonth")); return
        if text == MAIN_BTN_MBILL:
            user_state[chat_id] = {"step": "mbill_months", "months": []}
            bot.send_message(chat_id, "📋 মাস সিলেক্ট করুন অথবা সরাসরি **লাইনেই মাস লিখে** এগিয়ে যান:", reply_markup=multi_month_keyboard([]), parse_mode="Markdown"); return
        if text == MAIN_BTN_EDIT:
            user_state[chat_id] = {"step": "edit_id"}
            bot.send_message(chat_id, "✏️ আইডি লিখুন (যেমন: `28001`):", parse_mode="Markdown"); return
        if text == MAIN_BTN_REPORT:
            user_state[chat_id] = {"step": "report_id"}
            bot.send_message(chat_id, "📊 যে ইউজারের রিপোর্ট দেখবেন তার আইডি লিখুন:", parse_mode="Markdown"); return

    st = user_state.get(chat_id)
    if not st:
        bot.send_message(chat_id, "নিচের বাটন থেকে কাজ বেছে নিন 👇", reply_markup=main_reply_keyboard())
        return

    step = st.get("step")

    try:
        if step == "find_id":
            parts = text.split()
            uid = parts[0]
            res = post_sheet({"action": "report", "id": uid})
            user_state.pop(chat_id, None)
            if not res.get("ok"):
                bot.send_message(chat_id, f"❌ {res.get('msg')}", reply_markup=main_reply_keyboard()); return
            bot.send_message(chat_id, profile_panel_text(uid, res), reply_markup=profile_panel_keyboard(uid, res), parse_mode="Markdown")
            return

        if step == "panel_set_value":
            uid = st["uid"]; field = st["field"]; kind = st["kind"]
            val = text
            if kind == "month" and val in ("-", ""):
                val = "0"
            res = post_sheet({"action": "edit", "id": uid, "field": field, "value": val})
            if not res.get("ok"):
                bot.send_message(chat_id, f"❌ {res.get('msg')}", reply_markup=main_reply_keyboard()); return
            res2 = post_sheet({"action": "report", "id": uid})
            user_state.pop(chat_id, None)
            if not res2.get("ok"):
                bot.send_message(chat_id, "✅ সেভ হয়েছে, তবে রিফ্রেশ ব্যর্থ।", reply_markup=main_reply_keyboard()); return
            bot.send_message(chat_id, profile_panel_text(uid, res2), reply_markup=profile_panel_keyboard(uid, res2), parse_mode="Markdown")
            return

        if step == "bill_id_amt":
            parts = text.split()
            if len(parts) < 2:
                bot.send_message(chat_id, "⚠️ আইডি এবং টাকা দিন। যেমন: `28001 500`", parse_mode="Markdown"); return
            uid = parts[0]; month = st["month"]; amt = None
            for t in parts[1:]:
                m_over = normalize_month(t)
                if m_over:
                    month = m_over
                elif is_amount(t) and amt is None:
                    amt = t.replace(",", "").strip()
            if amt is None:
                amt = parts[1].strip()
            res = post_sheet({"action": "bill", "id": uid, "month": month, "amount": amt})
            user_state.pop(chat_id, None)
            if res.get("ok"):
                bot.send_message(chat_id, f"✅ [নেট বিল] {uid} | {MONTH_BN[month]} -> {amt}", reply_markup=main_reply_keyboard())
            else:
                bot.send_message(chat_id, f"❌ {res.get('msg')}", reply_markup=main_reply_keyboard())
            return

        if step == "mbill_list":
            selected_months = st.get("months", [])
            lines = [x.strip() for x in text.splitlines() if x.strip()]
            items = []
            for line in lines:
                items.extend(parse_mbill_line(line, selected_months))
            if not items:
                bot.send_message(chat_id, "⚠️ সঠিক ফরম্যাটে দিন:\n`28353 500 feb`\n`28353 500`", parse_mode="Markdown"); return
            res = post_sheet({"action": "multi_bill", "items": items})
            user_state.pop(chat_id, None)
            if not res.get("ok"):
                bot.send_message(chat_id, f"❌ {res.get('msg')}", reply_markup=main_reply_keyboard()); return
            done = sum(1 for x in res.get("results", []) if x.get("ok"))
            failed = [f"{x['id']} ({x.get('reason')})" for x in res.get("results", []) if not x.get("ok")]
            used_months = sorted({x["month"] for x in items})
            chosen = ", ".join(MONTH_BN.get(x, x.upper()) for x in used_months)
            reply = f"✅ [নেট বিল] {done}/{len(items)} এন্ট্রি আপডেট হয়েছে ({chosen})।"
            if failed:
                reply += "\n❌ ব্যর্থ:\n" + "\n".join(failed)
            bot.send_message(chat_id, reply, reply_markup=main_reply_keyboard())
            return

        if step == "edit_id":
            uid = text.split()[0]
            res = post_sheet({"action": "report", "id": uid})
            user_state.pop(chat_id, None)
            if not res.get("ok"):
                bot.send_message(chat_id, f"❌ {res.get('msg')}", reply_markup=main_reply_keyboard()); return
            bot.send_message(chat_id, profile_panel_text(uid, res), reply_markup=profile_panel_keyboard(uid, res), parse_mode="Markdown")
            return

        if step == "edit_value":
            uid = st["id"]; field = st["field"]; val = text.strip('"')
            res = post_sheet({"action": "edit", "id": uid, "field": field, "value": val})
            user_state.pop(chat_id, None)
            f_label = FIELD_BN.get(field, MONTH_BN.get(field, field))
            if res.get("ok"):
                bot.send_message(chat_id, f"✅ {uid} [{f_label}] -> {val}", reply_markup=main_reply_keyboard())
            else:
                bot.send_message(chat_id, f"❌ {res.get('msg')}", reply_markup=main_reply_keyboard())
            return

        if step == "report_id":
            uid = text.split()[0]
            res = post_sheet({"action": "report", "id": uid})
            user_state.pop(chat_id, None)
            if not res.get("ok"):
                bot.send_message(chat_id, f"❌ {res.get('msg')}", reply_markup=main_reply_keyboard()); return
            months = res.get("months", {})
            total = 0
            lines = []
            for m in MONTHS:
                val = months.get(m, "")
                show = val if str(val).strip() != "" else "❌ বকেয়া"
                lines.append(f"{MONTH_BADGE[m]} {MONTH_BN[m]} ({m.upper()}): {show}")
                try:
                    total += float(str(val).replace(",", "")) if str(val).strip() != "" else 0
                except ValueError:
                    pass
            report_msg = (
                f"📊 **রিপোর্ট — আইডি {res.get('id', uid)}**\n"
                f"👤 নাম: {res.get('name', '-')}\n"
                f"📱 মোবাইল: {res.get('mob', '-')}\n"
                f"🏠 ঠিকানা: {res.get('address', '-')}\n"
                f"──────────────\n"
                + "\n".join(lines)
                + f"\n──────────────\n💵 **মোট: {total:g}**"
            )
            bot.send_message(chat_id, report_msg, reply_markup=report_keyboard(), parse_mode="Markdown")
            return

    except Exception as e:
        user_state.pop(chat_id, None)
        bot.send_message(chat_id, f"❌ সমস্যা হয়েছে: {e}", reply_markup=main_reply_keyboard())


# ================= START BOT =================
print("Bot running...")
keep_alive() # Render এর জন্য সার্ভার চালু
bot.infinity_polling()
