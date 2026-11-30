import os
import urllib.request

# Tracks Avengers: Doomsday at Rakki Cinemas, Kelambakkam (Dec 17, 2026)
TRACK_URL = "https://in.bookmyshow.com/cinemas/chennai/rakki-cinemas-omr-kelambakkam/buytickets/RAKK/20261217"
MOVIE_KEYWORD = "Doomsday"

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

print("Checking Rakki Cinemas, Kelambakkam for Avengers: Doomsday...")
try:
    req = urllib.request.Request(READER_URL, headers={"User-Agent": "Mozilla/5.0"})
    page_text = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")

    if MOVIE_KEYWORD.lower() in page_text.lower():
        print("MATCH FOUND! Ringing phone now...")
        ring_phone("Avengers: Doomsday tickets are LIVE at Rakki Cinemas, Kelambakkam! Tap to book.")
    else:
        print("Not open yet. Will check again in 15 minutes.")
except Exception as e:
    print(f"Check error (will retry next cycle): {e}")
