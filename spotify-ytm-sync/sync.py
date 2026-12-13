import csv
import io
import os
import re
import sys
import time
import unicodedata
from typing import Any

import requests
from ytmusicapi import OAuthCredentials, YTMusic

CHARTS = {
    "global": {
        "title": "Spotify Top 50 – Global",
        "url": "https://charts.spotify.com/charts/view/regional-global-daily/latest/download",
        "playlist_env": "YTM_GLOBAL_PLAYLIST_ID",
    },
    "bulgaria": {
        "title": "Spotify Top 50 – Bulgaria",
        "url": "https://charts.spotify.com/charts/view/regional-bg-daily/latest/download",
        "playlist_env": "YTM_BULGARIA_PLAYLIST_ID",
    },
}


def norm(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(c for c in value if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


def load_chart(key: str) -> list[dict[str, str]]:
    response = requests.get(CHARTS[key]["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    response.raise_for_status()
    rows = list(csv.DictReader(io.StringIO(response.content.decode("utf-8-sig"))))
    if not rows:
        raise RuntimeError(f"No chart rows returned for {key}; refusing to modify playlists.")
    rows.sort(key=lambda row: int(row.get("Position") or 999999))
    return rows[:50]


def chart_track(row: dict[str, str]) -> tuple[str, str]:
    title = (row.get("Track Name") or row.get("Track") or "").strip()
    artist = (row.get("Artist") or "").strip()
    if not title or not artist:
        raise ValueError(f"Unexpected Spotify CSV row: {row}")
    return title, artist


def choose_match(yt: YTMusic, title: str, artist: str) -> dict[str, Any] | None:
    results = yt.search(f"{title} {artist}", filter="songs", limit=8)
    wanted_title, wanted_artist = norm(title), norm(artist)
    candidates = []
    for item in results or []:
        video_id = item.get("videoId")
        if not video_id:
            continue
        result_title = norm(item.get("title", ""))
        result_artists = norm(" ".join(a.get("name", "") for a in item.get("artists", []) or []))
        title_score = 2 if result_title == wanted_title else (1 if wanted_title in result_title or result_title in wanted_title else 0)
        artist_score = 2 if wanted_artist == result_artists else (1 if wanted_artist in result_artists or result_artists in wanted_artist else 0)
        candidates.append((title_score + artist_score, item))
    if not candidates:
        return None
    candidates.sort(key=lambda pair: pair[0], reverse=True)
    best_score, best_item = candidates[0]
    best_title = norm(best_item.get("title", ""))
    best_artists = norm(" ".join(a.get("name", "") for a in best_item.get("artists", []) or []))
    title_ok = wanted_title == best_title or wanted_title in best_title or best_title in wanted_title
    artist_ok = wanted_artist in best_artists or best_artists in wanted_artist
    if not title_ok or not artist_ok or best_score < 2:
        return None
    return best_item


def sync_one(yt: YTMusic, key: str) -> None:
    config = CHARTS[key]
    playlist_id = os.environ.get(config["playlist_env"], "").strip()
    if not playlist_id:
        raise RuntimeError(f"Missing GitHub variable {config['playlist_env']}.")

    rows = load_chart(key)
    matches: list[str] = []
    unmatched: list[str] = []
    for position, row in enumerate(rows, start=1):
        title, artist = chart_track(row)
        result = choose_match(yt, title, artist)
        if result:
            matches.append(result["videoId"])
            print(f"{key}: matched #{position}: {title} — {artist}")
        else:
            unmatched.append(f"#{position} {title} — {artist}")
            print(f"{key}: UNMATCHED #{position}: {title} — {artist}")
        time.sleep(0.25)

    if len(matches) < 40:
        raise RuntimeError(f"{key}: only {len(matches)}/50 tracks matched. Playlist left untouched. Unmatched: {unmatched}")
    matches = list(dict.fromkeys(matches))

    current = yt.get_playlist(playlist_id, limit=1000)
    old_items = [
        {"videoId": item["videoId"], "setVideoId": item["setVideoId"]}
        for item in (current.get("tracks") or [])
        if item.get("videoId") and item.get("setVideoId")
    ]
    if old_items:
        result = yt.remove_playlist_items(playlist_id, old_items)
        if isinstance(result, dict) and result.get("status") not in (None, "STATUS_SUCCEEDED"):
            raise RuntimeError(f"Could not clear {config['title']}: {result}")

    add_result = yt.add_playlist_items(playlist_id, matches, duplicates=False)
    if isinstance(add_result, dict) and add_result.get("status") not in (None, "STATUS_SUCCEEDED"):
        raise RuntimeError(f"Could not populate {config['title']}: {add_result}")

    print(f"UPDATED {config['title']}: {len(matches)} matched tracks in Spotify chart order.")
    if unmatched:
        print("Unmatched Spotify entries (not substituted):")
        for item in unmatched:
            print(f"  {item}")


def main() -> None:
    oauth_json = os.environ.get("YTM_OAUTH_JSON")
    client_id = os.environ.get("YTM_OAUTH_CLIENT_ID")
    client_secret = os.environ.get("YTM_OAUTH_CLIENT_SECRET")
    if not all((oauth_json, client_id, client_secret)):
        raise RuntimeError("Set YTM_OAUTH_JSON, YTM_OAUTH_CLIENT_ID and YTM_OAUTH_CLIENT_SECRET.")
    with open("oauth.json", "w", encoding="utf-8") as handle:
        handle.write(oauth_json)
    yt = YTMusic("oauth.json", oauth_credentials=OAuthCredentials(client_id=client_id, client_secret=client_secret))
    for key in ("global", "bulgaria"):
        sync_one(yt, key)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
