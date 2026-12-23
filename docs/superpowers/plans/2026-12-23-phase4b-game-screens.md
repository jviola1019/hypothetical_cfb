# Phase 4b: Game Day, Results, Postseason and Film Room Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring everything below the console frame up to the Night Game 26 look, make all of its text readable, and add the Game Day intro, a drive tracker and a defensive player.

**Architecture:** Two small pure modules (`src/driveTracker.js`, `src/gamedayIntro.js`) build strings and derive steps from the canonical game; `src/app.js` wires them in. One new layer, `src/design/layers/11-game-screens.css`, restyles the reports by reusing existing selector text so the bundle builder drops the rules it replaces. The defender is a third role in the existing offline render pipeline.

**Tech Stack:** Vanilla ES modules, CSS layers built by `tools/build_css_bundle.mjs`, Python Playwright harnesses, Blender (offline only).

**Spec:** Redesign brief section 4 (screens 5 to 9), section 6 (Phase 4) and section 7 (gates).

## Global Constraints

- Byte-identical to `origin/main`: `src/engine.js`, `src/research.js`, `src/observed.js`, `src/playerModel.js`, `src/tournament.js`, `src/playableCalibration.js`, `scripts/**`, `public/data/**`. The golden test stays unchanged.
- No weakened, skipped or deleted assertion. Ceremony stays at champion 11.6 s, awards 13.2 s, finale 15 s.
- Intro: at most 4 s, 3 beats, skippable by tap, Enter or Escape, and it never blocks results. Reduced motion shows a static card; Off shows nothing.
- Figures and markers never imply a result the simulation did not produce. "Synthetic" and "uncalibrated" labels stay wherever they are today.
- Animate only transform and opacity. Anything that moves by itself for over 5 s has a Pause control.
- Text contrast at least 4.5:1 (3:1 for large text). Targets at least 44 px. No page-level sideways scroll at 320 px.
- CSS at most 45 KB gzipped. No new runtime dependency. CSP unchanged. Every string escaped.
- Jersey number 26 only. No logos, real names or likenesses on art.

## Review Focus

- A new game generated while the drive tracker is playing: the tracker must stop and show the new game, never a mix of two games. (Task 3)
- Overtime, including the two-point shootout from the third overtime: periods and scores must match the drive log. (Task 3)
- A forecast that arrives while the intro is open: the page redraws behind it and focus still returns to the button. (Task 4)
- Teams with long names or short codes of six letters: no overlap in the bracket at 320 px. (Task 5)
- A page opened directly at a report before data loads: no unreadable or empty panels. (Task 2)

---

### Task 1: Defensive player

**Files:** Create `public/assets/defender-{hero,mask,detail,chart}.webp`; modify `tools/player_render/{player,pack}.py`, `tools/player_render/README.md`, `src/retroPortraits.js`, `src/app.js` (`awardsShowcase`), `docs/DATA_PROVENANCE.md`; test `tests/retro_portrait.test.js`.

**Interfaces:** Produces the portrait role `defender` for `data-retro-player`.

- [ ] Write the failing test: `defender` has four files of the same size, and the DPOY award card asks for `defender` while MVP keeps `qb` and OPOY keeps `runner`.
- [ ] Render, pack and add the role; run `npm test`.
- [ ] Commit.

### Task 2: Readable, navy reports

**Files:** Create `src/design/layers/11-game-screens.css`, `tests/game_screens_browser.py`; modify `src/design/bundle.css` (built), `.github/workflows/ci.yml`.

- [ ] Write the failing browser check `readable`: every visible text node on `#/play`, `#/postseason` and `#/film`, all disclosures open, meets 4.5:1 (3:1 large) at 1448 and 390 px. Gradients are judged at their worst colour stop. Expected: FAIL with 124 nodes.
- [ ] Style the panels, headings, disclosures, tables and charts; run until 0 nodes fail.
- [ ] Commit.

### Task 3: Scorebug and drive tracker

**Files:** Create `src/driveTracker.js`, `tests/drive_tracker.test.js`; modify `src/app.js`.

**Interfaces:** Produces `driveSteps(game) -> [{n,side,team,period,from,to,plays,outcome,points,scoreA,scoreB}]` (field positions 0 to 100, team A driving right, team B driving left) and `driveTracker(game,{step,playing}) -> string`.

- [ ] Write failing unit tests over 200 seeds plus a triple-overtime game: one step per drive, the last step's score equals `game.final`, scores never fall, positions stay within 0 to 100, and a touchdown always ends at the goal line.
- [ ] Write the failing browser check `drive_tracker`: Previous, Play, Pause and Next work by keyboard; a new game stops playback; no movement under Reduced.
- [ ] Implement and commit.

### Task 4: Game Day intro

**Files:** Create `src/gamedayIntro.js`, `tests/gameday_intro.test.js`; modify `src/app.js`.

**Interfaces:** Produces `INTRO={totalMs:3800,beats:[...]}`, `introMode(motion,seen) -> 'full'|'static'|'none'` and `introCard({...}) -> string`. The overlay lives outside `#app`, so a redraw cannot remove it.

- [ ] Write failing unit tests (timing at most 4000 ms, three beats, mode table, escaping) and the failing browser check `gameday_intro` (closes by itself inside 4 s; tap, Enter and Escape skip; focus returns; Reduced is static; Off is absent; a replay of the same matchup skips it).
- [ ] Implement and commit.

### Task 5: Postseason and Film Room layout

- [ ] Write the failing browser check `bracket_fit`: no overlapping text in any bracket card at 320, 390 and 1448 px, and a lone round fills the shell instead of one narrow column.
- [ ] Fix, commit.

### Task 6: Evidence

- [ ] Run every gate in the brief's section 7, `docs/REDESIGN_BASELINE.md` numbers, screenshots, self-review, then open the PR.
