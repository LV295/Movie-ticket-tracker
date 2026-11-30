import os
import time
import urllib.request

# Pre-configured for Avengers: Doomsday at Rakki Cinemas, Kelambakkam (Dec 17, 2026)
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

start_time = time.time()
MAX_SECONDS = 15 * 60  # Runs continuously for 15 minutes (900 seconds)

print("Starting 15-minute watch for Avengers: Doomsday at Rakki Cinemas, Kelambakkam...")
while time.time() - start_time < MAX_SECONDS:
    try:
        req = urllib.request.Request(READER_URL, headers={"User-Agent": "Mozilla/5.0"})
        page_text = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", errors="ignore")

        if MOVIE_KEYWORD.lower() in page_text.lower():
            print("Match found! Ringing phone...")
            ring_phone("Avengers: Doomsday tickets are LIVE at Rakki Cinemas, Kelambakkam! Tap to book.")
            break
        else:
            print("Not listed at Rakki Cinemas yet. Checking again in 45 seconds...")
    except Exception as e:
        print(f"Temporary check error: {e}")

    time.sleep(45)

print("15-minute session finished.")
