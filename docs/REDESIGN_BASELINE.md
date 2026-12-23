# Redesign baseline (Phase 0)

Recorded on 2026-12-12 against `main` @ `7ae82b3`, before any redesign change. Later
redesign PRs compare against these numbers. Everything here was measured by running
the repository; nothing is estimated unless marked.

## 1. Gates on the baseline branch

Run locally on the Phase 0 branch (baseline code plus the new golden test and harness only):

| Command | Exit | Result |
|---|---|---|
| `npm run check` | 0 | OK |
| `npm test` | 0 | 178 tests: 178 pass, 0 fail, 0 skipped, 0 todo (172 existing + 6 golden) |
| `npm run audit:data` | 0 | OK |
| `python3 -m unittest discover -s tests -p 'test_*.py'` | 0 | 46 OK |
| `python3 scripts/sync_data_manifest.py --check` | 0 | OK |
| `npm run build` | 0 | OK |

CI jobs on `.github/workflows/ci.yml` must also be green on the PR head; see the PR.

## 2. Model golden (`tests/model_golden.test.js`)

- Fixture: `tests/fixtures/model-golden-7ae82b3.json`, written once by
  `node scripts/generate_model_golden.mjs` on this baseline.
- Covers 24 seeded matchups (all three venues, 2025 and 2026 seasons, pace and
  strength-shift variants, one research-conditioned `pregameScoring` game). Each
  records the final score, scoring mode and SHA-256 of the full `simulateGame`
  output, plus a 120-game `simulateBatch` pA and hash. It also covers one seeded
  tournament for every bracket format (2, 4, 8, 12, 16, 24 (CFP and FCS-style), 32,
  48, 64, 68, 96, 128, 138), recording the champion, game count (N−1) and a hash of
  every round.
- Two contexts: **code-only** (no snapshots installed) and **pinned-7ae82b3** (the
  frozen research and season snapshots in `tests/fixtures/`). Live `public/data` is
  deliberately not an input. The weekly refresh therefore cannot break the golden test,
  and only an engine or tournament code change can. This is stricter than "fails if
  outputs differ while public/data is unchanged": outputs are compared no matter what
  the live data does.
- The fixture also records SHA-256 hashes of all 288 `public/data/**/*.json` files at
  `7ae82b3`, for reference. The UI-PR data gate is the
  `git diff --stat origin/main -- … public/data` check, which must stay empty.
- **Verified sensitivity:** editing one golden score fails the code-only check, and
  changing the engine's home-field constant from 55 to 56 Elo fails both
  pinned-context checks. Both edits were reverted.
- Do not regenerate the fixture to make the test pass. A golden diff is a model change.

## 3. Screens

Harness: `tests/redesign_baseline_browser.py`. It captures Game, Playoffs and Model &
Validation at 320, 390, 430, 768, 1024, 1366 and 1920 px. In CI it runs in both
Chromium and WebKit (job `redesign-baseline`, artifact `redesign-baseline`).

Local run (Chromium 158 headless, this session; WebKit is not installed here):
21 screenshots, **0 px page-level horizontal overflow on every tab at every width,
0 uncaught page errors**.

Observed while reviewing, and left unchanged: at 1024 px the bracket board clips the
champion panel at its right edge inside the board's own scroll area. This is not
page-level overflow.

## 4. Phone performance (Chromium, local run)

Profile: Pixel-class 412×915 @2.625×, mobile and touch, 4× CPU throttle (CDP), and
DevTools-style Slow 4G (562.5 ms latency, 1.44 Mbps down, 675 kbps up). The site is
served by the harness's own gzip (level 6) static server, as GitHub Pages compresses.
Byte sizes are gzip level 6 as computed by Python. Three local runs are shown where
they varied.

| Metric | Baseline | Budget (brief §7.4) |
|---|---|---|
| LCP | 5.67 to 5.72 s | ≤ 2.5 s |
| CLS after load | 0.0002 | ≤ 0.1 |
| Interaction-to-paint proxy, tap on PLAYOFFS | 600 to 760 ms | ≤ 200 ms |
| Long tasks during load | 4 to 6, max 632 to 708 ms, total about 1.9 s | none over 50 ms in transitions |
| Long tasks during the tab transition | 1 to 2, max 160 to 246 ms | none over 50 ms |
| First-load JS (25 main-thread modules) | 245.1 KB raw, **89.0 KB gzip** | ≤ +10% of baseline |
| Worker (`worker.js`, loaded at start) | 2.8 KB raw, 1.1 KB gzip | |
| First-load CSS, local (8 stacked files) | 241.9 KB raw, **61.7 KB gzip** | ≤ 45 KB after Phase 2 |
| First-load CSS, Google Fonts (6 stylesheets via `@import`) | 89.2 KB raw, 5.0 KB gzip | 0 after Phase 2 |
| Fonts (all remote, `fonts.gstatic.com`) | 6 woff2 at load plus 1 on the Playoffs tab, 187.6 KB | ≤ 120 KB, self-hosted |
| Images at load | 7 files, 172.6 KB (largest: `retro-night-stadium.webp` 80.6 KB) | new art ≤ 150 KB |
| Data JSON at load | 12 files, 304 KB gzip; `rosters-2026.json` 136 KB and `rosters-2025.json` 137 KB | |

Notes:
- The brief estimated about 81 KB of JS and 53 KB of CSS, gzipped. Measured here with
  gzip level 6 on the actual first-load request set, it is 89.0 KB and 61.7 KB.
  Later PRs use the same harness and method, so the comparison is like for like.
- There are **6** remote Google Fonts stylesheets, not 4. They load through `@import`
  inside the local CSS and pull in more families than the four named in the brief.
  Phase 2 removes all of them.
- About 273 KB gzip of the startup data is the 2025 and 2026 roster files. This is the
  largest single network cost on Slow 4G. It is noted for the performance pass and is
  not changed here (`public/data` stays byte-identical in UI phases).
- The baseline is far over the brief's phone budgets on LCP, the tap response and long
  tasks. Phases 2 to 7 should report against these numbers, not assume the budgets
  already hold.
- Desktop numbers, WebKit performance (no CDP) and real iPhone or Android hardware
  are **not measured**.

## 5. Reproduce

```bash
npm run build
pip install playwright==1.57.0   # CI uses mcr.microsoft.com/playwright/python:v1.57.0-noble
GRIDIRON_ENGINES=chromium,webkit python3 tests/redesign_baseline_browser.py
# output: /tmp/redesign-baseline/{baseline.json,screens/*.png}
```

## 6. Phase 2 measurement (tokens, single bundle, self-hosted fonts)

Same harness, same local Chromium, same profile. One run each; single runs vary, so
treat differences under about 10% in timing as noise.

| Metric | Phase 0 baseline | Phase 2 | Budget |
|---|---|---|---|
| First-load CSS | 61.7 KB gzip in 8 files, plus 5.0 KB from 6 Google stylesheets | **36.9 KB gzip, 1 file** (`src/design/bundle.css`, 183.9 KB raw) | ≤ 45 KB, met |
| Remote font or style hosts | `fonts.googleapis.com`, `fonts.gstatic.com` | **none** | 0, met |
| Fonts at first load | 6 woff2, 187.6 KB, remote | **6 woff2, 96.2 KB**, self-hosted (the same six faces) | ≤ 120 KB, met |
| Fonts shipped in total | n/a | 8 files, 124,964 bytes; `barlow-condensed-400` (13.5 KB) loads only for `<option>` text in an open desktop dropdown | see the PR note |
| First-load JS | 89.0 KB gzip plus worker 1.1 KB | 90.1 KB gzip including the worker (same 26 files) | unchanged |
| LCP | 5.67–5.72 s | 5.04 s | ≤ 2.5 s, still not met |
| Long tasks during load | 4–6, max 632–708 ms | 7, max 691 ms | not met |
| Menu tap to next paint (proxy) | 600–760 ms | 808 ms | not met; within run-to-run noise of this harness |

Rendering is unchanged: `tests/css_bundle_equivalence_browser.py` compares the computed
style of every element, plus `::before` and `::after` wherever they generate a box,
between the pruned bundle and the unpruned concatenation of the eight former files. It
covers 10 states (the game tab, its 4 sub-tabs, the 12- and 138-team brackets, the
finished ceremony, the trophy case and research) at 320, 768 and 1366 px.

## 7. Phase 3 measurement (shell: title, main menu, settings, motion system)

Same harness and profile (Pixel-class phone, Slow 4G, 4x CPU throttle), one local Chromium
run. The game screen is now entered at `#/play`; `#/` is the new title screen. The
`title` row is measured separately with the same profile.

| Metric | Phase 2 | Phase 3 | Budget |
|---|---|---|---|
| First-load CSS | 36.9 KB gzip | **40.5 KB gzip**, 1 file (adds layer `09-shell.css`) | ≤ 45 KB, met |
| First-load JS | 90.1 KB gzip, 26 files | 99.4 KB gzip, 28 files (adds `src/shell.js` and Phase 1's `src/dataFreshness.js`) | no budget set |
| Fonts at first load | 6 woff2, 96.2 KB | 6 woff2, 96.2 KB (no new faces; the shell uses only hosted weights, unit-tested) | ≤ 120 KB, met |
| Game screen LCP | 5.04 s | 5.26 s | ≤ 2.5 s, still not met |
| **Title screen LCP** | n/a | **4.76 s** throttled; 0.18–0.22 s unthrottled (`tests/shell_browser.py`) | ≤ 2.5 s throttled, not met |
| Title: long tasks during load | n/a | 1, max 52 ms | — |
| Title to menu: long tasks | n/a | 1, max 101 ms throttled; **0** unthrottled (asserted ≤ 50 ms in `shell_browser.py`) | none over 50 ms, met unthrottled only |
| Menu tap to next paint (proxy) | 808 ms | 848 ms | not met; within noise |

The title's LCP is dominated by the same first-load JS and data fetches as the game screen
(the title waits for nothing, but the ES module graph and the six boot fetches still compete
for the throttled link). Splitting the module graph so the title ships before the engine is
Phase 7 work.

Shell rendering is covered by the computed-style equivalence check: 15 states (the 10
above plus menu, settings, Reduced settings, Reduced menu and title), 22,197 element
snapshots per width, 0 differences.

## 8. Phase 4a measurement (console menus, Team Select, Season Hub, player renders)

Same harness and profile, one local Chromium run on a shared machine, so treat timings as
indicative.

| Metric | Phase 3 | Phase 4a | Budget |
|---|---|---|---|
| First-load CSS | 40.5 KB gzip | **44.5 KB gzip**, 1 file | ≤ 45 KB, met with little room left |
| First-load JS | 99.4 KB gzip, 28 files | 110.6 KB gzip, 30 files (adds `consoleFrame.js` and `uniformDesign.js`) | ≤ +10% of the 89.0 KB baseline, **not met** (+24%) |
| Player art, 8 files | 86 KB, 4 files | **107 KB** | new art ≤ 150 KB, met |
| Fonts at first load | 96.2 KB | 96.2 KB | ≤ 120 KB, met |
| Game screen LCP | 5.26 s | 7.15 s | ≤ 2.5 s, not met |
| Title screen LCP | 4.76 s | 4.96 s | ≤ 2.5 s, not met |
| Menu tap to next paint (proxy) | 848 ms | 296 ms | — |
| Title to menu long tasks | max 101 ms throttled | max 207 ms throttled; **0** unthrottled (asserted in `shell_browser.py`) | none over 50 ms, met unthrottled only |

The game screen's LCP got worse. The larger module graph and the player portraits, which
appear only after their kit is painted, are the likely causes; that was not isolated. Phase 7 should shrink the first-load module graph before more art is added.

## 9. Phase 4b measurement (Game Day, Postseason, Film Room, drive tracker, intro)

Three alternating local Chromium runs of `main` (6c20f0b) and the branch, same throttled
profile, nothing else running. Medians. `main` itself now measures 8.32 s here, against the
7.15 s recorded in section 8, so compare the two columns with each other, not with section 8.

| Metric | `main` | Phase 4b | Budget |
|---|---|---|---|
| Game screen LCP | 8.32 s | 8.40 s | ≤ 2.5 s, not met |
| Title screen LCP | 4.83 s | 4.87 s | ≤ 2.5 s, not met |
| First-load JS | 111.0 KB gzip, 30 files | 115.3 KB gzip, 32 files (adds `driveTracker.js` and `gamedayIntro.js`) | ≤ +10% of the 89.0 KB baseline, **not met** (+30%) |
| First-load CSS | 44.7 KB gzip | 45.2 KB gzip (45,198 bytes) | ≤ 45 KiB (46,080 bytes), met |
| Player art on disk, 12 files | 106,928 bytes, 8 files | 149,372 bytes | ≤ 150 KB, met with almost no room left |
| Images at first load | 189.3 KB | 189.3 KB (the defender loads only with an awards card) | no increase |
