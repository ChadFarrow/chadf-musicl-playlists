# MusicL Playlist Feeds

This file lists all available playlist feeds in this repository.

## Music Playlist Feeds

1. **b4ts-music-playlist.xml** - `docs/b4ts-music-playlist.xml`
2. **flowgnar-music-playlist.xml** - `docs/flowgnar-music-playlist.xml`
3. **HGH-music-playlist.xml** - `docs/HGH-music-playlist.xml` (Homegrown Hits Podcast)
4. **IAM-music-playlist.xml** - `docs/IAM-music-playlist.xml`
5. **ITDV-music-playlist.xml** - `docs/ITDV-music-playlist.xml` (Into The Doerfel-Verse Podcast)
6. **LT-music-playlist.xml** - `docs/LT-music-playlist.xml` (Lightning Thrashes)
7. **MMM-music-playlist.xml** - `docs/MMM-music-playlist.xml`
8. **MMT-muic-playlist.xml** - `docs/MMT-muic-playlist.xml`
9. **OBSH-music-playlist.xml** - `docs/OBSH-music-playlist.xml` (The OnlyBoosts Social Hour)
10. **SAS-music-playlist.xml** - `docs/SAS-music-playlist.xml`
11. **TFT-music-playlist.xml** - `docs/TFT-music-playlist.xml` (Two for Tunestr)
12. **upbeats-music-playlist.xml** - `docs/upbeats-music-playlist.xml`

## Homegrown Hits Specials

Supplemental musicL playlists of Homegrown Hits: one for each Hitsgiving episode (the show's Thanksgiving special), with every song of that episode in play order. They do not replace `HGH-music-playlist.xml` above, which keeps the songs of every episode. `generate_hgh_hitsgiving.py` builds them by hand from the episode; the updater's RSS loop does not take them.

1. **HGH-hitsgiving-2024-playlist.xml** - `docs/HGH-hitsgiving-2024-playlist.xml` (Homegrown Hits - Hitsgiving 2024, Episode 62)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/HGH-hitsgiving-2024-playlist.xml
2. **HGH-hitsgiving-2025-playlist.xml** - `docs/HGH-hitsgiving-2025-playlist.xml` (Homegrown Hits - Hitsgiving 2025, Episode 112)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/HGH-hitsgiving-2025-playlist.xml
3. **HGH-hitsgiving-2026-playlist.xml** - `docs/HGH-hitsgiving-2026-playlist.xml` (Homegrown Hits - Hitsgiving 2026, Episode 160)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/HGH-hitsgiving-2026-playlist.xml

## Artist Playlist Feeds

musicL playlists of one artist's whole catalog, built by hand with a script. The updater's RSS loop does not take them.

1. **nate-johnivan-playlist.xml** - `docs/nate-johnivan-playlist.xml` (Nate Johnivan & Bands: every track of Nate Johnivan, Death by Lions, Drawing Monsters, Monkey Robot War and Red Arrow Highway, by artist A to Z)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/nate-johnivan-playlist.xml
   - To rebuild after a new release: `python3 generate_nate_johnivan.py`.

## Theme Playlist Feeds

musicL playlists of songs that have one thing in common, built by hand with a script. The updater's RSS loop does not take them.

1. **3-33-playlist.xml** - `docs/3-33-playlist.xml` (3:33: songs that are exactly 3 minutes and 33 seconds long)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/3-33-playlist.xml
   - To check the songs again: `python3 generate_three_thirty_three.py`. To look for new ones too: add `--scan`.

## Chart Playlist Feeds

musicL playlists built from a public chart, not from a source RSS feed. The updater's RSS loop does not take them.

1. **onlyboosts-top-songs-playlist.xml** - `docs/onlyboosts-top-songs-playlist.xml` (Top 100 Songs on OnlyBoosts: the all-time chart at [onlyboosts.social/music/songs](https://onlyboosts.social/music/songs), without the songs that can no longer play)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/onlyboosts-top-songs-playlist.xml
   - A GitHub Action rebuilds it every Monday. To rebuild by hand: `python3 generate_onlyboosts_top_songs.py`.
   - Not submitted to Podcast Index, on purpose.
2. **onlyboosts-top-songs-month-playlist.xml** - `docs/onlyboosts-top-songs-month-playlist.xml` (Top Songs This Month on OnlyBoosts: the chart for the last 30 days at [onlyboosts.social/music/songs?range=1m](https://onlyboosts.social/music/songs?range=1m), without the songs that can no longer play)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/onlyboosts-top-songs-month-playlist.xml
   - The same Action and script rebuild it. Not submitted to Podcast Index, on purpose.

## PodcastL Playlist Feeds

Playlists of full podcast episodes (`<podcast:medium>podcastL</podcast:medium>`), kept separate from the musicL music playlists above.

1. **smallgroup-shows-playlist.xml** - `docs/smallgroup-shows-playlist.xml` (Small Group Shows: the latest episodes from every show on [smallgroupscoop.com/shows](https://smallgroupscoop.com/shows/), newest first)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/main/docs/smallgroup-shows-playlist.xml
2. **localbitcoins-community-playlists.xml** - `docs/localbitcoins-community-playlists.xml` (LocalBitcoiners Community Playlist: podcast episodes boosted by the Local Bitcoiners community)
   - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/main/docs/localbitcoins-community-playlists.xml

## Publisher Feed

- **chadf-musicl-publisher.xml** - `docs/chadf-musicl-publisher.xml` (Publisher feed. It lists every musicL playlist in this repo, the Homegrown Hits specials, the Nate Johnivan playlist and the 3:33 playlist included, except the two OnlyBoosts Top Songs chart playlists, and each listed playlist links back to it with `<podcast:publisher>`. It can also list ChadF's Boost Me Buddy playlists, one way: they link back to their Boost Me Buddy publisher feed. None is listed since 2026-12-04, when Chad deleted the two that were.)
  - Feed URL: https://raw.githubusercontent.com/ChadFarrow/chadf-musicl-playlists/refs/heads/main/docs/chadf-musicl-publisher.xml

## OPML

- **small-group-scoop-shows.opml** - `docs/small-group-scoop-shows.opml` (The 19 Small Group Scoop shows, to import into a podcast app. A fixed list: nothing updates it.)
  - URL: https://chadfarrow.github.io/chadf-musicl-playlists/small-group-scoop-shows.opml

## Notes

- All playlist XML files are located in the `docs/` directory
- Some playlists have corresponding artwork files (`.webp` format)
- The publisher feed lists every musicL playlist feed (not the podcastL or OnlyBoosts Top Songs chart playlists), and each one links back to it
- Playlists are updated automatically from their source RSS feeds
- podcastL playlists are generated by their own aggregator steps in the daily update, not from this list (only musicL playlist IDs here are read by the updater)