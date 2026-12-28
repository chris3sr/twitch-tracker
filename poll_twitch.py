#!/usr/bin/env python3
"""Take one snapshot of live viewership for a few Twitch categories and append it to a CSV.

Run every 15 minutes by collect.sh (see .github/workflows/poll.yml). Needs two environment variables
from a Twitch app (https://dev.twitch.tv/console/apps): TWITCH_CLIENT_ID, TWITCH_CLIENT_SECRET.
Standard library only.
"""
import csv
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

# Twitch category name -> category (game) id. Add more lines to track more categories.
CATEGORIES = {
    "Software and Game Development": "1469308723",
    "World of Warcraft": "18122",
}

OUTPUT = os.environ.get("OUTPUT_CSV", "data/snapshots.csv")
FIELDS = ["timestamp_utc", "category", "viewers", "channels", "top5_viewers", "median_viewers"]
MAX_PAGES = 100  # 100 x 100 streams; far above what these categories need


def request_json(url, headers=None, data=None):
    req = urllib.request.Request(url, headers=headers or {}, data=data)
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as err:
            if err.code == 429 or err.code >= 500:
                time.sleep(2 ** attempt)
                continue
            detail = err.read().decode("utf-8", "replace")[:300]
            sys.exit(f"Twitch answered {err.code} for {url.split('?')[0]}: {detail}")
        except urllib.error.URLError:
            time.sleep(2 ** attempt)
    raise RuntimeError(f"Gave up after retries: {url}")


def app_token(client_id, client_secret):
    body = urllib.parse.urlencode({
        "client_id": client_id,
        "client_secret": client_secret,
        "grant_type": "client_credentials",
    }).encode()
    return request_json("https://id.twitch.tv/oauth2/token", data=body)["access_token"]


def live_viewer_counts(game_id, headers):
    """Viewer count of every live stream in a category (deduplicated by stream id)."""
    counts, cursor = {}, None
    for _ in range(MAX_PAGES):
        params = {"game_id": game_id, "first": 100, "type": "live"}
        if cursor:
            params["after"] = cursor
        page = request_json("https://api.twitch.tv/helix/streams?" + urllib.parse.urlencode(params), headers)
        streams = page.get("data", [])
        for s in streams:
            counts[s["id"]] = s["viewer_count"]
        cursor = page.get("pagination", {}).get("cursor")
        if not streams or not cursor:
            break
    return list(counts.values())


def summarise(category, counts, stamp):
    ranked = sorted(counts, reverse=True)
    return {
        "timestamp_utc": stamp,
        "category": category,
        "viewers": sum(ranked),
        "channels": len(ranked),
        "top5_viewers": sum(ranked[:5]),
        "median_viewers": statistics.median(ranked) if ranked else 0,
    }


def main():
    client_id = os.environ.get("TWITCH_CLIENT_ID")
    client_secret = os.environ.get("TWITCH_CLIENT_SECRET")
    if not client_id or not client_secret:
        sys.exit("Set TWITCH_CLIENT_ID and TWITCH_CLIENT_SECRET.")

    headers = {"Client-Id": client_id, "Authorization": f"Bearer {app_token(client_id, client_secret)}"}
    stamp = datetime.now(timezone.utc).replace(second=0, microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
    rows = [summarise(name, live_viewer_counts(gid, headers), stamp) for name, gid in CATEGORIES.items()]

    os.makedirs(os.path.dirname(OUTPUT) or ".", exist_ok=True)
    new_file = not os.path.exists(OUTPUT) or os.path.getsize(OUTPUT) == 0
    with open(OUTPUT, "a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        writer.writerows(rows)
    for r in rows:
        print(f"{r['category']}: {r['viewers']} viewers / {r['channels']} channels")


if __name__ == "__main__":
    main()
