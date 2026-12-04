from datetime import datetime, timezone
import os
import re
import urllib.request

NTFY_TOPIC = os.environ["NTFY_TOPIC"]
JINA_API_KEY = os.environ["JINA_API_KEY"]

# 1. Avengers: Doomsday (Dec 17, 2026) — Rakki + PVR Heritage RSL
DOOMSDAY_THEATERS = [
    (
        "Rakki Cinemas, Kelambakkam",
        "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261217",
    ),
    (
        "PVR Heritage RSL, ECR",
        "https://in.bookmyshow.com/cinemas/chennai/pvr-heritage-rsl-ecr-chennai/buytickets/PVHR/20261217",
    ),
]

# 2. One-time check: Ramayana (Monday, Dec 7, 2026)
RAMAYANA_URL = "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261207"
RAMAYANA_DONE_FILE = "ramayana_done.txt"

# 3. Unlisted new P[XL] theater watcher (PVR P[XL] at XB Mall, Velachery)
PVR_CHENNAI_LIST_URL = "https://in.bookmyshow.com/cinemas-list/pvr/chennai/pvr"
NEW_PXL_PATTERN = r"\bxb\b|xb\s*mall|padmavathy"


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


def fetch_page(target_url, keep_links=False):
    reader_url = f"https://r.jina.ai/{target_url}"
    req = urllib.request.Request(
        reader_url,
        headers={
            "Authorization": f"Bearer {JINA_API_KEY}",
            "User-Agent": "Mozilla/5.0",
            "X-Retain-Images": "none",
            "X-Remove-Selector": "header, nav, footer",
            "X-Retain-Links": "all" if keep_links else "text",
        },
    )
    page = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")
    print(f"  -> Fetched ~{len(page) // 4} est. tokens ({len(page)} chars)")
    return page


def get_markdown_body(full_page):
    marker = "Markdown Content:"
    idx = full_page.find(marker)
    return full_page[idx + len(marker) :] if idx != -1 else full_page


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


# ---------------------------------------------------------
# 1. AVENGERS: DOOMSDAY (Dec 17, 2026) — Rakki + PVR Heritage RSL
# ---------------------------------------------------------
for theater_name, theater_url in DOOMSDAY_THEATERS:
    print(f"Checking {theater_name} for Avengers: Doomsday (Dec 17, 2026)...")
    try:
        full_page = fetch_page(theater_url, keep_links=False)
        body = strip_bookmyshow_footer(get_markdown_body(full_page))

        idx = body.lower().find("doomsday")
        if idx != -1:
            snippet = body[max(0, idx - 60) : idx + 120].replace("\n", " ")
            print(f"DOOMSDAY MATCH FOUND at {theater_name}! Snippet: {snippet}")
            ring_phone(
                f"DOOMSDAY OPEN - {theater_name.upper()}!",
                f"Avengers: Doomsday tickets are LIVE at {theater_name} (Dec 17)! Tap to book.",
                theater_url,
            )
        else:
            print(f"Doomsday not open at {theater_name} yet (footer ignored).")
    except Exception as e:
        print(f"Doomsday check error for {theater_name} (will retry next cycle): {e}")


# ---------------------------------------------------------
# 2. NEW UNLISTED PVR P[XL] WATCHER — Runs once per hour to save tokens
# ---------------------------------------------------------
if datetime.now(timezone.utc).minute < 15:
    print("Checking BookMyShow Chennai PVR list for new P[XL] theater (XB Mall, Velachery)...")
    try:
        full_page = fetch_page(PVR_CHENNAI_LIST_URL, keep_links=False)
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
    print("Skipping PVR P[XL] directory check this cycle (runs once per hour to save tokens).")


# ---------------------------------------------------------
# 3. ONE-TIME CHECK: Ramayana (Monday, Dec 7, 2026) — Rakki Cinemas
# ---------------------------------------------------------
if os.path.exists(RAMAYANA_DONE_FILE):
    print("Ramayana (Dec 7) was already found previously — skipping permanently.")
else:
    print("Checking Rakki Cinemas for Ramayana (Monday, Dec 7, 2026)...")
    try:
        full_page = fetch_page(RAMAYANA_URL, keep_links=True)
        ramayana_body = strip_bookmyshow_footer(get_markdown_body(full_page))

        live_date_links = sorted(set(re.findall(r"/rakk/(\d{8})", ramayana_body.lower())))
        print(f"Live clickable dates found on Rakki Cinemas: {live_date_links}")

        dec7_is_live = "20261207" in live_date_links
        movie_listed = "ramayana" in ramayana_body.lower()

        if dec7_is_live and movie_listed:
            print("RAMAYANA DEC 7 MATCH FOUND! Ringing phone and disabling this check permanently...")
            ring_phone(
                "RAMAYANA DEC 7 TICKETS OPEN!",
                "Ramayana tickets for Monday, Dec 7 are LIVE at Rakki Cinemas, Kelambakkam! Tap to book.",
                RAMAYANA_URL,
            )
            with open(RAMAYANA_DONE_FILE, "w") as f:
                f.write("found\n")
        else:
            print(
                f"Ramayana not open for Mon Dec 7 yet (dec7_is_live={dec7_is_live}, movie_listed={movie_listed})."
            )
    except Exception as e:
        print(f"Ramayana check error (will retry next cycle): {e}")
