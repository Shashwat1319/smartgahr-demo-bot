"""
SmartGahr DEMO bot — Track A v2 (demo-first pitch)
SEPARATE from main repo (D:/Telegram/telegram untouched, zero deps — raw Bot API).

Run:  python bot.py      (token config.json me paste karo)
Commands:
  /start  -> welcome + how it works
  /deals  -> today's top 3 verified deals (live from product.json)
  /price <product> -> quick price check
"""
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # D:\Telegram — product.json source dir (READ-ONLY)

API = "https://api.telegram.org/bot{token}/{method}"

# ---------------- config ----------------

def load_cfg():
    cfg_path = HERE / "config.json"
    if not cfg_path.exists():
        cfg_path.write_text(json.dumps({"token": "PASTE_TOKEN_HERE"}, indent=2), encoding="utf-8")
        print("config.json nahi tha — banaya. Token paste karo: config.json")
        raise SystemExit(1)
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    tok = (cfg.get("token") or "").strip()
    if not tok or tok == "PASTE_TOKEN_HERE":
        print("Token paste nahi hua — config.json me token daalo (BotFather wala).")
        raise SystemExit(1)
    return tok


def api(token, method, payload=None, timeout=40):
    url = API.format(token=token, method=method)
    data = None
    if payload is not None:
        data = urllib.parse.urlencode(payload).encode()
    req = urllib.request.Request(url, data=data)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


# ---------------- products (read-only) ----------------

def load_products():
    for cand in (
        HERE / "product.json",
        ROOT / "telegram" / "product.json",
        ROOT / "product.json",
    ):
        if cand.exists():
            try:
                d = json.loads(cand.read_text(encoding="utf-8"))
                ps = d.get("products") or d
                if isinstance(ps, dict):
                    ps = list(ps.values())
                return ps
            except Exception:
                pass
    return []


def num(x):
    try:
        return float(str(x).replace(",", "").replace("₹", "").strip())
    except Exception:
        return 0


def live_products():
    """Products with a link + valid price = postable/live deals."""
    out = []
    for p in load_products():
        if not (p.get("link") or "").strip():
            continue
        if not num(p.get("price")):
            continue
        out.append(p)
    return out


def fmt_price(p):
    return "₹{:,}".format(int(num(p.get("price"))))


def fmt_mrp(p):
    return "₹{:,}".format(int(num(p.get("mrp"))))


def line(i, p):
    stars = p.get("rating") or "?"
    return (
        f"{i}️⃣ {p.get('name','')[:60]}\n"
        f"💰 {fmt_price(p)} (MRP {fmt_mrp(p)})\n"
        f"⭐ {stars}★ ({p.get('rating_count') or '-'} ratings)\n"
        f"👉 {p.get('link')}"
    )


# ---------------- replies ----------------

WELCOME = (
    "👋 Namaste! Main SmartGahr Deals Bot hoon.\n"
    "\n"
    "🔥 Aaj ke LIVE deals dekhiye:\n"
    "/deals — top 3 deals abhi\n"
    "/price <product> — price check\n"
    "\n"
    "💰 Sab deals verified | ⭐ rating checked\n"
    "Aapke group/channel ke liye bhi ye bot chahiye?\n"
    "→ Batana, setup me 1 din lagta hai! 🚀"
)

HELP = "Commands: /start | /deals | /price <product name>"


def reply_deals():
    ps = sorted(live_products(), key=lambda p: -num(p.get("discount_percent") or "0"))
    if not ps:
        return "⏳ Abhi deals load ho rahi hain — thodi der baad try karo."
    head = "🔥 TODAY'S 3 DEALS\n"
    body = "\n\n".join(line(i, p) for i, p in enumerate(ps[:3], 1))
    foot = "\n───────────────\n📲 Har deal auto, bina mehnat.\n🔔 Roz ke price-drop alerts → t.me/smartgahr\nYe bot apke group me chahiye? DM! 💬"
    return head + "\n" + body + foot


def reply_price(query):
    q = query.lower().strip()
    if not q:
        return "Usage: /price kettle\n ya   /price earbuds"
    matches = [p for p in live_products() if q in (p.get("name") or "").lower()]
    if not matches:
        return f"😕 \"{query}\" nahi mila. /price <product> likho — jaise /price kettle"
    p = matches[0]
    return (
        f"🔎 {p.get('name','')[:70]}\n"
        f"💰 {fmt_price(p)} (MRP {fmt_mrp(p)})\n"
        f"⭐ {p.get('rating') or '?'}★ ({p.get('rating_count') or '-'} ratings)\n"
        f"👉 {p.get('link')}\n"
        "\n⏳ Prices daily change — grab if needed."
    )


def handle(text):
    t = (text or "").strip()
    low = t.lower()
    if low.startswith("/start"):
        return WELCOME
    if low.startswith("/help"):
        return HELP
    if low.startswith("/deals"):
        return reply_deals()
    if low.startswith("/price"):
        return reply_price(t[6:].strip())
    if low.startswith("/"):
        return HELP
    return None  # natural language -> reply_natural() (demo pitch answers)


def reply_natural(text):
    """Local-business demo answers for natural questions (no command needed).
    Sample data = Track A pitch: client ko dikhao ki bot menu/price/delivery
    kaise automatically handle karta hai."""
    low = (text or "").strip().lower()
    if not low:
        return None
    words = low.replace("?", " ").replace("!", " ").replace(",", " ").split()
    # greeting — word match (taaki 'chahiye' me 'hi' na pakad jaye)
    if set(words) & {"hi", "hii", "hello", "hey", "yo", "namaste", "namaskar", "salam"}:
        return ("Namaste! 🙏 Main aapke business ka automated assistant hoon — "
                "in sabka 2 second me jawab deta hoon:\n\n"
                '• "aaj ka menu kya hai"\n'
                '• "price kitna hai"\n'
                '• "delivery kab hoti hai"\n'
                '• "timing kya hai"\n\n'
                "Koi bhi poochho — turant jawab! 😊")
    if any(k in low for k in ("menu", "aaj ka", "kya banaya", "special kya", "khaana kya", "khana kya", "aaj kya milega")):
        return ("🍱 AAJ KA MENU (sample):\n"
                "• Dal Tadka + Rice + Roti (4) — ₹80\n"
                "• Chole Bhature + Salad — ₹90\n"
                "• Rajma Chawal + Raita — ₹85\n"
                "• Paneer Sabzi + Roti (3) — ₹110\n\n"
                "✅ Fresh banaya • 🚚 home delivery available")
    if any(k in low for k in ("price", "kitna", "rate", "charges", "fee", "cost", "padta hai")):
        return ("💰 PRICE LIST (sample):\n"
                "• Lunch thali — ₹80\n"
                "• Dinner thali — ₹85\n"
                "• Weekly plan (12 meals) — ₹950\n"
                "• Monthly plan (30 meals) — ₹2,400\n\n"
                "Monthly plan sabse sasta padta hai! 🎯")
    if any(k in low for k in ("deliver", "delivery", "pahunch", "kab tak aayega")):
        return ("🚚 DELIVERY (sample):\n"
                "• Subah 9–12 • Dopahar 12–4 • Shaam 4–8\n"
                "• 4 km radius = FREE delivery\n"
                "• Minimum order ₹150")
    if any(k in low for k in ("timing", "open", "khula", "close", "band kab", "hours", "kab tak")):
        return ("🕐 TIMING (sample):\n"
                "Monday–Sunday: 8 AM – 10 PM\n"
                "Order 30 min pehle dein — fresh banega! 👍")
    if any(k in low for k in ("address", "kahan par", "location", "map", "nikalte kahan")):
        return ("📍 ADDRESS (sample):\n[Shop address yahan] + Google Maps auto-share bhi hota hai.")
    if any(k in low for k in ("contact", "phone", "number", "call kar", "whatsapp number")):
        return ("📞 CONTACT (sample):\n+91 XXXXX XXXXX\nYa yahin WhatsApp pe order bhi le sakte hain!")
    if any(k in low for k in ("order", "book", "lagana hai", "chahiye", "lena hai", "lena ho")):
        return ("✅ ORDER ke liye bas batao: kya chahiye + kitne logon ke liye + kab delivery.\n"
                "Confirm = turant reply aayega!")
    if any(k in low for k in ("offer", "discount", "sasta", "coupon", "promo")):
        return ("🎉 OFFER (sample): Pehle month 10% OFF — code WELCOME10 🎉")
    if any(k in low for k in ("name", "naam", "tumhara naam", "aapka naam", "kya naam")):
        return ("Meri naam: SmartGahr Demo Assistant 🤖\n"
                "Aapke business ke liye ye bot EXACTLY aise hi kaam karega — "
                "bas aapka business naam, menu aur number daal denge. "
                "Customer poochhega = turant jawab! 😊")
    if any(k in low for k in ("kaun ho", "who are you", "bot ho", "aap kya ho", "tum kya ho", "kya karte ho")):
        return ("Main aapke business ka smart assistant hoon! 🤖\n"
                "Menu, price, delivery aur orders — sab yahin automatic ho jaata hai.")
    return None


# ---------------- local-business demo (Track A Touch-2) ----------------

DEMO_STATE = {}          # chat_id -> {step, item, qty, date, slot, kind}
DEMO_KINDS = {
    "bakery": "🍰 Bakery — Cake Demo Order",
    "salon":  "💇 Salon — Service Demo Order",
}

# Static delivery slots (no external deps — just text)
DELIVERY_DATES = ["Aaj", "Kal", "Parso"]
DELIVERY_SLOTS = ["Subah 9–12", "Dopahar 12–4", "Shaam 4–8"]

def demo_menu(kind):
    """Step 0: biz type -> show sample items."""
    if kind == "bakery":
        items = "\n".join(
            f"{i}. {n}"
            for i, n in enumerate([
                "Black Forest Cake 1kg (₹699)",
                "Red Velvet Cake 1kg (₹749)",
                "Choco Truffle Cake 1kg (₹649)",
                "Pineapple Pastry 6 pcs (₹420)",
                "Cupcakes Box 12 pcs (₹540)",
            ], 1)
        )
    else:
        items = "\n".join(
            f"{i}. {n}"
            for i, n in enumerate([
                "Gents Haircut + Beard Trim (₹249)",
                "Ladies Haircut + Blow Dry (₹599)",
                "Facial Cleanup (₹899)",
                "Bridal Makeup Trial (₹2,499)",
                "Hair Spa + Keratin (₹1,799)",
            ], 1)
        )
    return (
        f"{DEMO_KINDS[kind]}\n"
        "\n"
        f"Sample menu:\n{items}\n"
        "\n"
        "Item number ya naam likho — ya /cancel karke nikal sakte ho.\n"
        "(Ye sirf ek DEMO hai — real order nahi place hoga.)"
    )

def demo_confirm(state):
    """Build final confirmation summary."""
    item = state["item"]
    qty = state["qty"]
    date = state["date"]
    slot = state["slot"]
    kind = state["kind"]
    return (
        f"✅ *{DEMO_KINDS[kind]} — Order Summary*\n"
        "──────────────\n"
        f"🛒 Item: *{item}*\n"
        f"🔢 Qty: *{qty}*\n"
        f"📅 Delivery: *{date}* — *{slot}*\n"
        f"📍 Lucknow delivery\n"
        "──────────────\n"
        "💬 Is demo ka maqsad: aapka business ke liye\n"
        "   whatsapp bot kaisa kaam karega, ye dikhana.\n"
        "   Real order nahi hoga — bas dikhaiye.\n"
        "\n"
        "Chahiye apne business ke liye aisa bot?\n"
        "Setup me 1 din lagta hai — ₹1,999 one-time + ₹499/mo maintenance.\n"
        "DM karo, kal tak live! 🚀"
    )

def demo_step(text, chat_id):
    """Step-by-step demo conversation. Returns reply text or None."""
    st = DEMO_STATE.get(chat_id)
    low = (text or "").strip()

    if low == "/cancel":
        DEMO_STATE.pop(chat_id, None)
        return "❌ Demo cancel ho gaya. /bakery ya /salon se naye shuru kar sakte ho."

    # Step 1: choose item
    if st is None:
        return None  # not in demo flow
    if st.get("step") == "item":
        st["item"] = low
        st["step"] = "qty"
        DEMO_STATE[chat_id] = st
        return (
            f"✅ Item set: *{low}*\n"
            "\nKitna quantity chahiye? (jaise: 1, 2, 5)\n"
            "Ya likho /cancel"
        )

    # Step 2: quantity
    if st.get("step") == "qty":
        try:
            q = int(low)
            if q < 1:
                raise ValueError
        except ValueError:
            return "⚠️ Sirf number do (jaise 1, 2, 3). Ya /cancel"
        st["qty"] = q
        st["step"] = "date"
        DEMO_STATE[chat_id] = st
        opts = "\n".join(f"{i+1}. {d}" for i, d in enumerate(DELIVERY_DATES))
        return (
            f"✅ Qty: *{q}*\n"
            "\nDelivery date chuno:\n"
            f"{opts}\n"
            "Ya /cancel"
        )

    # Step 3: date
    if st.get("step") == "date":
        try:
            d = int(low)
            if d < 1 or d > len(DELIVERY_DATES):
                raise ValueError
        except ValueError:
            return f"⚠️ 1-{len(DELIVERY_DATES)} mein se number do. Ya /cancel"
        st["date"] = DELIVERY_DATES[d - 1]
        st["step"] = "slot"
        DEMO_STATE[chat_id] = st
        opts = "\n".join(f"{i+1}. {s}" for i, s in enumerate(DELIVERY_SLOTS))
        return (
            f"✅ Date: *{st['date']}*\n"
            "\nDelivery slot chuno:\n"
            f"{opts}\n"
            "Ya /cancel"
        )

    # Step 4: slot -> confirm
    if st.get("step") == "slot":
        try:
            s = int(low)
            if s < 1 or s > len(DELIVERY_SLOTS):
                raise ValueError
        except ValueError:
            return f"⚠️ 1-{len(DELIVERY_SLOTS)} mein se number do. Ya /cancel"
        st["slot"] = DELIVERY_SLOTS[s - 1]
        DEMO_STATE.pop(chat_id, None)
        return demo_confirm(st)

    return None

def demo_command(text, chat_id=None):
    """/bakery or /salon -> start demo flow + init state machine."""
    low = (text or "").strip().lower()
    if low == "/bakery":
        kind = "bakery"
    elif low == "/salon":
        kind = "salon"
    else:
        return None
    if chat_id is not None:
        DEMO_STATE[chat_id] = {
            "step": "item",
            "kind": kind,
            "item": None,
            "qty": None,
            "date": None,
            "slot": None,
        }
    return demo_menu(kind)

def handle(text):
    t = (text or "").strip()
    low = t.lower()
    if low.startswith("/start"):
        return WELCOME
    if low.startswith("/help"):
        return HELP
    if low.startswith("/deals"):
        return reply_deals()
    if low.startswith("/price"):
        return reply_price(t[6:].strip())
    # --- demo commands ---
    r = demo_command(t)
    if r is not None:
        return r
    if low.startswith("/"):
        return HELP
    # in-demo conversation?
    # find chat_id is not available here (text-only), handled in main()
    return None  # natural language -> reply_natural() in main loop


# ---------------- main loop ----------------

def main():
    token = load_cfg()
    me = api(token, "getMe")["result"]
    print(f"✅ Demo bot live: @{me.get('username')} ({me.get('name')}) — Ctrl+C to stop")

    offset = None
    while True:
        try:
            updates = api(token, "getUpdates", {"timeout": 30, "offset": offset}, timeout=45)["result"]
        except Exception as e:
            print("poll error:", e)
            time.sleep(3)
            continue
        for u in updates:
            offset = u["update_id"] + 1
            msg = u.get("message") or {}
            chat = msg.get("chat", {}).get("id")
            if not chat:
                continue
            text = msg.get("text") or ""
            # demo state machine
            st = DEMO_STATE.get(chat)
            if st is not None:
                r = demo_step(text, chat)
            else:
                r = demo_command(text, chat)
                if r is None:
                    r = handle(text)
                if r is None:
                    r = reply_natural(text)
            if r is None:
                r = ("👋 Main sab sawaalon ka jawab deta hoon!\n\n"
                     "Try: /deals  •  /price <product>\n"
                     'Ya seedha poochho: "aaj ka menu kya hai" • "price kitna hai" • "delivery kab hoti hai"')
            try:
                api(token, "sendMessage", {"chat_id": chat, "text": r})
                print(f"replied: {text[:40]!r} -> chat {chat}")
            except Exception as e:
                print("send error:", e)


if __name__ == "__main__":
    main()
