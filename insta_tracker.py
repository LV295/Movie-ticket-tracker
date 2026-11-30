import os
import re
import urllib.request

# Tracks @rakkicinemas public posts via mirror + Jina Reader
INSTA_HANDLE = "rakkicinemas"
MIRROR_URL = f"https://r.jina.ai/https://imginn.com/{INSTA_HANDLE}/"
INSTAGRAM_PROFILE = f"https://www.instagram.com/{INSTA_HANDLE}/"
STATE_FILE = "last_post.txt"
NTFY_TOPIC = os.environ["NTFY_TOPIC"]

def ring_phone(message, link):
    req = urllib.request.Request(
        f"https://ntfy.sh/{NTFY_TOPIC}",
        data=message.encode("utf-8"),
        headers={
            "Title": "NEW RAKKI CINEMAS POST!",
            "Priority": "urgent",
            "Tags": "rotating_light,camera",
            "Click": link,
        },
    )
    urllib.request.urlopen(req, timeout=15)

print(f"Checking @{INSTA_HANDLE} for new Instagram posts...")
try:
    req = urllib.request.Request(MIRROR_URL, headers={"User-Agent": "Mozilla/5.0"})
    page_text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="ignore")

    # Find all post shortcodes (e.g. /p/ABC123xyz/) on the profile page
    posts = re.findall(r"/p/([A-Za-z0-9_-]+)/", page_text)
    if not posts:
        print("Could not read posts right now (mirror busy). Will retry next cycle.")
        exit(0)

    latest_post = posts[0]
    post_url = f"https://www.instagram.com/p/{latest_post}/"

    previous_post = ""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            previous_post = f.read().strip()

    if previous_post == "":
        # First-ever run: save current latest post as baseline without ringing
        print(f"Baseline saved: {latest_post}. Will alert when a newer post appears.")
        with open(STATE_FILE, "w") as f:
            f.write(latest_post)
    elif latest_post != previous_post:
        print(f"NEW POST DETECTED: {latest_post}! Ringing phone...")
        ring_phone("Rakki Cinemas just posted on Instagram! Tap to view post.", post_url)
        with open(STATE_FILE, "w") as f:
            f.write(latest_post)
    else:
        print(f"No new posts yet (latest is still {latest_post}).")

except Exception as e:
    print(f"Check error (will retry next cycle): {e}")
