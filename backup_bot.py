"""SmartGahr demo bot - CLOUD BACKUP poller (Level 3-C, Dec 29 2026).

Local bot.py (Scheduled Task SmartGahrDemoBot) = PRIMARY: 2s replies.
Ye script GitHub Actions cron (har 5 min) pe chalti hai aur SIRF tab
jawab deti hai jab local DOWN ho:
  - 409 Conflict = local long-poll chal raha hai = SKIP (exit 0, kuch nahi)
  - local down = pending updates milenge = reply + offset confirm

State: demo order-flow state local process ke memory me hai - backup
stateless hai (worst case: customer ko flow dobara start karna padega).
Bot logic (handle/reply_natural/demo_*) bot.py se import = single source.
"""
import os
import sys
import urllib.error

import bot

TOKEN = (os.environ.get("BOT_TOKEN") or "").strip()
FALLBACK = (
    "Main sab sawaalon ka jawab deta hoon!\n\n"
    "Try: /deals  ->  /price <product>\n"
    'Ya seedha poochho: "aaj ka menu kya hai" -> "price kitna hai"'
)


def main():
    if not TOKEN:
        print("BOT_TOKEN missing - secret set nahi hai, skip")
        return 0
    try:
        updates = bot.api(TOKEN, "getUpdates", {"timeout": 0, "limit": 50}, timeout=30)
    except urllib.error.HTTPError as e:
        if e.code == 409:
            print("409 Conflict - local bot alive, skip (backup off)")
            return 0
        print("getUpdates error:", e)
        return 0
    result = updates.get("result") or []
    if not result:
        print("no pending updates - local ne sab handle kiya / queue khali")
        return 0
    last_id = 0
    for u in result:
        last_id = max(last_id, u.get("update_id", 0))
        msg = u.get("message") or u.get("edited_message") or {}
        chat = (msg.get("chat") or {}).get("id")
        if chat is None:
            continue
        text = msg.get("text") or ""
        st = bot.DEMO_STATE.get(chat)
        if st is not None:
            r = bot.demo_step(text, chat)
        else:
            r = bot.demo_command(text, chat)
            if r is None:
                r = bot.handle(text)
            if r is None:
                r = bot.reply_natural(text, chat)
        if r is None:
            r = FALLBACK
        try:
            bot.api(TOKEN, "sendMessage", {"chat_id": chat, "text": r}, timeout=30)
            print("replied -> chat", chat, "|", text[:40])
        except Exception as e:
            print("send error:", e)
    # confirm (offset = last+1) - taaki next run same updates dobara na le
    try:
        bot.api(
            TOKEN,
            "getUpdates",
            {"offset": last_id + 1, "limit": 1, "timeout": 0},
            timeout=30,
        )
    except urllib.error.HTTPError as e:
        if e.code != 409:
            print("offset confirm error:", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
