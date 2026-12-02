import os
import re
import urllib.request

NTFY_TOPIC = os.environ["NTFY_TOPIC"]
JINA_API_KEY = os.environ["JINA_API_KEY"]

DOOMSDAY_URL = "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261217"
RAMAYANA_URL = "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261207"
RAMAYANA_DONE_FILE = "ramayana_done.txt"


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


def fetch_page(target_url):
    reader_url = f"https://r.jina.ai/{target_url}"
    req = urllib.request.Request(
        reader_url,
        headers={
            "Authorization": f"Bearer {JINA_API_KEY}",
            "User-Agent": "Mozilla/5.0",
        },
    )
    return urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")


def strip_bookmyshow_footer(text):
    lower_text = text.lower()
    footer_markers = [
        "cinemas in chennai",
        "top cinemas in chennai",
        "movies now showing",
        "upcoming movies",
    ]
    cut_positions = [
        lower_text.find(marker)
        for marker in footer_markers
        if lower_text.find(marker) > 300
    ]
    if cut_positions:
        return text[: min(cut_positions)]
    return text


def url_source_matches_date(full_page, target_date):
    for line in full_page.splitlines()[:10]:
        if line.lower().startswith("url source:"):
            return target_date in line
    return True


# ---------------------------------------------------------
# 1. EXISTING LOGIC: Avengers: Doomsday (Dec 17, 2026)
# ---------------------------------------------------------
print("Checking Rakki Cinemas for Avengers: Doomsday (Dec 17, 2026)...")
try:
    full_page = fetch_page(DOOMSDAY_URL)
    showtimes_only = strip_bookmyshow_footer(full_page)
    idx = showtimes_only.lower().find("doomsday")

    if idx != -1:
        snippet = showtimes_only[max(0, idx - 60) : idx + 120].replace("\n", " ")
        print(f"DOOMSDAY MATCH FOUND! Snippet: {snippet}")
        ring_phone(
            "DOOMSDAY TICKETS OPEN!",
            "Avengers: Doomsday tickets are LIVE at Rakki Cinemas, Kelambakkam (Dec 17)! Tap to book.",
            DOOMSDAY_URL,
        )
    else:
        print("Doomsday not open at Rakki Cinemas yet (footer ignored).")
except Exception as e:
    print(f"Doomsday check error (will retry next cycle): {e}")


# ---------------------------------------------------------
# 2. NEW ONE-TIME LOGIC: Ramayana (Monday, Dec 7, 2026)
# ---------------------------------------------------------
if os.path.exists(RAMAYANA_DONE_FILE):
    print("Ramayana (Dec 7) was already found previously — skipping permanently.")
else:
    print("Checking Rakki Cinemas for Ramayana (Monday, Dec 7, 2026)...")
    try:
        full_page = fetch_page(RAMAYANA_URL)
        showtimes_only = strip_bookmyshow_footer(full_page)

        # Verify BookMyShow actually loaded Mon Dec 7 (not falling back to today's schedule)
        date_is_open = url_source_matches_date(full_page, "20261207") and bool(
            re.search(r"mon[\s\W]*0?7[\s\W]*dec", showtimes_only, re.IGNORECASE)
        )
        movie_listed = "ramayana" in showtimes_only.lower()

        if date_is_open and movie_listed:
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
                f"Ramayana not open for Mon Dec 7 yet (date_is_open={date_is_open}, movie_listed={movie_listed})."
            )
    except Exception as e:
        print(f"Ramayana check error (will retry next cycle): {e}")
