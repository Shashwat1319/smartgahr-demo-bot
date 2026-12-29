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
    "👋 Namaste! Main SmartGahr Demo Assistant hoon.\n"
    "\n"
    "Aapka business kya hai? Number likho:\n"
    "1️⃣ Tiffin Service\n"
    "2️⃣ Bakery / Cake Shop\n"
    "3️⃣ Salon / Parlour\n"
    "4️⃣ Gym / Fitness\n"
    "5️⃣ Coaching / Tuition\n"
    "\n"
    "Phir poochho: menu • price • timing • booking • offer\n"
    "🔥 Full order demo: /tiffin /bakery /salon /gym /coaching"
)

HELP = "Commands: /start | /tiffin /bakery /salon /gym /coaching | /deals | /price <product>"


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
        return BIZ_CHOOSE
    if low.startswith("/help"):
        return HELP
    if low.startswith("/deals"):
        return reply_deals()
    if low.startswith("/price"):
        return reply_price(t[6:].strip())
    if low.startswith("/"):
        return HELP
    return None  # natural language -> reply_natural() (demo pitch answers)


# ---------------- universal business profiles (sab tarah ke client demo) ----------------

BIZ_STATE = {}  # chat_id -> kind

BIZ_ORDER = ["tiffin", "bakery", "salon", "gym", "coaching"]

BIZ_LABELS = {
    "tiffin": "🍱 Tiffin Service",
    "bakery": "🍰 Bakery / Cake Shop",
    "salon": "💇 Salon / Parlour",
    "gym": "💪 Gym / Fitness",
    "coaching": "📚 Coaching / Tuition",
}

BIZ_DIGITS = {"1": "tiffin", "2": "bakery", "3": "salon", "4": "gym", "5": "coaching"}

BIZ_ALIASES = {
    "tiffin": "tiffin", "dabba": "tiffin", "meal": "tiffin", "khana": "tiffin",
    "bakery": "bakery", "cake": "bakery", "pastry": "bakery", "bakers": "bakery",
    "salon": "salon", "parlour": "salon", "beauty": "salon", "hair": "salon",
    "gym": "gym", "fitness": "gym", "workout": "gym", "yoga": "gym",
    "coaching": "coaching", "tuition": "coaching", "classes": "coaching",
    "institute": "coaching", "academy": "coaching", "school": "coaching",
}

BIZ_CHOOSE = (
    "Namaste! 🙏 Main SmartGahr Demo Assistant hoon — ye bot bilkul "
    "aapke business ke liye aise hi chalega.\n"
    "\n"
    "Apna business type choose karo (number likho):\n"
    "1️⃣ Tiffin Service\n"
    "2️⃣ Bakery / Cake Shop\n"
    "3️⃣ Salon / Parlour\n"
    "4️⃣ Gym / Fitness\n"
    "5️⃣ Coaching / Tuition\n"
    "\n"
    "Phir poochho: menu • price • timing • delivery/booking • offer\n"
    "🔥 Ya poora order demo: /tiffin /bakery /salon /gym /coaching"
)

# Shared sample answers (flavor per industry where it matters)
_BIZ_COMMON = {
    "address": "📍 ADDRESS (sample):\n[Aapka shop/branch address] + Google Maps auto-share bhi hota hai.",
    "contact": "📞 CONTACT (sample):\n+91 XXXXX XXXXX\nYa yahin WhatsApp pe message bhi kar sakte hain!",
    "who": ("Meri naam: SmartGahr Demo Assistant 🤖\n"
            "Ye bot aapke business ke liye EXACTLY aise hi chalega — "
            "bas aapka business naam, menu/services aur number daal denge. "
            "Customer poochhega = turant jawab! 😊"),
}

BIZ_PROFILES = {
    "tiffin": dict(_BIZ_COMMON,
        greet=("Namaste! 🍱 Main aapke tiffin service ka automated assistant hoon — "
               'in sabka 2 second me jawab deta hoon:\n\n'
               '• "aaj ka menu kya hai"\n• "price kitna hai"\n'
               '• "delivery kab hoti hai"\n• "timing kya hai"\n\n'
               "Koi bhi poochho — turant jawab! 😊"),
        menu=("🍱 AAJ KA MENU (sample):\n"
              "• Dal Tadka + Rice + Roti (4) — ₹80\n"
              "• Chole Bhature + Salad — ₹90\n"
              "• Rajma Chawal + Raita — ₹85\n"
              "• Paneer Sabzi + Roti (3) — ₹110\n\n"
              "✅ Fresh banaya • 🚚 home delivery available"),
        price=("💰 PRICE LIST (sample):\n"
               "• Lunch thali — ₹80\n• Dinner thali — ₹85\n"
               "• Weekly plan (12 meals) — ₹950\n• Monthly plan (30 meals) — ₹2,400\n\n"
               "Monthly plan sabse sasta padta hai! 🎯"),
        delivery=("🚚 DELIVERY (sample):\n"
                  "• Subah 9–12 • Dopahar 12–4 • Shaam 4–8\n"
                  "• 4 km radius = FREE delivery\n• Minimum order ₹150"),
        timing="🕐 TIMING (sample):\nMonday–Sunday: 8 AM – 10 PM\nOrder 30 min pehle dein — fresh banega! 👍",
        order=("✅ ORDER ke liye bas batao: kya chahiye + kitne logon ke liye + kab delivery.\n"
               "Confirm = turant reply aayega!\n(Tiffin ke liye /tiffin = full order demo)"),
        offer="🎉 OFFER (sample): Pehle month 10% OFF — code WELCOME10 🎉",
    ),
    "bakery": dict(_BIZ_COMMON,
        greet=("Namaste! 🍰 Main aapke bakery ka automated assistant hoon — "
               'flavour, price aur delivery sab yahin 2 second me:\n\n'
               '• "cake ka menu kya hai"\n• "price kitna hai"\n'
               '• "delivery kab milega"\n• "timing kya hai"\n\n'
               "Koi bhi poochho — turant jawab! 😊"),
        menu=("🍰 SAMPLE MENU:\n"
              "• Black Forest Cake 1kg — ₹699\n• Red Velvet Cake 1kg — ₹749\n"
              "• Choco Truffle Cake 1kg — ₹649\n• Pineapple Pastry 6 pcs — ₹420\n"
              "• Cupcakes Box 12 pcs — ₹540\n\n✅ Fresh bake on order"),
        price=("💰 PRICE LIST (sample):\n"
               "• Eggless cake 1kg — ₹649 se\n• Designer/theme cake — ₹1,299 se\n"
               "• Pastry box (6) — ₹420\n\n✅ Fair price — fake MRP nahi"),
        delivery=("🚚 DELIVERY (sample):\n"
                  "• Same-day delivery (order till 6 PM)\n"
                  "• Slots: Subah 10–1 • Dopahar 1–5 • Shaam 5–9\n"
                  "• 5 km free delivery"),
        timing="🕐 TIMING (sample):\nMon–Sun: 9 AM – 9 PM\nAdvance order = better slot! 👍",
        order=("✅ ORDER: flavour + kg + date batao — bot turant confirm karega.\n"
               "(/bakery = pura step-by-step order demo)"),
        offer="🎉 OFFER (sample): Pehla order 10% OFF — code WELCOME10 🎉",
    ),
    "salon": dict(_BIZ_COMMON,
        greet=("Namaste! 💇 Main aapke salon ka automated assistant hoon — "
               'services, price aur appointment sab yahin:\n\n'
               '• "services kya kya hain"\n• "price kitna hai"\n'
               '• "appointment kab hai"\n• "timing kya hai"\n\n'
               "Koi bhi poochho — turant jawab! 😊"),
        menu=("💇 SERVICES (sample):\n"
              "• Gents Haircut + Beard Trim — ₹249\n• Ladies Haircut + Blow Dry — ₹599\n"
              "• Facial Cleanup — ₹899\n• Bridal Makeup Trial — ₹2,499\n"
              "• Hair Spa + Keratin — ₹1,799"),
        price=("💰 RATE CARD (sample):\n"
               "• Haircut (Gents) — ₹249\n• Facial Cleanup — ₹899\n"
               "• Hair Spa — ₹1,799\n• Bridal Makeup — ₹2,499\n\n"
               "✅ Transparent rate card — customer ko pehle pata"),
        delivery=("📅 APPOINTMENT (sample):\n"
                  "• Slot bolo: jaise \"Kal 11 AM\"\n• Bot turant confirm karega\n"
                  "• Walk-in se pehle book = wait nahi"),
        timing="🕐 TIMING (sample):\nTue–Sun: 10 AM – 8 PM (Mon band)\nApp slot pehle book karein 👍",
        order=("✅ BOOKING: service + naam + slot batao — confirm turant!\n"
               "(/salon = pura booking demo)"),
        offer="🎉 OFFER (sample): First visit flat ₹100 OFF 🎉",
    ),
    "gym": dict(_BIZ_COMMON,
        greet=("Namaste! 💪 Main aapke gym ka automated assistant hoon — "
               'plans, trial aur timing sab yahin:\n\n'
               '• "membership plan kya hai"\n• "price kitna hai"\n'
               '• "free trial kab hai"\n• "timing kya hai"\n\n'
               "Koi bhi poochho — turant jawab! 😊"),
        menu=("💪 FACILITIES (sample):\n"
              "• Cardio + Weights zone\n• CrossFit / functional area\n"
              "• Diet plan guidance\n• Personal trainer (3x/week)\n"
              "• Locker + shower"),
        price=("💰 MEMBERSHIP (sample):\n"
               "• Monthly — ₹1,200\n• Quarterly — ₹3,000\n"
               "• Annual — ₹9,999\n• Free trial class — ₹0\n\n"
               "Annual sabse sasta padta hai! 🎯"),
        delivery=("📅 FREE TRIAL (sample):\n"
                  "• \"Trial chahiye\" bolo — slot turant\n"
                  "• Kal subah 6 AM ya shaam 7 PM\n• Koi payment nahi pehle"),
        timing="🕐 TIMING (sample):\nMon–Sat: 5:30 AM – 10 PM\nSun: 7 AM – 1 PM",
        order=("✅ JOIN: plan + start date batao — bot confirm + payment info bhejega.\n"
               "(/gym = pura join demo)"),
        offer="🎉 OFFER (sample): New Year — 20% OFF annual + FREE diet plan 🎉",
    ),
    "coaching": dict(_BIZ_COMMON,
        greet=("Namaste! 📚 Main aapke coaching ka automated assistant hoon — "
               'admission, fees aur batch sab yahin:\n\n'
               '• "courses kya kya hain"\n• "fees kitna hai"\n'
               '• "admission kab tak hai"\n• "batch timing kya hai"\n\n'
               "Koi bhi poochho — turant jawab! 😊"),
        menu=("📚 COURSES (sample):\n"
              "• Class 6–10 (All subjects)\n• Commerce 11–12 + Accounts\n"
              "• Competitive + Foundation batches\n• Online + Offline dono"),
        price=("💰 FEES (sample):\n"
               "• Class 6–8 — ₹700/mo\n• Class 9–10 — ₹900/mo\n"
               "• Commerce 11–12 — ₹1,200/mo\n• Scholarship test — FREE\n\n"
               "1 saal ka advance = 1 month FREE 🎯"),
        delivery=("📅 ADMISSION / BATCH (sample):\n"
                  "• \"Admission lena hai\" bolo — seat turant confirm\n"
                  "• Batch: Subah 7–10 • Shaam 4–7\n• Demo class FREE"),
        timing="🕐 TIMING (sample):\nMon–Sat: 8 AM – 8 PM (Sun band)\nBatch: subah 7–10 · shaam 4–7",
        order=("✅ ADMISSION: class + naam + number batao — bot confirm karega.\n"
               "(/coaching = pura admission demo)"),
        offer="🎉 OFFER (sample): Admission 26-27 — FREE scholarship test + 10% early-bird 🎉",
    ),
}

# Keyword -> profile key (ORDER matters: pehle wala jeetega)
BIZ_KEYS = [
    ("menu", ("menu", "aaj ka", "kya banaya", "special kya", "khaana kya", "khana kya",
              "aaj kya", "services", "service list", "kya kya milta", "facilities",
              "courses", "syllabus", "classes kya")),
    ("price", ("price", "kitna", "rate", "charges", "fee", "fees", "cost", "padta hai",
               "pricing", "kitne ka", "membership", "plan kya", "plans kya")),
    ("delivery", ("deliver", "delivery", "pahunch", "kab tak aayega", "appointment",
                  "booking", "book karna", "slot", "trial", "seat", "batch kab",
                  "admission")),
    ("timing", ("timing", "open", "khula", "close", "band kab", "hours", "kab tak",
                "kab se", "kab chalu")),
    ("address", ("address", "kahan par", "location", "map", "branch", "kidhar")),
    ("contact", ("contact", "phone", "number", "call kar", "whatsapp number")),
    ("order", ("order", "book ", "lagana hai", "chahiye", "lena hai", "lena ho",
               "admission", "join", "enroll", "register", "subscribe")),
    ("offer", ("offer", "discount", "sasta", "coupon", "promo", "free trial",
               "scholarship", "cashback")),
    ("who", ("kaun ho", "who are you", "bot ho", "aap kya ho", "tum kya ho",
             "kya karte ho", "tumhara naam", "aapka naam", "kya naam", "naam kya")),
]


def _pick_biz(low):
    """Message se business type guess karo (number ya keyword)."""
    s = (low or "").strip().lower()
    if s in BIZ_DIGITS:
        return BIZ_DIGITS[s]
    for alias, kind in BIZ_ALIASES.items():
        if alias in s:
            return kind
    return None


def _match_biz_key(low):
    for key, kws in BIZ_KEYS:
        if any(k in low for k in kws):
            return key
    return None


def _biz_selected_reply(kind):
    label = BIZ_LABELS[kind]
    cmds = {"tiffin": "/tiffin", "bakery": "/bakery", "salon": "/salon",
            "gym": "/gym", "coaching": "/coaching"}
    return (
        f"{label} select ho gaya ✅\n"
        "\n"
        "Ab poochho:\n"
        "• menu / services kya hain\n"
        "• price / fees kitna hai\n"
        "• timing kab hai\n"
        "• delivery / booking / admission kaise\n"
        "• offer kya hai\n"
        "\n"
        f"🔥 Ya poora order demo: {cmds[kind]}"
    )


def reply_natural(text, chat_id=None):
    """Universal demo answers — BIZ_STATE ke hisaab se industry-specific reply.
    chat_id=None pe default = chooser (stateless callers safe)."""
    low = (text or "").strip().lower()
    if not low:
        return None
    words = low.replace("?", " ").replace("!", " ").replace(",", " ").split()

    # bare number = business selection (always allowed, switch bhi kar sakte ho)
    if low in BIZ_DIGITS:
        kind = BIZ_DIGITS[low]
        if chat_id is not None:
            BIZ_STATE[chat_id] = kind
        return _biz_selected_reply(kind)

    kind = BIZ_STATE.get(chat_id) if chat_id is not None else None

    # no selection = pehle choose karwao (greeting bhi isi pe)
    if kind is None:
        if set(words) & {"change", "badlo", "dusra", "wapas"}:
            return BIZ_CHOOSE
        # keyword se direct pick (jaise "salon business hai") — sirf jab sawaal na ho
        if "?" not in low and len(low) <= 30:
            pick = _pick_biz(low)
            if pick:
                if chat_id is not None:
                    BIZ_STATE[chat_id] = pick
                return _biz_selected_reply(pick)
        if set(words) & {"hi", "hii", "hello", "hey", "yo", "namaste", "namaskar", "salam"}:
            return BIZ_CHOOSE
        return BIZ_CHOOSE

    # selection ke baad: switch ya QA
    if set(words) & {"change", "badlo", "dusra", "wapas"}:
        if chat_id is not None:
            BIZ_STATE.pop(chat_id, None)
        return BIZ_CHOOSE
    prof = BIZ_PROFILES[kind]
    if set(words) & {"hi", "hii", "hello", "hey", "yo", "namaste", "namaskar", "salam"}:
        return prof["greet"]
    key = _match_biz_key(low)
    if key:
        return prof[key]
    return (
        f"🤔 Samajh nahi aaya — {BIZ_LABELS[kind]} ke liye ye poochh sakte ho:\n\n"
        '• "menu kya hai"  • "price kitna hai"\n'
        '• "timing kya hai"  • "booking kaise hogi"\n'
        '• "offer kya hai"\n\n'
        "Ya /start = business badlo."
    )


# ---------------- local-business demo (Track A Touch-2) ----------------

DEMO_STATE = {}          # chat_id -> {step, item, qty, date, slot, kind}
DEMO_KINDS = {
    "tiffin":    "🍱 Tiffin — Demo Order",
    "bakery":    "🍰 Bakery — Cake Demo Order",
    "salon":     "💇 Salon — Service Demo Order",
    "gym":       "💪 Gym — Demo Join",
    "coaching":  "📚 Coaching — Demo Admission",
}
DEMO_ITEMS = {
    "tiffin": [
        "Dal Tadka + Roti (4) — ₹80",
        "Chole Bhature + Salad — ₹90",
        "Rajma Chawal + Raita — ₹85",
        "Paneer Sabzi + Roti (3) — ₹110",
        "Weekly plan (12 meals) — ₹950",
    ],
    "bakery": [
        "Black Forest Cake 1kg (₹699)",
        "Red Velvet Cake 1kg (₹749)",
        "Choco Truffle Cake 1kg (₹649)",
        "Pineapple Pastry 6 pcs (₹420)",
        "Cupcakes Box 12 pcs (₹540)",
    ],
    "salon": [
        "Gents Haircut + Beard Trim (₹249)",
        "Ladies Haircut + Blow Dry (₹599)",
        "Facial Cleanup (₹899)",
        "Bridal Makeup Trial (₹2,499)",
        "Hair Spa + Keratin (₹1,799)",
    ],
    "gym": [
        "Quarterly Membership (₹3,000)",
        "Annual Membership (₹9,999)",
        "Personal Trainer 12 sessions (₹4,500)",
        "Diet Plan Add-on (₹999)",
        "Free Trial Class (₹0)",
    ],
    "coaching": [
        "Class 9–10 Maths+Science (₹900/mo)",
        "Commerce 11–12 Accounts (₹1,200/mo)",
        "Class 6–8 All subjects (₹700/mo)",
        "Foundation Course (₹1,500/mo)",
        "Scholarship Test (FREE)",
    ],
}

# Static delivery slots (no external deps — just text)
DELIVERY_DATES = ["Aaj", "Kal", "Parso"]
DELIVERY_SLOTS = ["Subah 9–12", "Dopahar 12–4", "Shaam 4–8"]

def demo_menu(kind):
    """Step 0: biz type -> show sample items."""
    items = "\n".join(
        f"{i}. {n}" for i, n in enumerate(DEMO_ITEMS.get(kind, DEMO_ITEMS["salon"]), 1)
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
        "Setup me 1 din lagta hai — ₹1,999 one-time + ₹1,499/month.\n"
        "DM karo, kal tak live! 🚀"
    )

def demo_step(text, chat_id):
    """Step-by-step demo conversation. Returns reply text or None."""
    st = DEMO_STATE.get(chat_id)
    low = (text or "").strip()

    if low == "/cancel":
        DEMO_STATE.pop(chat_id, None)
        return "❌ Demo cancel ho gaya. /tiffin /bakery /salon /gym /coaching se naye shuru kar sakte ho."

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
    """/tiffin /bakery /salon /gym /coaching -> start demo flow."""
    low = (text or "").strip().lower().strip("/")
    kind = low if low in DEMO_KINDS else None
    if kind is None:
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
                    r = reply_natural(text, chat)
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
