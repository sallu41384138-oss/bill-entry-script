import os
from dotenv import load_dotenv
import requests
import telebot

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEB_APP_URL = os.getenv("WEB_APP_URL")

if not BOT_TOKEN or not WEB_APP_URL:
  raise RuntimeError(".env file-e BOT_TOKEN ebong WEB_APP_URL set korun.")

MONTHS = {
    "jan",
    "ian",
    "feb",
    "mar",
    "apr",
    "app",
    "may",
    "jun",
    "iun",
    "jul",
    "aug",
    "sep",
    "sap",
    "oct",
    "nov",
    "dec",
}

bot = telebot.TeleBot(BOT_TOKEN)


def post_sheet(payload):
  r = requests.post(WEB_APP_URL, json=payload, timeout=25)
  r.raise_for_status()
  return r.json()


# 1. FIND: /find 28001  OR  /find 28001 nov
@bot.message_handler(commands=["find"])
def cmd_find(message):
  parts = message.text.split()
  if len(parts) < 2:
    bot.reply_to(message, "Niyom: /find 28001 [month]")
    return

  uid = parts[1]
  month = parts[2].lower() if len(parts) > 2 else None
  res = post_sheet({"action": "find", "id": uid, "month": month})
  if not res.get("ok"):
    bot.reply_to(message, f"❌ {res.get('msg')}")
    return

  msg = (
      f"ID: {res['id']}\n"
      f"Name: {res['name']}\n"
      f"Mob: {res['mob']}\n"
      f"Address: {res['address']}\n"
  )
  if month:
    msg += f"{month.upper()} Bill: {res['selectedBill']}"
  else:
    m = res["months"]
    msg += (
        f"Dec Bill: {m['dec']}\n"
        f"Jan-Jun: {m['jan']} | {m['feb']} | {m['mar']} | {m['apr']} |"
        f" {m['may']} | {m['jun']}\n"
        f"Jul-Dec: {m['jul']} | {m['aug']} | {m['sep']} | {m['oct']} |"
        f" {m['nov']} | {m['dec']}"
    )
  bot.reply_to(message, msg)


# 2. SINGLE BILL ENTRY: /bill 28001 500  OR  /bill 28001 nov 500
@bot.message_handler(commands=["bill"])
def cmd_bill(message):
  parts = message.text.split()
  if len(parts) < 3:
    bot.reply_to(
        message,
        "Niyom:\n/bill <ID> <amount>\nba\n/bill <ID> <month> <amount>",
    )
    return

  uid = parts[1]
  if len(parts) >= 4 and parts[2].lower() in MONTHS:
    month = parts[2].lower()
    amt = " ".join(parts[3:])
  else:
    month = "dec"
    amt = " ".join(parts[2:])

  res = post_sheet({"action": "bill", "id": uid, "month": month, "amount": amt})
  if res.get("ok"):
    bot.reply_to(message, f"✅ [net bil] {uid} | {month.upper()} -> {amt}")
  else:
    bot.reply_to(message, f"❌ {res.get('msg')}")


# 3. MULTIPLE BILL ENTRY:
# /mbill
# 28001 500
# 28002 600
@bot.message_handler(commands=["mbill"])
def cmd_mbill(message):
  lines = [x.strip() for x in message.text.strip().splitlines() if x.strip()]
  if len(lines) < 2:
    bot.reply_to(
        message,
        "Niyom:\n/mbill [month]\n28001 500\n28002 600",
    )
    return

  header = lines[0].split()
  month = (
      header[1].lower()
      if len(header) >= 2 and header[1].lower() in MONTHS
      else "dec"
  )

  items = []
  for line in lines[1:]:
    p = line.split(maxsplit=1)
    if len(p) == 2:
      items.append({"id": p[0], "month": month, "amount": p[1]})

  res = post_sheet({"action": "multi_bill", "items": items})
  if not res.get("ok"):
    bot.reply_to(message, f"❌ {res.get('msg')}")
    return

  done = sum(1 for x in res.get("results", []) if x.get("ok"))
  failed = [
      f"{x['id']} ({x.get('reason')})"
      for x in res.get("results", [])
      if not x.get("ok")
  ]
  reply = f"✅ [net bil] {done}/{len(items)} updated ({month.upper()})."
  if failed:
    reply += "\n❌ Failed:\n" + "\n".join(failed)
  bot.reply_to(message, reply)


# 4. EDIT: /edit 28001 dec 550  OR  /edit 28001 mob 017...  OR  /edit 28001 name New Name
@bot.message_handler(commands=["edit"])
def cmd_edit(message):
  parts = message.text.split(maxsplit=3)
  if len(parts) < 4:
    bot.reply_to(
        message,
        "Niyom: /edit <ID> <name|mob|address|month> <new_value>",
    )
    return
  uid, field, val = parts[1], parts[2], parts[3].strip('"')
  res = post_sheet({"action": "edit", "id": uid, "field": field, "value": val})
  if res.get("ok"):
    bot.reply_to(message, f"✅ [net bil] Edited {uid} [{field}] -> {val}")
  else:
    bot.reply_to(message, f"❌ {res.get('msg')}")


print("Bot running...")
bot.infinity_polling()