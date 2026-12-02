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


def get_markdown_body(full_page):
    marker = "Markdown Content:"
    idx = full_page.find(marker)
    return full_page[idx + len(marker) :] if idx != -1 else full_page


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


# ---------------------------------------------------------
# 1. EXISTING LOGIC: Avengers: Doomsday (Dec 17, 2026)
# ---------------------------------------------------------
print("Checking Rakki Cinemas for Avengers: Doomsday (Dec 17, 2026)...")
doomsday_body = ""
try:
    full_page = fetch_page(DOOMSDAY_URL)
    doomsday_body = strip_bookmyshow_footer(get_markdown_body(full_page))
    idx = doomsday_body.lower().find("doomsday")

    if idx != -1:
        snippet = doomsday_body[max(0, idx - 60) : idx + 120].replace("\n", " ")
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
        ramayana_body = strip_bookmyshow_footer(get_markdown_body(full_page))

        # Check for actual clickable date links inside the page body (ignoring Jina's URL header)
        live_date_links = sorted(
            set(re.findall(r"/rakk/(\d{8})", (doomsday_body + "\n" + ramayana_body).lower()))
        )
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
