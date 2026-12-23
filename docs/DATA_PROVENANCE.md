# Data provenance and source coverage — 2026-11-21

The source bundle is independently verifiable against the URLs below. **Both-season snapshots were imported and committed** after a successful upstream job on November 21, 2026 ([evidence](https://github.com/jviola1019/hypothetical_cfb/actions/runs/44877761545)). The website still checks availability and schema on each load; absence or a future failed refresh must never be silently ignored.

| Scope | Source | Observed coverage from inspected source | Limitations |
|---|---|---|---|
| 2026 FBS programs and game results | https://github.com/sportsdataverse/cfbfastR-data/blob/main/schedules/csv/cfb_schedules_2026.csv | 138 distinct FBS team names; 888 schedule records, 752 scored; latest completed score `2026-11-15T18:00:00Z`, **not current through Nov 21** | Scores are descriptive season-to-date; no play-by-play opponent adjustments; many 2026 future games unplayed |
| 2025 FBS programs and game results | https://github.com/sportsdataverse/cfbfastR-data/blob/main/schedules/csv/cfb_schedules_2025.csv | 136 distinct FBS team names; 3,831 records, 3,829 scored (includes non-FBS opposition); completed season | Retrospective only; cross-season roster membership differs |
| Current 2026 FBS names/positions | https://github.com/sportsdataverse/cfbfastR-data/blob/main/rosters/csv/cfb_rosters_2026.csv | Public CSV is ~5.1 MB; 138/138 FBS schools, **15,187** roster-listed athlete names in the validated 2026 import | Source-reported position does not establish participation, depth chart, availability or usage; review underlying reuse terms |
| Supplemental 2026 school roster | https://github.com/fakhar-ud-din/ncaapyscraper/releases/latest | Most recent seen release `2026-11-16`; school JSON reports athletics rosters; pipeline uses it over a populated primary roster only when >=70 names, >=80% of baseline, and adequate position breadth | Schools update at different times; absence/injuries not verified; MIT source code license is not blanket player likeness rights |
| 2025 school-matched roster identities | https://github.com/sportsdataverse/cfbfastR-data/blob/main/rosters/csv/cfb_rosters_2025.csv | 136/136 FBS roster lists, **15,415** names, from the 2025 season only | Historical, not 2026 membership, injury status, or modeled player usage |
| 2025 athlete identities / historical seasonal totals | https://github.com/Dharit13/NCAA_2025-26-Season-Dataset | ~72,512 published football roster records per source codebook; actual import may vary | CC0 compilation; no permission for athlete images, endorsement or NIL; individual games not reconstructed |
| Manually audited 2025 school references | https://olemisssports.com/sports/football/stats/2025, https://georgiadogs.com/sports/football/stats/2025, https://rolltide.com/sports/football/stats/2025, https://iuhoosiers.com/sports/football/stats/2025 | Ole Miss, Georgia, Alabama, Indiana only, available as site fallback | Historical only; not carried forward to 2026 |

A *program catalog* is not the same as a *validated roster*, and a *roster* is not a *calibrated individual-stat model*.

## Pipeline and data contracts

The `scripts/import_season_schedules.py` importer accepts CSV games with unique `game_id`, season/date, FBS division, valid non-tied scores, and source team identifier. Records after the execution cutoff are excluded; futures are never treated as played. It emits per-school games/wins/losses and scored/conceded points per game, with `lastCompletedGame` and full source URL. `public/data/season-{2025,2026}.json` records are read-only and validated again in-browser.

The `scripts/import_2026_rosters.py` importer successfully processed the 2026 roster source across 138 school IDs and 15,187 full-name rows. The final quality-gated selection used **101 weekly school reports** and **37 primary CFBD roster lists**, with the per-school source choice shipped in `schoolSources`. It accepts 2026 roster CSV, plus an optional ZIP release. It only extracts a minimal first/last/full name and allowed football position labels, reads ZIP members in memory with entry/size limits (never extracts files), rejects HTML-like names, deduplicates and creates `public/data/rosters-2026.json`. School keys are normalized with bounded explicit aliases. A weekly roster replaces, rather than merges with, a previous roster only when it supplies at least 70 usable names, at least 80% of the corresponding primary CSV count, and adequate position-category breadth; a newer truncated school feed is rejected in favor of the more complete primary roster. `2026` names are **never inferred from the 2025 roster**. No photographs are distributed.

The `scripts/import_ncaa_roster.py` parses the 2025 CC0 data for independent validation. The **displayed 2025 archive** is produced by `scripts/import_2025_rosters.py` using source-year-matched SportsDataverse 2025 roster CSV, achieving 136/136 FBS schools in the verified refresh. Raw source files aren't retained in the static site. Duplicate games or invalid file fields fail the refresh instead of silently contaminating a forecast.

## Caveats

No free no-key live roster/availability API with universal accuracy is established. CollegeFootballData offers a free-key authenticated service; an API key belongs in a separate secure backend, not GitHub Pages. Sourced season-ending averages are not point-in-time model features and cannot substantiate a valid pregame backtest. No sourced 2026 athlete stat model currently exists; all player props are **illustrative synthetic outcomes** with verified names only when a roster snapshot is loaded.

Retrieval/inspection date: **November 21, 2026**. Upstream rows may be modified; the publish pipeline must update data metadata and run validation on each refresh.

## v0.7 player/event data rights and observed statistics

The upstream `cfbfastR-data` play-level CSVs for 2025 and 2026 originate from CollegeFootballData. CollegeFootballData's [August 12, 2026 Terms](https://collegefootballdata.com/terms) permit certain derived outputs and reasonable app display, but prohibit public bulk raw API mirror/redistribution. The `cfbfastR` *software* MIT license does **not** automatically license all underlying datasets. Accordingly, the new optional pipeline reads play-level records into temporary GitHub Actions files, computes source-constrained player aggregates, **publishes no individual game event logs**, and discards raw downloads at job completion. Each school output contains at most 12 athletes with >=3 games featuring a recorded statistic; each output only displays sample size, mean, percentiles and retrospective hit counts. This does not establish official game participation or current availability.

*Source:* https://github.com/sportsdataverse/cfbfastR-data/tree/main/player_stats/csv (2025–2026 files); retrieval from public GitHub during the refresh job. The published JSON manifest includes season, source URL, SHA256 of the source CSV, processed-row counts, date cutoff and number of summaries. **An unread raw feed/contract or absent data license does not justify distributing a replacement corpus.** Consult counsel/provider before republishing season-wide participant rosters from earlier versions.

*Model source:* public schedule CSVs 2023–2026, https://github.com/sportsdataverse/cfbfastR-data/tree/main/schedules/csv; the 2026 source may lag November 21. Results are descriptive snapshots and all pregame evaluation features are updated only after the relevant scored game.

## Art and motion assets

Every visual asset that ships must be original or openly licensed, with its licence in the
repository. No league, conference, bowl, playoff or school logos or marks, and no real
player names, numbers or likenesses on art.

| Asset | Source and licence | Added | Notes |
|---|---|---|---|
| Barlow Condensed, 400/600/700/800/900 normal and 700/900 italic (`public/fonts/barlow-condensed-*.woff2`) | The Barlow Project Authors, SIL OFL 1.1 (`public/fonts/OFL-BarlowCondensed.txt`), no Reserved Font Name | Phase 2 | Self-hosted Latin subset; method in `public/fonts/README.md` |
| Roboto Condensed, variable weight 400–900 (`public/fonts/roboto-condensed-wght-400-900.woff2`) | The Roboto Project Authors, SIL OFL 1.1 (`public/fonts/OFL-RobotoCondensed.txt`), no Reserved Font Name | Phase 2 | Self-hosted Latin subset, weight axis limited to 400–900 |
| "GRIDIRON LAB 26" wordmark, menu slabs, floodlight scan, ticker (`src/design/layers/09-shell.css`) | Original to this project; CSS gradients, clip-path and type set in the fonts above. No image files | Phase 3 | The 26 is the project's own jersey motif, not a real player's number. No league, conference, bowl or school mark is drawn or imitated |
| Title backdrop (`public/assets/night-stadium.svg`, reused) | Existing repository asset, reused unchanged | Phase 3 | Still under the D4 review below; no new image file was added |
| Shell motion (view-transition slide, slab highlight sweep, start-prompt pulse, ticker crawl) | Original CSS keyframes, transform and opacity only | Phase 3 | Full, Reduced and Off settings; Reduced and Off remove every loop |
| Player renders (`public/assets/{qb,runner,defender}-{hero,mask,detail,chart}.webp`) | Original 3D gear, poses and lighting by this project, rendered offline with Blender 5.3.1. Body shape from the MakeHuman base mesh and targets, CC0 1.0, taken from the `anny` 0.6.2 package's `mpfb2` data | Phase 4a; defender added in Phase 4b | Replaces the earlier QB and runner images. Generic faces, not modelled on anyone. Generator: `tools/player_render/` |
| Game Day intro and drive tracker (`src/gamedayIntro.js`, `src/driveTracker.js`, `src/design/layers/11-game-screens.css`) | Original CSS shapes and motion; reuses the existing generic stadium image `public/assets/retro-night-stadium.webp` | Phase 4b | School names are plain text on slabs in the kit colours. No new image, logo, broadcast mark or league name |
| Uniform designs (`src/uniformDesign.js`): school name in plain Barlow Condensed, block 26, stripes, trim | Original layout and digit shapes; colours from `src/teamKits.js` plus white, black and grey | Phase 4a | Illustrative, not real 2026 uniforms. No logos, wordmark lettering, conference patches or manufacturer marks. The only number is 26 |

The two families replace the same faces the page loaded from Google Fonts before Phase 2,
so the site no longer contacts any third-party host at runtime. Earlier art in
`public/assets/` predates this table; it is reviewed in a later phase (decision D4).
