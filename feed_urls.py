"""The feed URL of each song's feed, for the optional feedUrl of <podcast:remoteItem>.

The remoteItem spec (https://github.com/Podcastindex-org/podcast-namespace/blob/main/docs/tags/remote-item.md)
makes feedGuid the identity and feedUrl an optional fallback. With the URL in the playlist, an app
need not look the feed up first (Chad, 2026-12-14: "Having the feed url in the playlist does save
other apps from looking it up").

A URL is only ever an addition. No URL leaves the song in the playlist with its feedGuid alone, and
no failure here stops a script: a lookup that fails, times out or answers with nothing gives no URL,
and that is all. The scripts keep their own stop rules for the songs themselves.

The lookup asks Podcast Index through the public boostmebitch route POST /api/by-guid/batch
(boostmebitch app/api/by-guid/batch/route.ts), so it needs no key. It takes 100 guids a call and
allows 30 calls a minute per IP. Its answer is {"podcasts": {guid: record | null}}: null means
Podcast Index does not hold the feed, and an absent key means nobody could ask.
"""

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from http.client import HTTPException
from xml.sax.saxutils import quoteattr, unescape

from user_agent import USER_AGENT

LOOKUP_API = "https://www.boostmebitch.com/api/by-guid/batch"
BATCH = 100
GAP_SECONDS = 2.5  # between calls: 24 a minute, under the route's 30
TIMEOUT = 60

_REMOTE_ITEM = re.compile(r"<podcast:remoteItem\b[^>]*>")
_ATTRIBUTE = re.compile(r'([A-Za-z_][\w.-]*)\s*=\s*"([^"]*)"')
_XML_ENTITIES = {"&quot;": '"', "&apos;": "'"}


def encode_url(url):
    """The URL with spaces and the like encoded, and existing %XX escapes kept."""
    return urllib.parse.quote(url, safe="%/:=&?~#+!$,;'@()*[]")


def clean_url(url):
    """An http(s) feed URL fit to write, or None.

    Podcast Index keeps whitespace that was pasted with a URL: feed 8132371 went in with three
    spaces before /refs. So the URL is stripped and encoded, as generate_onlyboosts_top_songs.py
    encodes the chart's feed URLs.
    """
    if not isinstance(url, str):
        return None
    url = url.strip()
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    return encode_url(url)


def attribute(url):
    """' feedUrl="…"' for a string-built remoteItem, escaped for XML, or '' with no URL."""
    return f" feedUrl={quoteattr(url)}" if url else ""


def urls_in_file(path):
    """{feedGuid: feedUrl} from the song remoteItems (those with an itemGuid) of a playlist file.

    A text scan, not an XML parse, so a file that does not parse still gives its URLs (the
    MMM playlist has a bare "&" in its title). The first URL of a feedGuid wins. A missing
    file gives {}.
    """
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return {}
    found = {}
    for tag in _REMOTE_ITEM.findall(text):
        attrs = dict(_ATTRIBUTE.findall(tag))
        guid, item, url = attrs.get("feedGuid"), attrs.get("itemGuid"), attrs.get("feedUrl")
        if guid and item and url and guid not in found:
            url = clean_url(unescape(url, _XML_ENTITIES))
            if url:
                found[guid] = url
    return found


def _ask(guids):
    body = json.dumps({"guids": guids}).encode("utf-8")
    req = urllib.request.Request(
        LOOKUP_API, data=body, method="POST",
        headers={"User-Agent": USER_AGENT, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as res:
        return json.loads(res.read())["podcasts"]


def lookup(guids):
    """{feedGuid: feedUrl} for each guid that Podcast Index holds. Never raises.

    A record counts only when its own podcastGuid is the guid asked for. A failed call leaves
    its guids out, and the caller writes those songs with no URL.
    """
    guids = list(dict.fromkeys(g for g in guids if g))
    found, failed_calls = {}, 0
    for start in range(0, len(guids), BATCH):
        if start:
            time.sleep(GAP_SECONDS)
        chunk = guids[start:start + BATCH]
        try:
            answers = _ask(chunk)
        except (urllib.error.URLError, TimeoutError, OSError, HTTPException, ValueError, KeyError, TypeError) as e:
            failed_calls += 1
            print(f"  ! Feed URL lookup failed for {len(chunk)} feeds ({e}); those songs keep feedGuid only")
            continue
        if not isinstance(answers, dict):
            failed_calls += 1
            continue
        for guid in chunk:
            record = answers.get(guid)
            if not isinstance(record, dict):
                continue
            if str(record.get("podcastGuid") or "").lower() != guid.lower():
                continue
            url = clean_url(record.get("url"))
            if url:
                found[guid] = url
    if guids:
        print(f"  Feed URLs: {len(found)} of {len(guids)} looked-up feeds found"
              + (f", {failed_calls} failed call(s)" if failed_calls else ""))
    return found
