from datetime import datetime, timedelta, timezone
import os
import re
import urllib.error
import urllib.request

NTFY_TOPIC = os.environ["NTFY_TOPIC"]
JINA_API_KEY = os.environ["JINA_API_KEY"]

# Current time in IST (UTC+5:30)
IST = timezone(timedelta(hours=5, minutes=30))
now_ist = datetime.now(IST)

# Schedule windows (IST)
RAKKI_DOOMSDAY_START = datetime(2026, 12, 8, 9, 0, tzinfo=IST)
IS_HOURLY_SLOT = now_ist.minute < 15  # Runs once per hour on the :00 IST cycle

# URLs & Patterns
RAKKI_DOOMSDAY_URL = "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261217"
PVR_CHENNAI_LIST_URL = "https://in.bookmyshow.com/cinemas-list/pvr/chennai/pvr"
NEW_PXL_PATTERN = r"\bxb\b|xb\s*mall|padmavath[iy]"

RAMAYANA_URL = "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261208"
RAMAYANA_DONE_FILE = "ramayana_done.txt"

BLOCK_PHRASES = [
    "just a moment",
    "attention required",
    "verify you are human",
    "access denied",
    "enable javascript and cookies",
    "sorry, you have been blocked",
]


def ring_phone(title, message, link):
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": title,
            "Priority": "urgent",
            "Tags": "rotating_light,ticket",
            "Click": link,
        },
    )
    urllib.request.urlopen(req, timeout=15)


def get_markdown_body(full_page):
    marker = "Markdown Content:"
    idx = full_page.find(marker)
    return full_page[idx + len(marker) :] if idx != -1 else full_page


def get_url_source(full_page):
    for line in full_page.splitlines()[:10]:
        if line.lower().startswith("url source:"):
            return line.split(":", 1)[1].strip()
    return ""


def looks_blocked_or_empty(full_page):
    body = get_markdown_body(full_page).strip()
    lower = full_page.lower()
    if len(body) < 1200:
        return True
    return any(phrase in lower for phrase in BLOCK_PHRASES)


def fetch_page(target_url, keep_links=False):
    reader_url = f"https://r.jina.ai/{target_url}"

    # 1. Free-tier token-saver headers (no X-Proxy / X-Engine / X-Remove-Selector)
    # 2. Bare minimal headers fallback (exact setup that worked earlier)
    attempts = [
        (
            "standard",
            {
                "Authorization": f"Bearer {JINA_API_KEY}",
                "User-Agent": "Mozilla/5.0",
                "X-No-Cache": "true",
                "X-Retain-Images": "none",
                "X-Retain-Links": "all" if keep_links else "text",
            },
        ),
        (
            "minimal",
            {
                "Authorization": f"Bearer {JINA_API_KEY}",
                "User-Agent": "Mozilla/5.0",
            },
        ),
    ]

    last_page = ""
    last_error = None

    for mode, headers in attempts:
        req = urllib.request.Request(reader_url, headers=headers)
        try:
            page = urllib.request.urlopen(req, timeout=35).read().decode("utf-8", errors="ignore")
            print(f"  -> [{mode}] Fetched ~{len(page) // 4} est. tokens ({len(page)} chars)")
            last_page = page

            if not looks_blocked_or_empty(page):
                return page

            preview = get_markdown_body(page).strip()[:250].replace("\n", " ")
            print(f"  -> WARNING: Short/blocked page in '{mode}' mode. Preview: {preview}")
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")[:300].replace("\n", " ")
            print(f"  -> [{mode}] HTTP {e.code} {e.reason}: {err_body}")
            last_error = e

    if last_page:
        return last_page
    if last_error:
        raise last_error
    return ""


def strip_bookmyshow_footer(text, extra_markers=None):
    lower_text = text.lower()
    footer_markers = [
        "cinemas in chennai",
        "top cinemas in chennai",
        "movies now showing",
        "upcoming movies",
    ]
    if extra_markers:
        footer_markers = extra_markers
    cut_positions = [
        lower_text.find(marker)
        for marker in footer_markers
        if lower_text.find(marker) > 300
    ]
    if cut_positions:
        return text[: min(cut_positions)]
    return text


print(f"Run started at: {now_ist.strftime('%Y-%m-%d %I:%M:%S %p IST')}")


# ---------------------------------------------------------
# 1. RAKKI CINEMAS — Avengers: Doomsday (Starts Dec 8, 9:00 AM IST)
# ---------------------------------------------------------
if now_ist >= RAKKI_DOOMSDAY_START:
    print("Checking Rakki Cinemas for Avengers: Doomsday (Dec 17, 2026)...")
    try:
        full_page = fetch_page(RAKKI_DOOMSDAY_URL, keep_links=False)
        if looks_blocked_or_empty(full_page):
            print("Rakki Doomsday check skipped — page was blocked/empty this cycle.")
        else:
            body = strip_bookmyshow_footer(get_markdown_body(full_page))
            idx = body.lower().find("doomsday")
            if idx != -1:
                snippet = body[max(0, idx - 60) : idx + 120].replace("\n", " ")
                print(f"DOOMSDAY MATCH FOUND at Rakki Cinemas! Snippet: {snippet}")
                ring_phone(
                    "DOOMSDAY OPEN - RAKKI CINEMAS!",
                    "Avengers: Doomsday tickets are LIVE at Rakki Cinemas, Kelambakkam (Dec 17)! Tap to book.",
                    RAKKI_DOOMSDAY_URL,
                )
            else:
                print("Doomsday not open at Rakki Cinemas yet (footer ignored).")
    except Exception as e:
        print(f"Doomsday check error for Rakki Cinemas (will retry next cycle): {e}")
else:
    print("Skipping Rakki Cinemas Doomsday check (starts Dec 8 at 9:00 AM IST).")


# ---------------------------------------------------------
# 2. NEW UNLISTED PVR P[XL] (XB Mall, Velachery) — Every 1 hour
# ---------------------------------------------------------
if IS_HOURLY_SLOT:
    print("Checking BookMyShow Chennai PVR list for new P[XL] theater (XB Mall, Velachery)...")
    try:
        full_page = fetch_page(PVR_CHENNAI_LIST_URL, keep_links=False)
        if looks_blocked_or_empty(full_page):
            print("XB Mall P[XL] check skipped — page was blocked/empty this cycle.")
        else:
            pvr_list_body = strip_bookmyshow_footer(
                get_markdown_body(full_page),
                extra_markers=["movies now showing", "upcoming movies", "countries"],
            )
            match = re.search(NEW_PXL_PATTERN, pvr_list_body, re.IGNORECASE)

            if match:
                print(f"NEW PVR P[XL] THEATER LISTED ON BOOKMYSHOW! Matched: {match.group(0)}")
                ring_phone(
                    "NEW PVR P[XL] LISTED!",
                    "PVR P[XL] (XB Mall, Velachery) just appeared on BookMyShow! Tap to check Doomsday shows.",
                    PVR_CHENNAI_LIST_URL,
                )
            else:
                print("New PVR P[XL] (XB Mall) is not listed on BookMyShow yet.")
    except Exception as e:
        print(f"New PVR P[XL] check error (will retry next cycle): {e}")
else:
    print(f"Skipping XB Mall P[XL] check (runs once per hour on :00 IST; current minute is :{now_ist.minute:02d}).")


# ---------------------------------------------------------
# 3. RAKKI CINEMAS — Ramayana One-Time Check (Tuesday, Dec 8, 2026)
# ---------------------------------------------------------
if os.path.exists(RAMAYANA_DONE_FILE):
    print("Ramayana (Dec 8) was already found previously — skipping permanently.")
else:
    print("Checking Rakki Cinemas for Ramayana (Tuesday, Dec 8, 2026)...")
    try:
        full_page = fetch_page(RAMAYANA_URL, keep_links=True)
        if looks_blocked_or_empty(full_page):
            print("Ramayana check skipped — page was blocked/empty this cycle.")
        else:
            url_source = get_url_source(full_page)
            ramayana_body = strip_bookmyshow_footer(get_markdown_body(full_page))

            live_date_links = sorted(set(re.findall(r"/rakk/(\d{8})", ramayana_body.lower())))
            print(f"  -> URL Source: {url_source}")
            print(f"  -> Live clickable dates found: {live_date_links}")

            if live_date_links:
                dec8_is_live = "20261208" in live_date_links
            else:
                dec8_is_live = ("20261208" in url_source) and bool(
                    re.search(r"tue[\s\W]*0?8[\s\W]*dec", ramayana_body, re.IGNORECASE)
                )

            movie_listed = "ramayana" in ramayana_body.lower()

            if dec8_is_live and movie_listed:
                print("RAMAYANA DEC 8 MATCH FOUND! Ringing phone and disabling this check permanently...")
                ring_phone(
                    "RAMAYANA DEC 8 TICKETS OPEN!",
                    "Ramayana tickets for Tuesday, Dec 8 are LIVE at Rakki Cinemas, Kelambakkam! Tap to book.",
                    RAMAYANA_URL,
                )
                with open(RAMAYANA_DONE_FILE, "w") as f:
                    f.write("found\n")
            else:
                print(
                    f"Ramayana not open for Tue Dec 8 yet (dec8_is_live={dec8_is_live}, movie_listed={movie_listed})."
                )
    except Exception as e:
        print(f"Ramayana check error (will retry next cycle): {e}")
