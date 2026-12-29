"""SmartGahr demo bot - 24/7 CLOUD LONG-POLLER (Level 3-D, Dec 29 2026).

Design (GitHub-only, instant replies, cron dependency KHTAM):
  - GitHub Actions public repo = unlimited FREE minutes
  - Ye job 330 min tak CONTINUOUSLY long-poll getUpdates(timeout=25) karta hai
    = laptop band ho toh bhi message aate hi seconds me reply
  - 409 Conflict = local bot zinda hai = 5s sleep + retry (local = primary)
  - End pe GITHUB_TOKEN se KHUD ko workflow_dispatch karta hai
    (GitHub docs: workflow_dispatch = EXCEPTION hai GITHUB_TOKEN ke
    no-trigger rule ka = naya run BANEGA) -> infinite chain, NO cron needed
  - Chain safety: schedule (hourly) + manual dispatch + local bot = backups
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

import bot

TOKEN = (os.environ.get("BOT_TOKEN") or "").strip()
GITHUB_TOKEN = (os.environ.get("GITHUB_TOKEN") or "").strip()
REPO = os.environ.get("POLL_REPO") or "Shashwat1319/smartgahr-demo-bot"
WORKFLOW = os.environ.get("POLL_WORKFLOW") or "poller.yml"
RUN_LIMIT_S = 330 * 60  # 330 min (job timeout 358 = 28 min safety margin)
FALLBACK = (
    "Main sab sawaalon ka jawab deta hoon!\n\n"
    "Try: /deals  ->  /price <product>\n"
    'Ya seedha poochho: "aaj ka menu kya hai" -> "price kitna hai"'
)


def dispatch_next():
    """Apna agla run khud start karo (workflow_dispatch = GITHUB_TOKEN allowed)."""
    if not GITHUB_TOKEN:
        print("GITHUB_TOKEN missing - chain nahi chalega", flush=True)
        return False
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/actions/workflows/{WORKFLOW}/dispatches",
        data=json.dumps({"ref": "main"}).encode(),
        headers={
            "Authorization": f"Bearer {GITHUB_TOKEN}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="POST",
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                if r.status in (200, 204):
                    return True
        except Exception as e:
            print(f"chain dispatch attempt {attempt + 1} failed: {e}", flush=True)
            time.sleep(5)
    return False


def reply_one(token, text, chat):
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
        bot.api(token, "sendMessage", {"chat_id": chat, "text": r}, timeout=30)
        print(f"replied -> chat {chat} | {text[:40]}", flush=True)
    except Exception as e:
        print("send error:", e, flush=True)


def main():
    if not TOKEN:
        print("BOT_TOKEN missing - secret set nahi hai", flush=True)
        return 1
    start = time.time()
    print(f"poller START (limit {RUN_LIMIT_S // 60} min, repo {REPO})", flush=True)
    while True:
        if time.time() - start > RUN_LIMIT_S:
            ok = dispatch_next()
            print("chain dispatch:", "OK - next run queued" if ok else "FAILED", flush=True)
            return 0 if ok else 1
        try:
            updates = bot.api(
                TOKEN, "getUpdates", {"timeout": 25, "limit": 50}, timeout=35
            )
        except urllib.error.HTTPError as e:
            if e.code == 409:
                time.sleep(5)  # local bot alive = primary wahi reply karega
                continue
            print("getUpdates error:", e, flush=True)
            time.sleep(10)
            continue
        except Exception as e:
            print("network error:", e, flush=True)
            time.sleep(10)
            continue
        result = updates.get("result") or []
        if not result:
            continue
        last_id = 0
        for u in result:
            last_id = max(last_id, u.get("update_id", 0))
            msg = u.get("message") or u.get("edited_message") or {}
            chat = (msg.get("chat") or {}).get("id")
            if chat is None:
                continue
            reply_one(TOKEN, msg.get("text") or "", chat)
        # offset confirm - taaki next poll same updates dobara na le
        try:
            bot.api(
                TOKEN,
                "getUpdates",
                {"offset": last_id + 1, "limit": 1, "timeout": 0},
                timeout=30,
            )
        except urllib.error.HTTPError as e:
            if e.code != 409:
                print("offset confirm error:", e, flush=True)


if __name__ == "__main__":
    sys.exit(main())
