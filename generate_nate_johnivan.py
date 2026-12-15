#!/usr/bin/env python3
"""
Generate the Nate Johnivan musicL playlist: every track of Nate Johnivan and of his bands.

Chad asked for it on 2026-12-10: "I want to make a Nate Johnivan musicl playlist. His bands are
Nate Johnivan, Red arrow highway, Drawing monsters, Monkey robot war, Death by lions". Into The
Doerfel-Verse Episode 60 (2025-09-17, Nate as guest) links his five Wavlake artist pages, and the
Phantom Power Artist Hour Episode 12 calls him "the main voice behind Drawing Monsters, Monkey Robot
War, Death by Lions, and Red Arrow Highway - in addition to his own solo music".
Later that day Chad added R.A.T.A.H. ("nates playlist needs R.A.T.A.H."), a sixth artist: its one
album, "A Relationship in 3 Parts", credits "Vox and Guitar: Nate Johnivan".

The tracks come from the Wavlake artist publisher feeds in ARTISTS (https://wavlake.com/feed/artist/
<id>). Each one lists every album of that artist, so a new album joins the playlist on the next run.
EXTRA_FEEDS adds feeds on other hosts: the Death by Lions music video on Behind the Sch3m3s, whose
value block pays 97 % to natejohnivan@fountain.fm.

Order (Chad, 2026-12-10: "build this playlists by band or artist name in alphabetical order"):
artists A to Z, then each artist's albums by the date of their first track, oldest first, then
the tracks by <podcast:episode>, the track number. Wavlake feeds list tracks out of order. Each
album starts with a <podcast:txt purpose="episode"> marker "<artist> - <album>".

Every track stays, also the duplicates (Chad, 2026-12-10: "keep any duplicate tracks"): the demos
and their later versions, "The Whole Story" (the 4-track album stitched into one), and "Fountain
Artist Takeover", Nate's spoken timeline with songs from every band.

Every track must resolve in Podcast Index, because that is how apps find a remoteItem. The script
asks through the public boostmebitch route, as generate_hgh_hitsgiving.py does, so it needs no key.
A track that does not resolve is left out and named in the output; it returns by itself when the
index holds it. Each remoteItem carries the optional feedUrl: the album feed URL that the script
read the tracks from (the artist feed's remoteItem, or EXTRA_FEEDS), so no lookup is needed. A failed request, or a playlist with fewer than MIN_TRACKS tracks, stops the run,
and nothing is written.

The file is deliberately NOT named *-music-playlist.xml, and it has no
<podcast:txt purpose="source-feed">. With either one, the daily run of musicL-playlist-updater
would take it for a show playlist and rebuild it, and the name would start the Greatest Hits
workflow. The playlist has no value block, as no other playlist in docs/ has one: an app pays each
track's own value block.

THIS SCRIPT DOES NOT SUBMIT THE PLAYLIST TO PODCAST INDEX. Nothing runs it on a schedule. Run it
by hand when Nate releases something, then commit the file. Wavlake has a rate limit, so the script
waits REQUEST_GAP seconds between feed requests (about 1.5 minutes in all).

The art (docs/nate-johnivan-playlist-art-<hash>.jpg) is a grid of the album covers, made with Pillow and the macOS Arial Bold font;
see make_art() and --art. <hash> is the start of the image's sha256, so new art gets a new URL by itself: apps and image
proxies cache an image by its URL, and after PR #20 replaced the art under the same name they kept the old one.
--art also updates the art's name in docs/chadf-musicl-publisher.xml (feedImg) and docs/index.html.

Usage: python3 generate_nate_johnivan.py [--art]
"""

import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from xml.sax.saxutils import escape, quoteattr

import feed_urls
from user_agent import USER_AGENT

NAME = "nate-johnivan-playlist"
OUTPUT_FILE = f"docs/{NAME}.xml"
ART_PREFIX = f"docs/{NAME}-art"
RAW_DOCS = "https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs"
FEED_URL = f"{RAW_DOCS}/{NAME}.xml"
# Files that name the art by hand. make_art() writes the new name into them.
ART_REFERENCES = ["docs/chadf-musicl-publisher.xml", "docs/index.html"]
ART_NAME_PATTERN = re.compile(re.escape(NAME) + r"-art(?:-[0-9a-f]+)?\.jpg")
TITLE = "Nate Johnivan & Bands"
LINK = "https://wavlake.com/nate-johnivan"

# Each artist's Wavlake publisher feed. The order here does not matter: the playlist sorts by name.
ARTISTS = {
    "Death by Lions": "https://wavlake.com/feed/artist/1e7f8807-31a7-454c-b612-f2563ba4cf67",
    "Drawing Monsters": "https://wavlake.com/feed/artist/cbcb895d-9a01-465f-af7b-9a09ffbc29f5",
    "Monkey Robot War": "https://wavlake.com/feed/artist/821764e5-d135-4c01-95b0-e7af25e3fff0",
    "Nate Johnivan": "https://wavlake.com/feed/artist/aa909244-7555-4b52-ad88-7233860c6fb4",
    # Added 2026-12-10 (Chad: "nates playlist needs R.A.T.A.H."). Wavlake writes it "R.a.t.a.h."; the
    # album "A Relationship in 3 Parts" credits "Vox and Guitar: Nate Johnivan".
    "R.A.T.A.H.": "https://wavlake.com/feed/artist/309497fd-3d6d-4dba-9122-c7f7807520e3",
    "Red Arrow Highway": "https://wavlake.com/feed/artist/09465303-930a-4ee6-a18d-063cdc7fe3c9",
}
# Album feeds on other hosts, added to the artist named.
EXTRA_FEEDS = {
    "Death by Lions": [
        "https://music.behindthesch3m3s.com/wp-content/uploads/Death_by_Lions/i_guess_this_will_have_to_do.xml",
    ],
}

RESOLVER_API = "https://www.boostmebitch.com/api/episode-by-guid/batch"
RESOLVER_BATCH = 50
REQUEST_GAP = 2  # seconds between feed requests
MIN_TRACKS = 100  # 160 tracks on 2026-12-10, with R.A.T.A.H.

PUBLISHER_FEED_GUID = "a778e463-ecc3-5219-8f05-f33b3983e173"
PUBLISHER_FEED_URL = f"{RAW_DOCS}/chadf-musicl-publisher.xml"
PUBLISHER_REL = "curator"
# The npub of the playlist's maker, ChadF. Boost Me Bitch lists a curated playlist that names the
# signed-in npub in that person's "Your music playlists" (Chad, 2026-12-14: Nate's playlist belongs
# in his own section at the top, not in a public one). It is the same tag that BMB's own playlist
# feeds write, <podcast:txt purpose="npub">, so an app reads one form for both.
OWNER_NPUB = "npub177fz5zkm87jdmf0we2nz7mm7uc2e7l64uzqrv6rvdrsg8qkrg7yqx0aaq7"

# The namespace the Podcast Namespace spec names for deriving a podcast:guid.
PODCAST_GUID_NAMESPACE = uuid.UUID("ead4c236-bf58-58c6-a2c6-a6b28d128cb6")
PODCAST_NAMESPACES = (
    "https://podcastindex.org/namespace/1.0",
    "https://github.com/Podcastindex-org/podcast-namespace/blob/main/docs/1.0.md",
)
ITUNES = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"


def fetch(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET",
                                 headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.read()
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        sys.exit(f"{url} failed ({e}). Nothing written.")


def fetch_channel(url):
    time.sleep(REQUEST_GAP)
    try:
        channel = ET.fromstring(fetch(url)).find("channel")
    except ET.ParseError as e:
        sys.exit(f"{url} does not parse ({e}). Nothing written.")
    if channel is None:
        sys.exit(f"{url} has no channel. Nothing written.")
    return channel


def podcast_child(element, local):
    for ns in PODCAST_NAMESPACES:
        found = element.find(f"{{{ns}}}{local}")
        if found is not None:
            return found
    return None


def podcast_children(element, local):
    return [c for ns in PODCAST_NAMESPACES for c in element.findall(f"{{{ns}}}{local}")]


def track_number(item, fallback):
    text = (podcast_child(item, "episode").text if podcast_child(item, "episode") is not None else "") or ""
    try:
        return float(text.strip())
    except ValueError:
        return 10_000 + fallback


def item_date(item):
    try:
        return parsedate_to_datetime(item.findtext("pubDate") or "").timestamp()
    except (TypeError, ValueError):
        return float("inf")


def read_album(url):
    """(album title, feedGuid, cover URL, first date, [(itemGuid, title), ...] in track order, feed URL)."""
    channel = fetch_channel(url)
    guid_el = podcast_child(channel, "guid")
    feed_guid = (guid_el.text or "").strip() if guid_el is not None else ""
    if not feed_guid:
        sys.exit(f"{url} has no podcast:guid. Nothing written.")
    items = [i for i in channel.findall("item") if (i.findtext("guid") or "").strip()]
    if not items:
        sys.exit(f"{url} has no items. Nothing written.")
    ordered = sorted(enumerate(items), key=lambda p: track_number(p[1], p[0]))
    image = channel.find(f"{ITUNES}image")
    cover = image.get("href") if image is not None else channel.findtext("image/url")
    tracks = [((i.findtext("guid") or "").strip(), (i.findtext("title") or "").strip()) for _, i in ordered]
    return ((channel.findtext("title") or "").strip(), feed_guid, cover, min(item_date(i) for i in items), tracks,
            feed_urls.clean_url(url))


def read_artist(artist, publisher_url):
    channel = fetch_channel(publisher_url)
    urls = [r.get("feedUrl") for r in podcast_children(channel, "remoteItem") if r.get("feedUrl")]
    urls += EXTRA_FEEDS.get(artist, [])
    if not urls:
        sys.exit(f"{artist}: {publisher_url} lists no albums. Nothing written.")
    albums = []
    for url in urls:
        album = read_album(url)
        print(f"  {artist} - {album[0]}: {len(album[4])} tracks")
        albums.append(album)
    albums.sort(key=lambda a: (a[3], a[0].lower()))
    return albums


def podcast_index_answers(pairs):
    """{"feedGuid:itemGuid": record or None}. None means the index does not hold the item."""
    refs = [{"feedGuid": f, "itemGuid": i} for f, i in dict.fromkeys(pairs)]
    answers = {}
    for start in range(0, len(refs), RESOLVER_BATCH):
        body = json.dumps({"refs": refs[start:start + RESOLVER_BATCH]}).encode("utf-8")
        try:
            answers.update(json.loads(fetch(RESOLVER_API, data=body, headers={"Content-Type": "application/json"}))["episodes"])
        except (ValueError, KeyError, TypeError) as e:
            sys.exit(f"Podcast Index lookup failed ({e}). Nothing written.")
    return answers


def comment_text(text):
    """Text that is safe inside an XML comment, which cannot hold '--'."""
    text = re.sub(r"[^\x09\x0a\x0d\x20-퟿-�\U00010000-\U0010ffff]", "", str(text))
    return re.sub(r"-{2,}", "-", text).strip("- ")


def build_xml(sections, count, stamp, art_name):
    # A permanent identity: the spec's UUIDv5 of the feed URL without its scheme.
    guid = uuid.uuid5(PODCAST_GUID_NAMESPACE, FEED_URL.split("://", 1)[1])
    artists = [a for a, _ in sections]
    description = (
        f"Every track of Nate Johnivan and of the bands he fronts: {', '.join(artists[:-1])} and {artists[-1]} "
        f"({count} tracks). By artist in alphabetical order, each album oldest first, in track order. "
        "Nate is a singer and songwriter from Grand Rapids, Michigan. "
        "Demos, alternate versions and his Fountain Artist Takeover are all here."
    )
    lines = [
        '<rss version="2.0" xmlns:podcast="https://podcastindex.org/namespace/1.0">',
        "  <channel>",
        "    <author>ChadF</author>",
        f"    <title>{escape(TITLE)}</title>",
        f"    <description>{escape(description)}</description>",
        f"    <link>{escape(LINK)}</link>",
        "    <language>en</language>",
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
    number = 0
    for artist, albums in sections:
        for album_title, feed_guid, _, _, tracks, feed_url in albums:
            lines.append(f'    <podcast:txt purpose="episode">{escape(f"{artist} - {album_title}")}</podcast:txt>')
            for item_guid, track_title in tracks:
                number += 1
                lines.append(f"      <!-- {comment_text(f'{number}. {track_title}')} -->")
                lines.append(f"      <podcast:remoteItem feedGuid={quoteattr(feed_guid)}"
                             f"{feed_urls.attribute(feed_url)} itemGuid={quoteattr(item_guid)}/>")
    lines += ["  </channel>", "</rss>", ""]
    return "\n".join(lines)


def without_dates(xml_text):
    return re.sub(r"<(pubDate|lastBuildDate)>[^<]*</\1>", r"<\1></\1>", xml_text)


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


def difference_hash(image):
    """A 64-bit perceptual hash: near-identical covers differ in only a few bits."""
    small = image.convert("L").resize((9, 8))
    pixels = list(small.getdata())
    return sum(1 << n for n in range(64) if pixels[(n // 8) * 9 + n % 8] > pixels[(n // 8) * 9 + n % 8 + 1])


# Covers whose hashes differ in fewer bits count as one cover. On 2026-12-10 the same art (The Kid,
# The Dad... and its "Whole Story") differed in 1 bit, and two Monkey Robot War covers with one
# frame layout but other pictures (Drive Thru, Paris) in 8.
SAME_COVER_BITS = 4


def make_art(sections, size=1400):
    """The album covers in centred rows, artists A to Z, the title above and below them.

    Each cover appears once (Chad, 2026-12-10: "could we remove some of the dupes in the art?"):
    a cover that is the same as, or near-identical to, an earlier one is left out, for example
    the art of a single that its album reuses. No cell repeats a cover: the rows differ in length
    by one cover at most, the longer ones in the middle, and each row is centred.
    """
    import io
    import math
    from PIL import Image, ImageDraw, ImageFont

    tiles, hashes = [], []
    for url in dict.fromkeys(a[2] for _, albums in sections for a in albums if a[2]):
        time.sleep(0.5)
        try:
            image = Image.open(io.BytesIO(fetch(url))).convert("RGB")
        except OSError:
            continue
        h = difference_hash(image)
        if any(bin(h ^ other).count("1") < SAME_COVER_BITS for other in hashes):
            print(f"  Art: left out a repeated cover, {url}")
            continue
        tiles.append(image)
        hashes.append(h)
    margin = 150  # room for the title above the covers and the subtitle below them
    best = None
    for rows in range(1, len(tiles) + 1):
        columns = math.ceil(len(tiles) / rows)
        cell = min(size // columns, (size - 2 * margin) // rows)
        if best is None or cell > best[2]:
            best = (rows, columns, cell)
    rows, columns, cell = best
    base, extra = divmod(len(tiles), rows)
    # The longer rows go in the middle.
    order = sorted(range(rows), key=lambda r: abs(r - (rows - 1) / 2))
    lengths = [base + (1 if r in order[:extra] else 0) for r in range(rows)]
    top = (size - rows * cell) // 2
    canvas = Image.new("RGB", (size, size), (17, 17, 17))
    n = 0
    for row, length in enumerate(lengths):
        left = (size - length * cell) // 2
        for col in range(length):
            canvas.paste(tiles[n].resize((cell, cell)), (left + col * cell, top + row * cell))
            n += 1
    print(f"  Art: {len(tiles)} covers in rows of {lengths}")
    draw = ImageDraw.Draw(canvas)
    font_path = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
    for text, points, box_top, box_bottom in (("NATE JOHNIVAN", 124, 0, top), ("& BANDS · musicL", 64, top + rows * cell, size)):
        font = ImageFont.truetype(font_path, points)
        left, upper, right, lower = draw.textbbox((0, 0), text, font=font)
        x = (size - (right - left)) / 2 - left
        y = box_top + (box_bottom - box_top - (lower - upper)) / 2 - upper
        draw.text((x, y), text, font=font, fill=(255, 255, 255))
    buffer = io.BytesIO()
    canvas.save(buffer, "JPEG", quality=88, optimize=True)
    data = buffer.getvalue()
    art_file = f"{ART_PREFIX}-{hashlib.sha256(data).hexdigest()[:8]}.jpg"
    with open(art_file, "wb") as f:
        f.write(data)
    for old in glob.glob(f"{ART_PREFIX}*.jpg"):
        if old != art_file:
            os.remove(old)
            print(f"Removed: {old}")
    art_name = os.path.basename(art_file)
    for path in ART_REFERENCES:
        with open(path, encoding="utf-8") as f:
            text = f.read()
        new_text = ART_NAME_PATTERN.sub(art_name, text)
        if new_text != text:
            with open(path, "w", encoding="utf-8") as f:
                f.write(new_text)
            print(f"Updated art name in: {path}")
    print(f"Generated: {art_file}")


def current_art_name():
    """The one art file in docs/. Its name is in the feed's <image><url>."""
    found = glob.glob(f"{ART_PREFIX}-*.jpg")
    if len(found) != 1:
        sys.exit(f"Expected one {ART_PREFIX}-<hash>.jpg, found {len(found)}. Run with --art. Nothing written.")
    return os.path.basename(found[0])


def main():
    sections = []
    for artist in sorted(ARTISTS, key=str.lower):
        print(f"Reading {artist}")
        sections.append((artist, read_artist(artist, ARTISTS[artist])))

    pairs = [(a[1], g) for _, albums in sections for a in albums for g, _ in a[4]]
    answers = podcast_index_answers(pairs)
    missing = []
    for f, i in dict.fromkeys(pairs):
        if f"{f}:{i}" not in answers:
            sys.exit(f"Could not ask Podcast Index about {f} {i}. Nothing written.")
        if answers[f"{f}:{i}"] is None:
            missing.append((f, i))
    kept = []
    for artist, albums in sections:
        new_albums = []
        for title, feed_guid, cover, first, tracks, feed_url in albums:
            held = [(g, t) for g, t in tracks if (feed_guid, g) not in missing]
            if held:
                new_albums.append((title, feed_guid, cover, first, held, feed_url))
        kept.append((artist, new_albums))
    count = sum(len(a[4]) for _, albums in kept for a in albums)
    if count < MIN_TRACKS:
        sys.exit(f"Only {count} tracks resolve (minimum {MIN_TRACKS}). Nothing written.")

    if "--art" in sys.argv:
        make_art(kept)
    stamp = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S GMT")
    write_if_changed(build_xml(kept, count, stamp, current_art_name()))
    with_url = sum(len(a[4]) for _, albums in kept for a in albums if a[5])
    print(f"  {count} tracks, all in Podcast Index, {with_url} with a feed URL")
    if missing:
        print("  Left out, not in Podcast Index:")
        for f, i in missing:
            print(f"    {f} {i}")


if __name__ == "__main__":
    main()
