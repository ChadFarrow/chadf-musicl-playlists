# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Purpose

This is a **static hosting repository** for MusicL playlists. It contains no application code - only XML playlist feeds, one static OPML list, artwork files, and documentation served via GitHub Pages.

## Architecture

### Playlist Structure

All playlists use the **Podcasting 2.0 namespace** with `<podcast:medium>musicL</podcast:medium>` to identify them as music playlists (not traditional podcasts).

The repository contains two types of feeds:

1. **Individual Playlist Feeds** (10 playlists in `docs/` directory)
   - Each playlist XML file references music tracks using `<podcast:remoteItem>` tags
   - Remote items reference tracks from other podcasts via their `feedGuid` and `itemGuid`
   - Tracks are organized into episodes using `<podcast:txt purpose="episode">` markers
   - Example playlists: Lightning Thrashes (LT), Homegrown Hits (HGH), Into The Doerfel-Verse (ITDV), etc.

2. **Publisher Feed** (`chadf-musicl-publisher.xml`, guid `a778e463-ecc3-5219-8f05-f33b3983e173`)
   - Aggregates all individual playlists using `<podcast:medium>publisher</podcast:medium>`
   - Uses `<podcast:remoteItem medium="musicL">` tags to reference each playlist feed by its `feedGuid`, `feedUrl` and `feedImg`
   - Serves as a single discovery point for all ChadF musicL playlists
   - Lists every musicL feed in `docs/` except the two OnlyBoosts Top Songs chart playlists (they stay out of Podcast Index by decision). The Nate Johnivan and 3:33 playlists are listed too. The podcastL playlists are not listed. `OBSH-music-playlist` (The OnlyBoosts Social Hour, a show that `musicL-playlist-updater` builds like TFT) is not a chart playlist, so it is listed. The Homegrown Hits Hitsgiving playlists are listed too, right after HGH.
   - Can also list ChadF's playlists made on Boost Me Buddy (`https://www.boostmebuddy.com/feeds/playlists/<id>.xml`). None is listed since 2026-12-04: Chad deleted the two that were (`ed79e282-…` and `a4aa16f4-…`), and their feeds answered `410 Gone`. Remove a BMB entry when its feed answers 410. Those are listed **one way**: a feed names only one publisher, and each BMB playlist names its BMB publisher feed (`/feeds/publishers/<npub>.xml`, boostmebitch #586). Add a new BMB playlist here by hand: its `feedGuid` is the `<podcast:guid>` in its feed.
   - **The link goes both ways.** Each listed playlist carries a `<podcast:publisher>` block with one `<podcast:remoteItem medium="publisher" rel="curator">` that points back here (the [publisher spec](https://github.com/Podcastindex-org/podcast-namespace/blob/main/docs/examples/publishers/publishers.md): an app discards a one-way link). The block sits right before `<podcast:medium>`. `generate_greatest_hits.py`, `generate_hgh_hitsgiving.py`, `generate_nate_johnivan.py` and `generate_three_thirty_three.py` write it, and `musicL-playlist-updater` writes it for the playlists it rebuilds. The back-link has no `itemGuid`, so the track readers skip it.
   - **`rel="curator"` on both sides** (each entry here and each back-link; podcast-namespace PR #793). musicindex.org counts a role only when both sides give the same set, and with no agreed role it calls a publisher an artist when the playlists' author matches its name. `curator` is not one of the PR's starting tokens yet; it is proposed there.
   - Must use the `https://podcastindex.org/namespace/1.0` namespace. The old GitHub namespace URL made a namespace-aware parser see no medium, no guid and no children.

### File Organization

```
docs/
├── *.xml                    # Playlist RSS feeds (musicL format)
├── *.webp, *.png           # Playlist artwork
├── index.html              # Landing page
├── chadf-musicl-publisher.xml  # Publisher aggregation feed
├── small-group-scoop-shows.opml  # Static list of the Small Group Scoop shows; nothing updates it
└── PORT_HANDLING.md        # Unrelated volo-app documentation (legacy)
```

## Important Technical Details

### Remote Item References

MusicL playlists reference tracks from external podcast feeds using the `<podcast:remoteItem>` tag:

```xml
<podcast:remoteItem feedGuid="abc123..." itemGuid="xyz789..."/>
```

- **feedGuid**: Unique identifier for the source podcast feed
- **itemGuid**: Unique identifier for the specific track/episode within that feed
- **feedUrl** (optional): the song feed's URL, the spec's fallback, so an app need not look the feed up (Chad, 2026-12-14). The scripts here write it as `feedGuid feedUrl itemGuid` when they know it, and a song with no URL stays in with its feedGuid only. The daily show playlists get it from `musicL-playlist-updater`.

`feed_urls.py` is the shared helper. `lookup()` asks Podcast Index through `POST https://www.boostmebitch.com/api/by-guid/batch` (no key; 100 guids a call, 30 calls a minute) and never raises: a failed call gives no URL and never stops a script or drops a song. `clean_url()` strips the URL (PI keeps pasted whitespace) and encodes it. Where each script takes the URL:

- `generate_onlyboosts_top_songs.py`: the chart row's `show.feed` (it had this before `feed_urls.py`).
- `generate_nate_johnivan.py`: the album feed URL it read the tracks from. No lookup.
- `generate_three_thirty_three.py`: the feed URL that Podcast Index gave in the scan (`state/3-33-songs.json`). No lookup.
- `generate_hgh_hitsgiving.py`: a fresh lookup; for a feed the lookup does not answer, the URL its published file holds.
- `generate_greatest_hits.py`: the show playlists first, then the URL its published file holds, then a lookup of the rest only. So CI makes almost no lookups, and an outage never removes a URL. 47 of 1,192 feeds had no PI record on 2026-12-14.

### Feed Headers

Each playlist feed must include:
- `<podcast:medium>musicL</podcast:medium>` - Identifies this as a music playlist
- `<podcast:guid>` - Unique identifier for the playlist
- `<podcast:txt purpose="source-feed">` - Link to the original/source RSS feed (when applicable)
- `<podcast:txt purpose="npub">` - The maker's npub, on a playlist ChadF made by hand that is not a show playlist (today Nate Johnivan & Bands and 3:33; `OWNER_NPUB` in `generate_nate_johnivan.py`). Boost Me Bitch lists a curated playlist that names the signed-in npub in that person's "Your music playlists" (Chad, 2026-12-14). It is the same tag that BMB's own playlist feeds write. The show playlists do not carry it: they stay in BMB's public "Curated music playlists" list.
- Standard RSS metadata: title, description, image, author, etc.

### GitHub Pages Deployment

The repository is configured to serve the `docs/` folder via GitHub Pages:
- Settings → Pages → Build from branch → `main` / `docs`
- All XML feeds and assets are publicly accessible via raw.githubusercontent.com URLs

## References

- **Podcast Namespace Spec**: https://github.com/Podcastindex-org/podcast-namespace/blob/main/docs/tags/medium.md
- **Medium Types List**: https://github.com/Podcastindex-org/podcast-namespace/blob/main/docs/tags/medium.md#list-mediums
- **Podcasting 2.0**: https://podcasting2.org/
- **Podcastindex Organization**: https://github.com/Podcastindex-org
- **Podverse**: https://github.com/podverse

## Automation

### Greatest Hits Playlist

The **Greatest Hits** playlist is automatically regenerated via GitHub Actions workflow.

**How It Works**:
- The playlist is computed/aggregated from all 10 individual playlists
- Script `generate_greatest_hits.py` analyzes all `docs/*-music-playlist.xml` files
- Tracks are ranked by play count across all playlists (minimum 2 plays to be included)
- Output: `docs/Greatest-Hits-music-playlist.xml`
- Artwork: `docs/Greatest-Hits-music-playlist.png`
- Source feed points to this GitHub repository

**Update Triggers**:
1. **Automatic (Push)**: Runs when any individual playlist is updated in `docs/*-music-playlist.xml`
2. **Weekly Fallback**: Every Sunday at 3 AM UTC (catches missed updates)
3. **Manual**: Via GitHub Actions UI → "Update Greatest Hits Playlist" → Run workflow

**Workflow Location**: `.github/workflows/update-greatest-hits.yml`

**What Happens**:
- Regenerates the playlist using Python script
- Only commits if `Greatest-Hits-music-playlist.xml` actually changed
- Uses github-actions bot identity for commits
- Commit message: "Auto-update Greatest Hits playlist - Recomputed from latest playlists"

### OnlyBoosts Top Songs Playlists

Two playlists come from the charts at https://onlyboosts.social/music/songs:

- `docs/onlyboosts-top-songs-playlist.xml`: the top 100 songs of all time (`range=all`).
- `docs/onlyboosts-top-songs-month-playlist.xml`: up to 100 songs of the last 30 days (`range=1m`). The window trails, so it is not the calendar month. It held 93 songs on 2026-11-05, and 88 of them had one booster, so it is often the whole chart.

`.github/workflows/update-onlyboosts-top-songs.yml` rebuilds both every Monday at 05:00 UTC with `generate_onlyboosts_top_songs.py`, and commits only when a list changed. A pull request that changes the script or the workflow runs the whole build and pushes nothing. `PLAYLISTS` in the script names each list.

- **These playlists are not submitted to Podcast Index. That is Chad's decision (2026-11-04).** Do not call `add/byfeedurl` or `pubnotify` for them, do not send a Podping, and do not move them into the updater's daily run, which does both. So boostmebitch shows them as "NOT IN PI · PREVIEW".
- The data is `GET https://onlyboosts.social/api/v1/episodes?medium=music&sort=chart&range=<range>`, the call that page makes. A row's `show.guid` is the `feedGuid` and its `guid` is the `itemGuid`. The site's source is https://github.com/ReedBTC/onlyboosts.
- A row becomes a track when Podcast Index holds it, its feed confirms both guids, and its audio file answers. On a clear failure (HTTP 404 or 410, no such item in a feed that was read, a "no" from Podcast Index) the next row on the chart takes its place, so the all-time list can reach below rank 100. A song returns by itself when it passes again.
- **No answer is not a failure.** A timeout, HTTP 403, 429 or 5xx proves nothing about the song, so the row stays and the log marks it `KEPT`. Hosts time out for the GitHub runner while they answer elsewhere, and one such run would otherwise drop real songs for a week. A feed host that stays silent is not asked again in that run.
- The Podcast Index question goes through `POST https://www.boostmebitch.com/api/episode-by-guid/batch`, so no key is needed. If that route changes, the run fails and writes nothing.
- A run updates both files or neither. More than 20 skipped rows or more than 20 `KEPT` rows on a chart, too few tracks (`min_tracks`), or a failed chart or lookup request stops the run and writes nothing, so an outage cannot empty a list.
- Each run replaces the whole list, because a chart must be able to drop a song. The dates move only when the list moved.
- Keep the file names free of `-music-playlist`, and do not add a `source-feed` tag. The script's docstring gives the reasons.

### Homegrown Hits Hitsgiving Playlists

`docs/HGH-hitsgiving-<year>-playlist.xml` holds the songs of one Hitsgiving episode of Homegrown Hits (the show's Thanksgiving special), in play order. 2024 is Episode 62, 2025 is Episode 112 and 2026 is Episode 160. They are supplements to `HGH-music-playlist.xml`, which keeps the songs of every episode (Chad, 2026-11-26). Episode 11 (2023) was a Thanksgiving show, not a Hitsgiving, and Chad left it out.

- `generate_hgh_hitsgiving.py` builds them from the episode's `valueTimeSplit` remoteItems in the HGH feed. It runs by hand only, with no workflow. To add a year, add a line to `EPISODES`, then follow the docstring. A new year also needs a StableKraft PR (`stablekraft-app`, the pattern of its PR #322). Boost Me Bitch reads the publisher feed and needs no change.
- Each song must resolve in Podcast Index (through the boostmebitch batch route), or the run writes nothing. A song whose audio is gone stays in, as the episode played it (Chad, 2026-11-26: "put the dead songs in"). 5 songs hosted on RSS Blue answer HTTP 410, and their feeds too.
- The art is a still frame of the episode's own animated GIF (Chad asked for the episode art). The GIFs are 15 to 19 MB, too large to use as is.
- Keep the file names free of `-music-playlist`, `-muic-playlist` and `-musicl-`, and do not add a `source-feed` tag. With either, the updater's daily run takes the file for a show playlist and rebuilds it from the whole HGH feed. Greatest Hits does not count them: their songs are already in the HGH playlist.
- They are in the publisher feed, with the back-link, and in Podcast Index: 2024 is feed 8131749, 2025 is 8131750 and 2026 is 8132371. Chad adds each new year by hand at https://podcastindex.org/add. On 2026-11-26 a keyless `hub/pubnotify` did not add them (not in PI 16 minutes later), and the API key cannot call `add/byfeedurl` (HTTP 401, a read key). That form has a captcha: agents never automate it and never work around PI's checks. The script itself never submits. Podcast Index has no delete.
- Give Chad the feed URL on a line by itself, and after his add check the URL that PI stores (`podcasts/byguid`). PI keeps pasted whitespace: feed 8132371 went in with three spaces before `/refs`, from a URL that a chat had broken across lines. GitHub serves that address, so PI reads the feed. Boost Me Bitch finds such a feed by its guid (boostmebitch #703); another app that looks a feed up by its URL does not.

### Nate Johnivan Playlist

`docs/nate-johnivan-playlist.xml` ("Nate Johnivan & Bands", guid `cf2a142f-8252-5e23-822f-4a97d7085b9f`) holds every track of Nate Johnivan and of his bands Death by Lions, Drawing Monsters, Monkey Robot War, R.A.T.A.H. and Red Arrow Highway (Chad, 2026-12-10). 160 tracks on 2026-12-10.

- `generate_nate_johnivan.py` builds it from the six Wavlake artist publisher feeds (`https://wavlake.com/feed/artist/<id>`, in `ARTISTS`), so a new album joins on the next run. It runs by hand only, with no workflow: run it when Nate releases something. `EXTRA_FEEDS` adds feeds on other hosts (the Death by Lions music video on Behind the Sch3m3s, which pays `natejohnivan@fountain.fm`). `--art` remakes the cover grid, each cover once: a near-identical cover (perceptual hash, `SAME_COVER_BITS`) is left out (Chad, 2026-12-10). It needs Pillow and the macOS Arial Bold font.
- The art file is `docs/nate-johnivan-playlist-art-<hash>.jpg`, with the first 8 hex digits of the image's sha256. Apps and image proxies cache an image by its URL: after PR #20 replaced the art under the same name, Boost Me Bitch still showed the old one. So new art must get a new file name. `--art` writes the new file, deletes the old one and writes the new name into the feed, the publisher feed (`feedImg`) and `docs/index.html`. A run without `--art` reads the name from the one art file in `docs/`.
- Order (Chad): artists A to Z, albums oldest first, tracks by track number. Each album starts with a `podcast:txt purpose="episode"` marker. Keep every duplicate (Chad): demos, "The Whole Story", the Fountain Artist Takeover.
- A track that Podcast Index does not hold is left out and named in the output ("Safe Some Place", feed `b1868801-…`, on 2026-12-10). It returns by itself when PI holds it.
- R.A.T.A.H. (Wavlake writes "R.a.t.a.h.") has one album, "A Relationship in 3 Parts" (PI feed 6937243), which credits "Vox and Guitar: Nate Johnivan". Chad added it later on 2026-12-10.
- Cole Hansen's solo albums do not go here (Chad, 2026-12-10). He sang in Drawing Monsters, but his albums do not credit Nate.
- The Wavlake value blocks all pay one Wavlake node, so they do not identify an artist. The artist page and the publisher feed do.
- Keep the file name free of `-music-playlist`, `-muic-playlist` and `-musicl-`, and do not add a `source-feed` tag, for the same reasons as the Hitsgiving playlists.

### 3:33 Playlist

`docs/3-33-playlist.xml` ("3:33", guid `7ae0b795-dd92-5809-a065-70710a4e0c58`) holds songs that are exactly 3 minutes and 33 seconds long (213 seconds, the length that the feed states). Chad asked for it on 2026-12-18. 184 songs on that day, from 207 candidates.

- `generate_three_thirty_three.py` builds it by hand only, with no workflow (about 5 minutes). The candidates are in `state/3-33-songs.json`. `--scan` finds them again: it reads every music feed in Podcast Index (358 calls, about 8 minutes) with the key from the Keychain, so it runs on the Mac mini only. Without `--scan` no key is needed.
- A song stays only when Podcast Index and its live feed still say 213 seconds and its audio answers. A song that fails is left out and named in the output, and returns by itself when it passes. A song with no value block stays in.
- One entry per song. Artist and title do not find every copy: a label feed writes other titles (Crem Road), and JÄST ("In The Thrill Of The Night") and D.D.Jones ("Rust" and "Holy Water") each put one file up twice under two titles. So the script also compares the audio address, and, for one artist, the file size with the first 64 KB.
- The newest feed wins, except where `PREFERRED_FEEDS` names the artist's own.
- Order: artists A to Z, never more than 2 songs of one artist in a row; the next ones of that artist are spread over the list.
- Channel `<itunes:explicit>` is `true` when a song in it is explicit.
- The audio check leaves out the OP3 prefix of the address, so it does not count as a download.
- The art is a PNG with the hash in its name, as for the Nate Johnivan playlist. `--art` makes it again and writes the new name everywhere.
- It is not in Podcast Index, and no podping was sent (2026-12-18): Chad decides that.
- Keep the file name free of `-music-playlist`, `-muic-playlist` and `-musicl-`, and do not add a `source-feed` tag, for the same reasons as the Hitsgiving playlists.

## Common Tasks

Since this is a static repository, there are no build or test commands. Common operations:

1. **Add a new playlist**: Create a new XML file in `docs/` following the musicL format. Add it to the publisher feed, and add the `<podcast:publisher>` back-link to the playlist. Do both, or apps ignore the link.
2. **Update playlist tracks**: Edit the XML file to add/remove `<podcast:remoteItem>` entries
3. **Update artwork**: Add `.webp` or `.png` files to `docs/` and reference them in the feed's `<image>` tag
4. **Regenerate Greatest Hits**: Run `python3 generate_greatest_hits.py` (or wait for automatic workflow)
5. **View locally**: Open `docs/index.html` in a browser or serve with any static server (e.g., `python3 -m http.server`)

## Notes

- **One User-Agent for every script request**: `USER_AGENT` in `user_agent.py`, `chadf-musicl-playlists/<APP_VERSION> (+https://chadfarrow.github.io/chadf-musicl-playlists/)`. `generate_onlyboosts_top_songs.py`, `generate_hgh_hitsgiving.py`, `generate_three_thirty_three.py` and `feed_urls.py` (which the other generators import) import it, so run them from this folder as `python3 <script>` (not `python3 -I`, which drops the folder from the import path). The repo has no package file, so `APP_VERSION` there is its version. No email, no browser name: until 2026-11-27 both scripts sent `Mozilla/5.0 (compatible; chadf-musicl-playlists; +<GitHub URL>)`, and every probed host gave the same answer for the new name. A change to `user_agent.py` runs the OnlyBoosts build in CI, as a change to its script does.
- The `.cursorrules` file references an unrelated tech stack (React, Vite, Firebase, etc.) - these are **NOT** used in this repository and can be ignored
- `PORT_HANDLING.md` contains documentation for an unrelated volo-app project - this is legacy and not relevant to the musicL playlists
