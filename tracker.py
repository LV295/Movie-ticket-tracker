import os
import urllib.request

# Tracks Avengers: Doomsday at Rakki Cinemas, Kelambakkam (Dec 17, 2026)
TRACK_URL = "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261217"
MOVIE_KEYWORD = "doomsday"

NTFY_TOPIC = os.environ["NTFY_TOPIC"]
READER_URL = f"https://r.jina.ai/{TRACK_URL}"

def ring_phone(message):
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": "DOOMSDAY TICKETS OPEN!",
            "Priority": "urgent",
            "Tags": "rotating_light,ticket",
            "Click": TRACK_URL,
        },
    )
    urllib.request.urlopen(req, timeout=15)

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

print("Checking Rakki Cinemas, Kelambakkam for Avengers: Doomsday...")
try:
    req = urllib.request.Request(READER_URL, headers={"User-Agent": "Mozilla/5.0"})
    full_page = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")

    # Ignore the bottom footer links and only inspect the actual theater showtimes section
    showtimes_only = strip_bookmyshow_footer(full_page)

    if MOVIE_KEYWORD in showtimes_only.lower():
        print("REAL MATCH FOUND in Rakki Cinemas showtimes! Ringing phone...")
        ring_phone("Avengers: Doomsday tickets are LIVE at Rakki Cinemas, Kelambakkam! Tap to book.")
    else:
        print("Not open at Rakki Cinemas yet (footer ignored). Will check again in 15 minutes.")
except Exception as e:
    print(f"Check error (will retry next cycle): {e}")
