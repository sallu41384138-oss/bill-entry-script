import os
from dotenv import load_dotenv
import requests
import telebot
from telebot import types

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEB_APP_URL = os.getenv("WEB_APP_URL")

if not BOT_TOKEN or not WEB_APP_URL:
  raise RuntimeError(".env ফাইলে BOT_TOKEN এবং WEB_APP_URL সেট করুন।")

MONTHS = [
    "jan",
    "feb",
    "mar",
    "apr",
    "may",
    "jun",
    "jul",
    "aug",
    "sep",
    "oct",
    "nov",
    "dec",
]

MONTH_BN = {
    "jan": "জানুয়ারি",
    "feb": "ফেব্রুয়ারি",
    "mar": "মার্চ",
    "apr": "এপ্রিল",
    "may": "মে",
    "jun": "জুন",
    "jul": "জুলাই",
    "aug": "আগস্ট",
    "sep": "সেপ্টেম্বর",
    "oct": "অক্টোবর",
    "nov": "নভেম্বর",
    "dec": "ডিসেম্বর",
}

MONTH_ALIASES = {
    "jan": "jan",
    "ian": "jan",
    "feb": "feb",
    "mar": "mar",
    "apr": "apr",
    "app": "apr",
    "may": "may",
    "jun": "jun",
    "iun": "jun",
    "jul": "jul",
    "aug": "aug",
    "sep": "sep",
    "sap": "sep",
    "oct": "oct",
    "nov": "nov",
    "dec": "dec",
}

FIELD_BN = {
    "name": "নাম",
    "mob": "মোবাইল",
    "address": "ঠিকানা",
}

bot = telebot.TeleBot(BOT_TOKEN)
user_state = {}


def post_sheet(payload):
  r = requests.post(WEB_APP_URL, json=payload, timeout=25)
  r.raise_for_status()
  return r.json()


def main_menu_keyboard():
  kb = types.InlineKeyboardMarkup(row_width=2)
  kb.add(
      types.InlineKeyboardButton("🔍 ইউজার খুঁজুন", callback_data="menu_find"),
      types.InlineKeyboardButton("💵 সিঙ্গেল বিল", callback_data="menu_bill"),
      types.InlineKeyboardButton("📋 মাল্টি বিল", callback_data="menu_mbill"),
      types.InlineKeyboardButton(
          "✏️ তথ্য/বিল এডিট", callback_data="menu_edit"
      ),
  )
  return kb


def month_keyboard(prefix):
  kb = types.InlineKeyboardMarkup(row_width=3)
  btns = [
      types.InlineKeyboardButton(
          f"{MONTH_BN[m]} ({m.upper()})", callback_data=f"{prefix}:{m}"
      )
      for m in MONTHS
  ]
  kb.add(*btns)
  kb.add(
      types.InlineKeyboardButton("⬅️ মূল মেনু", callback_data="back_menu")
  )
  return kb


def multi_month_keyboard(selected_months):
  kb = types.InlineKeyboardMarkup(row_width=3)
  btns = []
  for m in MONTHS:
    mark = "✅ " if m in selected_months else ""
    btns.append(
        types.InlineKeyboardButton(
            f"{mark}{MONTH_BN[m]} ({m.upper()})",
            callback_data=f"mtoggle:{m}",
        )
    )
  kb.add(*btns)
  kb.add(
      types.InlineKeyboardButton(
          "✔️ সিলেক্টেড মাস দিয়ে এগিয়ে যান", callback_data="mdone"
      )
  )
  kb.add(
      types.InlineKeyboardButton("🔄 রিসেট", callback_data="mreset"),
      types.InlineKeyboardButton("⬅️ মূল মেনু", callback_data="back_menu"),
  )
  return kb


def edit_field_keyboard():
  kb = types.InlineKeyboardMarkup(row_width=2)
  kb.add(
      types.InlineKeyboardButton("👤 নাম", callback_data="efield:name"),
      types.InlineKeyboardButton("📱 মোবাইল", callback_data="efield:mob"),
      types.InlineKeyboardButton("📍 ঠিকানা", callback_data="efield:address"),
      types.InlineKeyboardButton(
          "🗓️ মাসের বিল", callback_data="efield:month"
      ),
      types.InlineKeyboardButton("⬅️ মূল মেনু", callback_data="back_menu"),
  )
  return kb


def format_find_reply(res, month=None):
  msg = (
      f"🆔 আইডি: {res['id']}\n"
      f"👤 নাম: {res['name']}\n"
      f"📱 মোবাইল: {res['mob']}\n"
      f"📍 ঠিকানা: {res['address']}\n"
  )
  if month:
    m_label = f"{MONTH_BN.get(month, month.upper())} ({month.upper()})"
    msg += f"💵 {m_label} বিল: {res.get('selectedBill', '')}"
  else:
    m = res.get("months", {})
    msg += (
        f"💵 ডিসেম্বর বিল: {m.get('dec', '')}\n"
        f"জান-জুন: {m.get('jan', '')} | {m.get('feb', '')} | {m.get('mar', '')}"
        f" | {m.get('apr', '')} | {m.get('may', '')} | {m.get('jun', '')}\n"
        f"জুল-ডিসে: {m.get('jul', '')} | {m.get('aug', '')} |"
        f" {m.get('sep', '')} | {m.get('oct', '')} | {m.get('nov', '')} |"
        f" {m.get('dec', '')}"
    )
  return msg


@bot.message_handler(commands=["start", "menu"])
def cmd_start(message):
  user_state.pop(message.chat.id, None)
  bot.send_message(
      message.chat.id,
      "📊 **নেট বিল মেনু** — যা করতে চান নিচের বাটনে চাপুন:",
      reply_markup=main_menu_keyboard(),
      parse_mode="Markdown",
  )


@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
  chat_id = call.message.chat.id
  data = call.data
  bot.answer_callback_query(call.id)

  if data == "back_menu":
    user_state.pop(chat_id, None)
    bot.edit_message_text(
        "📊 **নেট বিল মেনু** — যা করতে চান নিচের বাটনে চাপুন:",
        chat_id,
        call.message.message_id,
        reply_markup=main_menu_keyboard(),
        parse_mode="Markdown",
    )
    return

  if data == "menu_find":
    user_state[chat_id] = {"step": "find_id"}
    bot.send_message(
        chat_id,
        "🔍 ইউজার আইডি লিখুন (যেমন: `28001` অথবা `28001 nov`):",
        parse_mode="Markdown",
    )

  elif data == "menu_bill":
    user_state[chat_id] = {"step": "bill_month"}
    bot.edit_message_text(
        "💵 কোন মাসের সিঙ্গেল বিল দেবেন?",
        chat_id,
        call.message.message_id,
        reply_markup=month_keyboard("bmonth"),
    )

  elif data.startswith("bmonth:"):
    month = data.split(":", 1)[1]
    user_state[chat_id] = {"step": "bill_id_amt", "month": month}
    m_label = f"{MONTH_BN[month]} ({month.upper()})"
    bot.send_message(
        chat_id,
        f"💵 মাস: **{m_label}**\nআইডি এবং টাকা লিখুন (যেমন: `28001 500`):",
        parse_mode="Markdown",
    )

  elif data == "menu_mbill":
    user_state[chat_id] = {"step": "mbill_months", "months": []}
    bot.edit_message_text(
        "📋 এক বা একাধিক মাস সিলেক্ট করুন, তারপর নিচের বাটনে চাপুন:",
        chat_id,
        call.message.message_id,
        reply_markup=multi_month_keyboard([]),
    )

  elif data.startswith("mtoggle:"):
    m = data.split(":", 1)[1]
    st = user_state.get(chat_id)
    if not st or st.get("step") != "mbill_months":
      st = {"step": "mbill_months", "months": []}
      user_state[chat_id] = st
    selected = st["months"]
    if m in selected:
      selected.remove(m)
    else:
      selected.append(m)
    chosen_text = (
        ", ".join(f"{MONTH_BN[x]} ({x.upper()})" for x in selected)
        if selected
        else "কোনো মাস সিলেক্ট করা হয়নি"
    )
    bot.edit_message_text(
        f"📋 সিলেক্টেড মাস: **{chosen_text}**\nআরও মাস সিলেক্ট করুন বা এগিয়ে যান:",
        chat_id,
        call.message.message_id,
        reply_markup=multi_month_keyboard(selected),
        parse_mode="Markdown",
    )

  elif data == "mreset":
    user_state[chat_id] = {"step": "mbill_months", "months": []}
    bot.edit_message_text(
        "📋 সিলেকশন রিসেট হয়েছে। এক বা একাধিক মাস সিলেক্ট করুন:",
        chat_id,
        call.message.message_id,
        reply_markup=multi_month_keyboard([]),
    )

  elif data == "mdone":
    st = user_state.get(chat_id)
    selected = st.get("months", []) if st else []
    if not selected:
      bot.answer_callback_query(
          call.id, "⚠️ অন্তত ১টি মাস সিলেক্ট করুন!", show_alert=True
      )
      return
    st["step"] = "mbill_list"
    chosen_text = ", ".join(f"{MONTH_BN[x]} ({x.upper()})" for x in selected)
    bot.send_message(
        chat_id,
        f"📋 মাস: **{chosen_text}**\n"
        "প্রতি লাইনে আইডি এবং টাকা লিখুন:\n"
        "• সব মাসে একই টাকা: `28001 500`\n"
        "• মাস অনুযায়ী আলাদা টাকা: `28001 500 600`",
        parse_mode="Markdown",
    )

  elif data == "menu_edit":
    user_state[chat_id] = {"step": "edit_id"}
    bot.send_message(
        chat_id,
        "✏️ যে ইউজারের তথ্য বা বিল বদলাবেন তার আইডি লিখুন (যেমন: `28001`):",
        parse_mode="Markdown",
    )

  elif data.startswith("efield:"):
    field = data.split(":", 1)[1]
    st = user_state.get(chat_id)
    if not st or "id" not in st:
      bot.send_message(
          chat_id, "⚠️ আগে আইডি দিন। `/start` দিয়ে আবার শুরু করুন।"
      )
      return
    st["field"] = field
    if field == "month":
      st["step"] = "edit_month_pick"
      bot.edit_message_text(
          f"✏️ আইডি **{st['id']}** — কোন মাসের বিল বদলাবেন?",
          chat_id,
          call.message.message_id,
          reply_markup=month_keyboard("emonth"),
          parse_mode="Markdown",
      )
    else:
      st["step"] = "edit_value"
      f_label = FIELD_BN.get(field, field)
      bot.send_message(
          chat_id,
          f"✏️ আইডি **{st['id']}** এর নতুন **{f_label}** লিখুন:",
          parse_mode="Markdown",
      )

  elif data.startswith("emonth:"):
    month = data.split(":", 1)[1]
    st = user_state.get(chat_id)
    if not st or "id" not in st:
      bot.send_message(
          chat_id, "⚠️ আগে আইডি দিন। `/start` দিয়ে আবার শুরু করুন।"
      )
      return
    st["field"] = month
    st["step"] = "edit_value"
    m_label = f"{MONTH_BN[month]} ({month.upper()})"
    bot.send_message(
        chat_id,
        f"✏️ আইডি **{st['id']}** এর **{m_label}** বিলের নতুন টাকা লিখুন:",
        parse_mode="Markdown",
    )


@bot.message_handler(func=lambda m: True)
def on_text(message):
  chat_id = message.chat.id
  st = user_state.get(chat_id)
  text = (message.text or "").strip()

  if not st:
    bot.send_message(
        chat_id,
        "মেনু পেতে `/start` লিখুন অথবা বাটনে চাপুন:",
        reply_markup=main_menu_keyboard(),
    )
    return

  step = st.get("step")

  try:
    if step == "find_id":
      parts = text.split()
      uid = parts[0]
      month = MONTH_ALIASES.get(parts[1].lower()) if len(parts) > 1 else None
      res = post_sheet({"action": "find", "id": uid, "month": month})
      user_state.pop(chat_id, None)
      if not res.get("ok"):
        bot.send_message(
            chat_id,
            f"❌ {res.get('msg')}",
            reply_markup=main_menu_keyboard(),
        )
        return
      bot.send_message(
          chat_id,
          format_find_reply(res, month),
          reply_markup=main_menu_keyboard(),
      )

    elif step == "bill_id_amt":
      parts = text.split(maxsplit=1)
      if len(parts) < 2:
        bot.send_message(
            chat_id,
            "⚠️ আইডি এবং টাকা দুটোই দিন। যেমন: `28001 500`",
            parse_mode="Markdown",
        )
        return
      uid, amt = parts[0], parts[1].strip()
      month = st["month"]
      res = post_sheet(
          {"action": "bill", "id": uid, "month": month, "amount": amt}
      )
      user_state.pop(chat_id, None)
      if res.get("ok"):
        bot.send_message(
            chat_id,
            f"✅ [নেট বিল] {uid} | {MONTH_BN[month]} -> {amt}",
            reply_markup=main_menu_keyboard(),
        )
      else:
        bot.send_message(
            chat_id,
            f"❌ {res.get('msg')}",
            reply_markup=main_menu_keyboard(),
        )

    elif step == "mbill_list":
      selected_months = st.get("months", [])
      lines = [x.strip() for x in text.splitlines() if x.strip()]
      items = []
      for line in lines:
        p = line.split()
        if len(p) < 2:
          continue
        uid = p[0]
        amts = p[1:]
        if len(amts) == 1:
          for m in selected_months:
            items.append({"id": uid, "month": m, "amount": amts[0]})
        else:
          for idx, m in enumerate(selected_months):
            if idx < len(amts):
              items.append({"id": uid, "month": m, "amount": amts[idx]})
      if not items:
        bot.send_message(
            chat_id,
            "⚠️ সঠিক ফরম্যাটে দিন:\n`28001 500`\n`28002 600`",
            parse_mode="Markdown",
        )
        return
      res = post_sheet({"action": "multi_bill", "items": items})
      user_state.pop(chat_id, None)
      if not res.get("ok"):
        bot.send_message(
            chat_id,
            f"❌ {res.get('msg')}",
            reply_markup=main_menu_keyboard(),
        )
        return
      done = sum(1 for x in res.get("results", []) if x.get("ok"))
      failed = [
          f"{x['id']} ({x.get('reason')})"
          for x in res.get("results", [])
          if not x.get("ok")
      ]
      chosen_text = ", ".join(MONTH_BN[x] for x in selected_months)
      reply = f"✅ [নেট বিল] {done}/{len(items)} এন্ট্রি আপডেট হয়েছে ({chosen_text})।"
      if failed:
        reply += "\n❌ ব্যর্থ:\n" + "\n".join(failed)
      bot.send_message(chat_id, reply, reply_markup=main_menu_keyboard())

    elif step == "edit_id":
      uid = text.split()[0]
      st["id"] = uid
      st["step"] = "edit_field_pick"
      bot.send_message(
          chat_id,
          f"✏️ আইডি **{uid}** — কী বদলাবেন?",
          reply_markup=edit_field_keyboard(),
          parse_mode="Markdown",
      )

    elif step == "edit_value":
      uid = st["id"]
      field = st["field"]
      val = text.strip('"')
      res = post_sheet(
          {"action": "edit", "id": uid, "field": field, "value": val}
      )
      user_state.pop(chat_id, None)
      f_label = FIELD_BN.get(field, MONTH_BN.get(field, field))
      if res.get("ok"):
        bot.send_message(
            chat_id,
            f"✅ [নেট বিল] {uid} [{f_label}] -> {val}",
            reply_markup=main_menu_keyboard(),
        )
      else:
        bot.send_message(
            chat_id,
            f"❌ {res.get('msg')}",
            reply_markup=main_menu_keyboard(),
        )

  except Exception as e:
    user_state.pop(chat_id, None)
    bot.send_message(
        chat_id, f"❌ সমস্যা হয়েছে: {e}", reply_markup=main_menu_keyboard()
    )


print("Bot running...")
bot.infinity_polling()
