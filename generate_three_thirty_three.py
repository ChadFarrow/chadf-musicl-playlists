#!/usr/bin/env python3
"""
Generate the "3:33" musicL playlist: songs that are exactly 3 minutes and 33 seconds long.

Chad asked for it on 2026-12-18: "i want 3:33 only and can you make a playlist?". The length is the one
that the feed states (213 seconds), not a measurement of the audio.

The candidates are in state/3-33-songs.json. They come from a scan of every music feed in Podcast
Index. A run without --scan needs no key. It reads the candidates and keeps a song only when:

- Podcast Index holds it by feedGuid and itemGuid (the public boostmebitch route, as in
  generate_nate_johnivan.py), because that is how apps find a remoteItem, and gives its length as 213;
- its live feed answers, still has the item, and gives 213 seconds (or gives no length);
- its audio file answers.

A song that fails is left out and named in the output. It stays in the candidates, so it returns by
itself when it passes again. A song with no value block stays in (Chad's task, 2026-12-18).

One entry per song: copies are the same artist and title, or the same audio file, also when an artist
put the file up twice under two titles and addresses (JÄST "In The Thrill Of The Night", D.D.Jones "Rust"
and "Holy Water"). The file size alone proves nothing: two songs of one length and bitrate have the same
size. So the first 64 KB must be the same too. PREFERRED_FEEDS names
the copy to keep where Chad's rule "the artist's own feed" needs a person to decide. Otherwise the
newest feed (the highest Podcast Index feed id) wins.

Order: artists A to Z, but never more than 2 songs of one artist in a row. The first 2 songs of an
artist stand at the artist's place in the alphabet, and each next 2 stand an equal distance further
on, round the end of the list to its start. The same songs always give the same order.

The file name has no "-music-playlist", "-muic-playlist" or "-musicl-", and there is no
<podcast:txt purpose="source-feed">. With either one, the daily run of musicL-playlist-updater would take
the file for a show playlist and rebuild it.

THIS SCRIPT DOES NOT SUBMIT THE PLAYLIST TO PODCAST INDEX, and it sends no podping. Nothing runs it on a
schedule. A run takes about 5 minutes: it waits HOST_GAP seconds between two requests to one host.

Usage: python3 generate_three_thirty_three.py [--scan] [--art]

--scan  First read every music feed in Podcast Index again and write the candidates anew (about 400
        calls, 8 minutes more). It reads the Podcast Index key from the macOS Keychain, so it runs on
        the Mac mini only.
--art   Make the art again (needs Pillow and the macOS DIN Condensed font). The file name holds the
        start of the image's sha256, so new art gets a new URL: apps cache an image by its URL.
"""

import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from http.client import HTTPException
from xml.sax.saxutils import escape, quoteattr

import feed_urls
from generate_nate_johnivan import (
    ITUNES, OWNER_NPUB, PODCAST_GUID_NAMESPACE, PUBLISHER_FEED_GUID, PUBLISHER_FEED_URL, PUBLISHER_REL,
    RAW_DOCS, comment_text, podcast_index_answers, without_dates,
)
from user_agent import USER_AGENT

SECONDS = 213
NAME = "3-33-playlist"
OUTPUT_FILE = f"docs/{NAME}.xml"
CANDIDATES_FILE = "state/3-33-songs.json"
ART_PREFIX = f"docs/{NAME}-art"
FEED_URL = f"{RAW_DOCS}/{NAME}.xml"
# Files that name the art by hand. make_art() writes the new name into them.
ART_REFERENCES = ["docs/chadf-musicl-publisher.xml", "docs/index.html"]
ART_NAME_PATTERN = re.compile(re.escape(NAME) + r"-art-[0-9a-f]+\.png")
TITLE = "3:33"
DESCRIPTION = "Songs that are exactly 3 minutes and 33 seconds long."
LINK = "https://github.com/ChadFarrow/chadf-musicl-playlists"

MAX_IN_A_ROW = 2
MIN_SONGS = 150  # an outage must not empty the list
HOST_GAP = 1.1  # seconds between two requests to one host
WAVLAKE_GAP = 2  # Wavlake has a rate limit
ATTEMPTS = 3
AUDIO_SAMPLE = 65536  # bytes read from each audio file
TIMEOUT = 40

# Podcast Index feed ids, best first. A copy in one of these feeds wins over every other copy.
PREFERRED_FEEDS = [
    7621696,  # "Me In The Bath" by Crem Road: the artist's own feed, not the label's
    7620519,  # https://cremroad.com/rss/: the label's main feed. 7620878 and 7620879 are copies of it
]

PI_API = "https://api.podcastindex.org/api/1.0"
PI_FEEDS_PER_CALL = 25
PI_EPISODES_PER_CALL = 1000  # the API's maximum

_last_request = {}


def wait_for_host(url):
    host = urllib.parse.urlsplit(url).hostname or ""
    gap = WAVLAKE_GAP if host.endswith("wavlake.com") else HOST_GAP
    wait = _last_request.get(host, 0) + gap - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_request[host] = time.monotonic()


def request(url, headers=None, method="GET", limit=None):
    """(body, None), or (None, reason). Tries again when the host gave no clear answer."""
    reason = "no answer"
    for attempt in range(ATTEMPTS):
        if attempt:
            time.sleep(5 * attempt)
        try:
            wait_for_host(url)
            req = urllib.request.Request(url, method=method, headers={"User-Agent": USER_AGENT, **(headers or {})})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return (resp.read(limit) if limit else resp.read()), None
        except urllib.error.HTTPError as e:
            reason = f"HTTP {e.code}"
            if e.code not in (403, 408, 425, 429) and e.code < 500:
                break
        except (urllib.error.URLError, OSError, HTTPException, ValueError) as e:
            reason = str(getattr(e, "reason", e)) or type(e).__name__
    return None, reason


# ---------------------------------------------------------------- --scan: the candidates

def keychain(item):
    found = subprocess.run(["security", "find-generic-password", "-a", "shared", "-s", f"shared/{item}", "-w"],
                           capture_output=True, text=True)
    if found.returncode or not found.stdout.strip():
        sys.exit(f"The Keychain has no shared/{item}. Nothing written.")
    return found.stdout.strip()


def scan():
    """Every item of SECONDS seconds in the music feeds of Podcast Index, as candidates."""
    key, secret = keychain("podcast-index-key"), keychain("podcast-index-secret")

    def ask(path):
        stamp = str(int(time.time()))
        body, reason = request(PI_API + path, headers={
            "X-Auth-Key": key, "X-Auth-Date": stamp,
            "Authorization": hashlib.sha1((key + secret + stamp).encode()).hexdigest(),
        })
        if body is None:
            sys.exit(f"Podcast Index {path.split('?')[0]} failed ({reason}). Nothing written.")
        return json.loads(body)

    feeds = {f["id"]: f for f in ask("/podcasts/bymedium?medium=music&max=20000")["feeds"] if not f.get("dead")}
    # Calls of few enough feeds that all their episodes fit in one answer.
    calls, size = [[]], 0
    for feed_id in sorted(feeds):
        episodes = feeds[feed_id].get("episodeCount") or 1
        if calls[-1] and (len(calls[-1]) == PI_FEEDS_PER_CALL or size + episodes > PI_EPISODES_PER_CALL):
            calls.append([])
            size = 0
        calls[-1].append(feed_id)
        size += episodes
    print(f"Scanning {len(feeds)} music feeds in {len(calls)} calls")
    found, episodes = [], 0
    for ids in calls:
        items = ask(f"/episodes/byfeedid?id={','.join(map(str, ids))}&max={PI_EPISODES_PER_CALL}")["items"]
        episodes += len(items)
        for item in items:
            feed = feeds.get(item.get("feedId"))
            if item.get("duration") != SECONDS or feed is None:
                continue
            found.append({
                "artist": (feed.get("author") or "").strip(), "title": (item.get("title") or "").strip(),
                "album": (feed.get("title") or "").strip(), "feedId": feed["id"], "episodeId": item["id"],
                "feedGuid": (feed.get("podcastGuid") or "").strip(), "itemGuid": (item.get("guid") or "").strip(),
                "feedUrl": feed_urls.clean_url(feed.get("url")),
            })
    print(f"  {episodes} episodes read, {len(found)} with a length of {SECONDS} seconds")
    return sorted(found, key=lambda s: (s["feedId"], s["episodeId"]))


# ---------------------------------------------------------------- the checks

def seconds_of(text):
    """The seconds in an <itunes:duration> ("213", "3:33", "00:03:33"), or None."""
    try:
        total = 0
        for part in text.strip().split(":"):
            total = total * 60 + float(part)
        return int(total)
    except (AttributeError, ValueError):
        return None


def is_explicit(element):
    text = (element.findtext(f"{ITUNES}explicit") or "").strip().lower()
    return None if not text else text in ("yes", "true", "explicit")


def read_feed(url):
    """({itemGuid: (seconds or None, explicit, audio URL, audio size)}, None), or (None, reason)."""
    body, reason = request(url)
    if body is None:
        return None, f"its feed does not answer ({reason})"
    try:
        channel = ET.fromstring(body.lstrip()).find("channel")
    except ET.ParseError:
        channel = None
    if channel is None:
        return None, "its feed is not readable"
    items = {}
    for item in channel.findall("item"):
        explicit = is_explicit(item)
        enclosure = item.find("enclosure")
        items[(item.findtext("guid") or "").strip()] = (
            seconds_of(item.findtext(f"{ITUNES}duration")),
            bool(is_explicit(channel)) if explicit is None else explicit,
            (enclosure.get("url") or "").strip() if enclosure is not None else "",
            (enclosure.get("length") or "").strip() if enclosure is not None else "",
        )
    return items, None


def audio_url(url):
    """The audio file's own address, without the OP3 prefix: a check is not a download to count."""
    match = re.match(r"https?://op3\.dev/e[^/]*/(.+)$", url)
    if match:
        url = match[1] if match[1].startswith("http") else f"https://{match[1]}"
    return feed_urls.encode_url(url)


def audio_sample(url):
    """(the hash of the start of the audio file, None), or (None, reason)."""
    if not url:
        return None, "it has no audio file"
    body, reason = request(url, headers={"Range": f"bytes=0-{AUDIO_SAMPLE - 1}"}, limit=AUDIO_SAMPLE)
    if not body:
        return None, f"its audio does not answer ({reason or 'empty'})"
    return hashlib.sha256(body).hexdigest(), None


def folded(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text)).strip().casefold()


def copy_keys(song):
    artist = folded(song["artist"])
    return [("title", artist, folded(song["title"])), ("audio", song["audio"]),
            ("file", artist, song["size"], song["sample"])]


def copies(songs):
    """The songs in groups of copies: two songs with one of their copy_keys() in common."""
    groups, by_key = [], {}
    for song in songs:
        keys = copy_keys(song)
        joined = {id(by_key[k]): by_key[k] for k in keys if k in by_key}
        group = [song] + [s for g in joined.values() for s in g]
        groups = [g for g in groups if id(g) not in joined] + [group]
        for s in group:
            by_key.update((k, group) for k in copy_keys(s))
    return groups


def preference(song):
    place = PREFERRED_FEEDS.index(song["feedId"]) if song["feedId"] in PREFERRED_FEEDS else len(PREFERRED_FEEDS)
    return place, -song["feedId"], -song["episodeId"]


def in_order(songs):
    """Artists A to Z, at most MAX_IN_A_ROW songs of one artist together, the rest spread out."""
    def sort_key(text):
        plain = unicodedata.normalize("NFKD", text).casefold()
        return "".join(c for c in plain if c.isalnum()) or plain

    by_artist = {}
    for song in songs:
        by_artist.setdefault(folded(song["artist"]), []).append(song)
    artists = sorted(by_artist, key=lambda a: (sort_key(a), a))
    blocks = []
    for n, artist in enumerate(artists):
        own = sorted(by_artist[artist], key=lambda s: (sort_key(s["title"]), s["title"], s["feedId"], s["episodeId"]))
        parts = [own[i:i + MAX_IN_A_ROW] for i in range(0, len(own), MAX_IN_A_ROW)]
        for p, part in enumerate(parts):
            blocks.append(((n / len(artists) + p / len(parts)) % 1, n, part))
    ordered = [song for _, _, part in sorted(blocks, key=lambda b: b[:2]) for song in part]
    for i in range(len(ordered) - MAX_IN_A_ROW):
        if len({folded(s["artist"]) for s in ordered[i:i + MAX_IN_A_ROW + 1]}) == 1:
            sys.exit(f"More than {MAX_IN_A_ROW} songs of {ordered[i]['artist']} in a row. Nothing written.")
    return ordered


# ---------------------------------------------------------------- the output

def build_xml(songs, stamp, art_name):
    # A permanent identity: the spec's UUIDv5 of the feed URL without its scheme.
    guid = uuid.uuid5(PODCAST_GUID_NAMESPACE, FEED_URL.split("://", 1)[1])
    explicit = "true" if any(s["explicit"] for s in songs) else "false"
    lines = [
        '<rss version="2.0" xmlns:podcast="https://podcastindex.org/namespace/1.0" '
        'xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">',
        "  <channel>",
        "    <author>ChadF</author>",
        f"    <title>{escape(TITLE)}</title>",
        f"    <description>{escape(DESCRIPTION)}</description>",
        f"    <link>{escape(LINK)}</link>",
        "    <language>en</language>",
        f"    <itunes:explicit>{explicit}</itunes:explicit>",
        f"    <pubDate>{stamp}</pubDate>",
        f"    <lastBuildDate>{stamp}</lastBuildDate>",
        "    <image>",
        f"      <url>{escape(f'{RAW_DOCS}/{art_name}')}</url>",
        "    </image>",
        "    <podcast:publisher>",
        f'      <podcast:remoteItem medium="publisher" rel="{PUBLISHER_REL}" '
        f'feedGuid="{PUBLISHER_FEED_GUID}" feedUrl={quoteattr(PUBLISHER_FEED_URL)}/>',
        "    </podcast:publisher>",
        "    <podcast:medium>musicL</podcast:medium>",
        f"    <podcast:guid>{guid}</podcast:guid>",
        f'    <podcast:txt purpose="npub">{OWNER_NPUB}</podcast:txt>',
    ]
    for number, song in enumerate(songs, 1):
        label = "{}. {} ({})".format(number, song["title"], song["artist"])
        lines.append(f"    <!-- {comment_text(label)} -->")
        lines.append(f"    <podcast:remoteItem feedGuid={quoteattr(song['feedGuid'])}"
                     f"{feed_urls.attribute(song['feedUrl'])} itemGuid={quoteattr(song['itemGuid'])}/>")
    lines += ["  </channel>", "</rss>", ""]
    return "\n".join(lines)


def write_if_changed(new_xml):
    """A rebuild is not a change: the dates move only when the list moved."""
    try:
        with open(OUTPUT_FILE, encoding="utf-8") as f:
            if without_dates(f.read()) == without_dates(new_xml):
                print(f"Unchanged: {OUTPUT_FILE}")
                return
    except OSError:
        pass
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        f.write(new_xml)
    print(f"Generated: {OUTPUT_FILE}")


def make_art(size=3000):
    """A big "3:33" across the whole square, the colon in a second colour."""
    import io
    from PIL import Image, ImageDraw, ImageFont

    ground, ink, accent = (255, 205, 0), (20, 20, 20), (226, 35, 26)
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf", 2000)
    left, top, right, bottom = font.getbbox("3")
    digit = Image.new("L", (right - left, bottom - top), 0)
    ImageDraw.Draw(digit).text((-left, -top), "3", font=font, fill=255)
    margin, gap, dot = 190, 80, 230
    width = (size - 2 * margin - 3 * gap - dot) // 3
    height = 1900
    digit = digit.resize((width, height), Image.LANCZOS)
    canvas = Image.new("RGB", (size, size), ground)
    draw = ImageDraw.Draw(canvas)
    y = (size - height) // 2
    x = margin
    for mark in "3:33":
        if mark == ":":
            for centre in (y + height * 0.3, y + height * 0.7):
                draw.ellipse((x, centre - dot / 2, x + dot, centre + dot / 2), fill=accent)
            x += dot + gap
        else:
            canvas.paste(ink, (x, y), digit)
            x += width + gap
    buffer = io.BytesIO()
    canvas.save(buffer, "PNG", optimize=True)
    data = buffer.getvalue()
    art_file = f"{ART_PREFIX}-{hashlib.sha256(data).hexdigest()[:8]}.png"
    with open(art_file, "wb") as f:
        f.write(data)
    for old in glob.glob(f"{ART_PREFIX}-*.png"):
        if old != art_file:
            os.remove(old)
            print(f"Removed: {old}")
    for path in ART_REFERENCES:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new_text = ART_NAME_PATTERN.sub(os.path.basename(art_file), text)
        if new_text != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_text)
            print(f"Updated art name in: {path}")
    print(f"Generated: {art_file}")


def current_art_name():
    """The one art file in docs/. Its name is in the feed's <image><url>."""
    found = glob.glob(f"{ART_PREFIX}-*.png")
    if len(found) != 1:
        sys.exit(f"Expected one {ART_PREFIX}-<hash>.png, found {len(found)}. Run with --art. Nothing written.")
    return os.path.basename(found[0])


def main():
    if "--scan" in sys.argv:
        candidates = scan()
        with open(CANDIDATES_FILE, "w", encoding="utf-8") as f:
            json.dump(candidates, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print(f"Generated: {CANDIDATES_FILE}")
    else:
        with open(CANDIDATES_FILE, encoding="utf-8") as f:
            candidates = json.load(f)

    left_out = []
    songs = []
    for song in candidates:
        if song["feedGuid"] and song["itemGuid"] and song["feedUrl"]:
            songs.append(song)
        else:
            left_out.append((song, "it has no feed guid, item guid or feed URL"))

    answers = podcast_index_answers([(s["feedGuid"], s["itemGuid"]) for s in songs])
    feeds, good = {}, []
    for song in songs:
        key = f"{song['feedGuid']}:{song['itemGuid']}"
        if key not in answers:
            sys.exit(f"Could not ask Podcast Index about {key}. Nothing written.")
        record = answers[key]
        if record is None:
            left_out.append((song, "Podcast Index does not hold it"))
            continue
        if record.get("duration") != SECONDS:
            left_out.append((song, f"its length in Podcast Index is now {record.get('duration')} seconds"))
            continue
        if song["feedUrl"] not in feeds:
            feeds[song["feedUrl"]] = read_feed(song["feedUrl"])
        items, reason = feeds[song["feedUrl"]]
        if items is None:
            left_out.append((song, reason))
            continue
        if song["itemGuid"] not in items:
            left_out.append((song, "its feed no longer has it"))
            continue
        seconds, explicit, enclosure, size = items[song["itemGuid"]]
        if seconds not in (None, SECONDS):
            left_out.append((song, f"its length in its feed is now {seconds} seconds"))
            continue
        audio = audio_url(enclosure)
        sample, reason = audio_sample(audio)
        if sample is None:
            left_out.append((song, reason))
            continue
        good.append({**song, "explicit": explicit, "audio": audio, "size": size, "sample": sample})

    kept = []
    for group in copies(good):
        best, *others = sorted(group, key=preference)
        kept.append(best)
        for other in others:
            left_out.append((other, f"a copy of \"{best['title']}\" in feed {best['feedId']} ({best['album']})"))
    if len(kept) < MIN_SONGS:
        for song, reason in left_out:
            print(f"    {song['artist']} - {song['title']}: {reason}")
        sys.exit(f"Only {len(kept)} songs pass (minimum {MIN_SONGS}). Nothing written.")

    if "--art" in sys.argv:
        make_art()
    ordered = in_order(kept)
    stamp = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    write_if_changed(build_xml(ordered, stamp, current_art_name()))
    hours, rest = divmod(len(ordered) * SECONDS, 3600)
    print(f"  {len(ordered)} songs, {hours} h {rest // 60} min {rest % 60} s, "
          f"{sum(s['explicit'] for s in ordered)} explicit")
    print(f"  Left out: {len(left_out)}")
    for song, reason in sorted(left_out, key=lambda p: (p[1].startswith("a copy"), folded(p[0]["artist"]), p[0]["title"])):
        print(f"    {song['artist']} - {song['title']} (feed {song['feedId']}): {reason}")


if __name__ == "__main__":
    main()
