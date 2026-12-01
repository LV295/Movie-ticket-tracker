import json
import os
import re
import urllib.request

INSTA_HANDLE = "rakkicinemas"
SOURCES = [
    f"https://r.jina.ai/https://www.instagram.com/{INSTA_HANDLE}/",
    f"https://r.jina.ai/https://imginn.com/{INSTA_HANDLE}/",
]
STATE_FILE = "seen_posts.json"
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

def fetch_post_ids():
    for url in SOURCES:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            text = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", errors="ignore")
            # Match both standard posts (/p/) and Reels (/reel/)
            matches = re.findall(r"/(p|reel)/([A-Za-z0-9_-]+)/", text)
            # Deduplicate while preserving order
            unique_posts = list(dict.fromkeys([f"{kind}/{code}" for kind, code in matches]))
            if unique_posts:
                print(f"Loaded {len(unique_posts)} posts/reels from {url}")
                return unique_posts
        except Exception as e:
            print(f"Source failed ({url}): {e}")
    return []

current_posts = fetch_post_ids()
if not current_posts:
    print("All Instagram sources blocked/unavailable this cycle. Will retry next run.")
    exit(0)

seen_posts = []
if os.path.exists(STATE_FILE):
    with open(STATE_FILE, "r") as f:
        seen_posts = json.load(f)

if not seen_posts:
    print(f"Baseline saved with {len(current_posts)} existing posts/reels.")
    with open(STATE_FILE, "w") as f:
        json.dump(current_posts, f)
else:
    new_items = [p for p in current_posts if p not in seen_posts]
    if new_items:
        newest = new_items[0]
        post_url = f"https://www.instagram.com/{newest}/"
        print(f"NEW CONTENT DETECTED ({len(new_items)} new): {newest}! Ringing phone...")
        ring_phone(f"Rakki Cinemas posted {len(new_items)} new post(s) on Instagram! Tap to view.", post_url)
        # Keep the union of old + new IDs so pinned/unpinned shifts never re-trigger
        updated_seen = list(dict.fromkeys(new_items + seen_posts))[:50]
        with open(STATE_FILE, "w") as f:
            json.dump(updated_seen, f)
    else:
        print("No new posts or reels since last check.")
