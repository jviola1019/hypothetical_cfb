# Phase 4a: Console Menus, Team Select and Season Hub Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every menu screen of Gridiron Lab looks very close to Joe's reference image (a mid-2000s console football Team Select screen) while every number stays from published data and every existing test keeps passing with equal or stronger assertions.

**Architecture:** One pure string-builder module (`src/consoleFrame.js`) supplies the shared frame furniture: wordmark band, mode tabs, side list, shortcut bar and key hints. One CSS layer (`src/design/layers/10-console-frame.css`) paints it from new navy/cyan/orange tokens. `src/app.js` composes the frame into the main menu, Settings, a new `#/season` Season Hub, the `#/play` Team Select board and the Postseason and Film room rails. The existing DOM hooks that browser harnesses use are kept: `.era-game-board`, `.era-athlete-left/right`, `.uniform-athlete-svg`, `[data-field=a|b|venue]`, `.nav-item`, `.ng-slab`.

**Tech Stack:** Vanilla ES modules, CSS bundle built by `tools/build_css_bundle.mjs`, `node --test`, Playwright Python harnesses (Chromium locally, Chromium and WebKit in CI).

**Spec:** the Phase 4a section of `/tmp/claude-0/s/970872645630/scratchpad/brief.md` (§4 Team Select and Season Hub), plus Joe's reference image (Team Select screen, 1448×1086), described in "Reference geometry" below.

## Global Constraints

- The model is frozen. These stay byte-identical: `src/engine.js`, `src/research.js`, `src/observed.js`, `src/playerModel.js`, `src/tournament.js`, `src/playableCalibration.js`, `scripts/**`, `public/data/**`. The golden test is unchanged.
- Never weaken a test. A style-contract assertion may be replaced only by an equal or stronger one, with an old→new mapping in the PR.
- IP: original design only.
  - No console button glyphs: keycaps are keyboard keys (Q, E, Enter, Esc, ↑ ↓).
  - No league, school, bowl or publisher marks.
  - The jersey number is always `26`.
  - Team colours come only from `src/teamKits.js` (`kitStyle`, `jerseyClash`).
- Fonts: only the hosted Barlow Condensed 400/600/700/800/900 upright, 700 and 900 italic, and Roboto Condensed. No 800 italic.
- CSP: no inline scripts, no eval. SVG is static geometry with no data-driven attributes. Every interpolated string goes through `esc`.
- Motion:
  - keyframes and transitions use only transform and opacity;
  - UI durations stay under 300 ms;
  - `html[data-motion=reduced|off]` is honoured.
- Layout: no page-level horizontal overflow at 320, 390, 768, 1366 or 1920 px. Every control is at least 44×44 px.
- Data honesty:
  - Each rating shows its source and cutoff.
  - The published data has no per-game 2026 schedule and no Elo history. Say so; never invent either.
- No new runtime dependencies.

## Reference geometry (desktop, 1448×1086)

| Band | Height | Content |
|---|---|---|
| Wordmark band | 0–105 | `GRIDIRON LAB` in white heavy italic, cap height about 50 px, then four cyan speed bars and a cyan rule to the right edge |
| Mode tab bar | 108–178 | Keycap at left; orange parallelogram active tab; inactive tab in steel-blue text; keycap at right |
| Body | 178–865 | Side panel about 31% wide at the top, narrowing to about 19% at the bottom (diagonal right edge). Title `TEAM SELECT` in italic, about 52 px, with a dotted cyan underline. List rows about 68 px. The current row is an orange slab from the left edge to about 29% width, with a slanted right end and a white ▶. |
| Stage | right of the side panel | Blue tunnel: ceiling lights, panelled walls, floor with a faint yard number. Two figures about 52% of viewport height, standing on dark shadow ellipses. Slanted name plates under them, team colour with a cream leading sliver. |
| Shortcut bar | 868–1000 | Three icon+label items separated by cyan vertical rules |
| Hint row | 1000–1086 | Right-aligned keycap and label pairs |

Palette, sampled from the reference:

| Token | Value | Use |
|---|---|---|
| `--navy-950` | `#07122E` | Page |
| `--navy-900` | `#0B1C47` | Bands |
| `--navy-800` | `#11295F` | Side panel |
| `--navy-700` | `#1B3B80` | Tab bar |
| `--blue-500` | `#2F5DB0` | Stage light |
| `--cyan-400` | `#4CCBF2` | Rules and speed bars |
| `--orange-500` | `#F0661F` | Active slab |
| `--orange-600` | `#D2500E` | Active slab, lower edge |
| `--cream-200` | `#EFE3C4` | Plate sliver |

## Review Focus

1. **Long school names:** "Florida International" and "Louisiana Monroe" at 320 px, on plates, team cards and hub picker. Text wraps or shrinks; there is never page overflow. Test: Task 5 layout sweep.
2. **A search that matches nothing:** the select keeps the current team, marked "(outside filter)", and the count reads "0 of 138 FBS teams shown". Test: Task 1 `filterTeams` and Task 5 browser.
3. **Typing Q, E or Esc in the search box:** the letters are typed, and the mode or screen never changes. Test: Task 3 browser.
4. **Screens opened before data loads:** ratings say "Not published" with a reason, never `NaN` or `undefined`. Test: Task 5 unit test on `ratingsCard` with an empty snapshot, and Task 6.
5. **Trophy room after a reset:** it shows the empty state once `state.report` is cleared, and never honours from another bracket. Test: Task 6 browser (run, reset, check).

---

### Task 1: Frame module (`src/consoleFrame.js`)

**Files:**
- Create: `src/consoleFrame.js` (draft already in the working tree)
- Test: `tests/console_frame.test.js`
- Modify: `package.json` (add `node --check src/consoleFrame.js` to `check`)

**Interfaces (produces):**
- `esc(s:any):string`
- `MODES:{id,label,hash}[]`, in order `game`, `playoff`, `research`.
- `adjacentMode(id:string, dir:-1|1):string`, wrapping.
- `conferencesOf(teams:{conference}[]):string[]`, sorted unique and non-empty.
- `filterTeams(teams, {conference='all', query='', keep=null}):{...team, outside:boolean}[]`, with accent-folded case-insensitive name search. `keep` is always present, first, and flagged when outside the filter.
- `frameWordmark(tag='p'):string`
- `sideList({title, titleTag, titleId, items, current, label}):string`. Items are `{id, label, href}` or `{id, label, action}`, rendered as `.nc-item`, with `is-current` and `tabindex=0` on `current` only.
- `shortcutBar(items:{icon,label,href}[], label?):string`
- `keyHints([key,text][]):string`
- `modeTabs(active:string):string`: a nav `.navigation.nc-modes` with `.nav-item.nc-mode` buttons using `data-action="tab-<id>"`, flanked by `mode-prev` and `mode-next` buttons labelled Q and E.
- `ratingRow(label, value, note):string`
- `ICONS`: field, bracket, trophy, film, hub, play.

- [ ] **Step 1: Write the failing tests.** In `tests/console_frame.test.js`:
  - `adjacentMode('game',-1)==='research'`, `adjacentMode('research',1)==='game'`, and an unknown id returns `'game'`.
  - `filterTeams` on a fixture of 4 teams:
    - query `'flor'` matches Florida and Florida State;
    - query `'san jose'` matches `San José State`;
    - conference filtering works;
    - with `keep` outside the filter, the result's first entry has `outside:true` and length = matches + 1;
    - query `'zzz'` with keep returns exactly `[keep]`, flagged.
  - `sideList` with an injected label `'<img src=x onerror=1>'` returns markup without `<img`, has exactly one `tabindex="0"`, and uses `data-action` for action items.
  - Every `ICONS` value matches `/^<svg[^>]*aria-hidden="true"/` and contains no `on\w+=`, `href` or `{`.
  - `modeTabs('playoff')` contains 3 `nav-item` buttons, exactly one `aria-current="page"` (Playoff simulation), and the keycap buttons Q and E with `aria-keyshortcuts`.
  - `keyHints` renders `<kbd class="nc-key">`.
- [ ] **Step 2:** Run `node --test tests/console_frame.test.js`. Expected: FAIL (module missing or behaviour absent).
- [ ] **Step 3:** Make the module satisfy the tests. The draft already exists; fix whatever fails.
- [ ] **Step 4:** Run `node --test tests/console_frame.test.js`. Expected: PASS.
- [ ] **Step 5:** Commit with the message "Console frame module: shared menu furniture, tested".

### Task 2: Tokens and frame CSS layer

**Files:**
- Modify: `src/design/tokens.css` (the nine tokens above)
- Create: `src/design/layers/10-console-frame.css`
- Modify: `tests/design_bundle_contract.test.js` (add `10-console-frame` to the layer list)
- Test: `tests/console_frame_css.test.js`
- Regenerate: `src/design/bundle.css` (`npm run build:css`)

**Interfaces (produces):** classes `.nc-screen`, `.nc-top`, `.nc-wordmark`, `.nc-speed`, `.nc-rule`, `.nc-modes`, `.nc-mode-key`, `.nc-body`, `.nc-side`, `.nc-side-title`, `.nc-list`, `.nc-item(.is-current)`, `.nc-stage`, `.nc-figures`, `.nc-figure`, `.nc-plate`, `.nc-foot`, `.nc-shortcuts`, `.nc-hints`, `.nc-key`, `.nc-team-split`, `.nc-team-card`, `.nc-ratings`, `.nc-panel`, `.nc-hub-stage`.

- [ ] **Step 1: Write the failing CSS contract test** (`tests/console_frame_css.test.js`). It reads the layer file and asserts:
  - every `@keyframes` body uses only `transform` and `opacity`;
  - every `transition` property list is within transform and opacity;
  - every `ms` value is < 300;
  - every `url(` is relative to `public/assets/`;
  - there is no colour literal outside `var(--…)`, `rgba(…)`, `transparent`, `currentColor` and `#000`/`#fff`;
  - `.nc-item.is-current` and `.nc-mode.active` backgrounds use `--orange-500`;
  - a `@media (forced-colors: active)` block exists;
  - `min-height:var(--target-min)` is on `.nc-item`, `.nc-mode`, `.nc-mode-key` and `.nc-shortcut`;
  - fonts are only `var(--font-display)` and `var(--font-ui)`;
  - every `font:italic` weight is 700 or 900.
- [ ] **Step 2:** Run `node --test tests/console_frame_css.test.js`. Expected: FAIL (file missing).
- [ ] **Step 3: Write the layer to the reference geometry.**
  - Bands use a navy gradient. The speed bars are four skewed cyan blocks with decreasing opacity.
  - The side panel uses `clip-path:polygon(0 0,100% 0,calc(100% - 64px) 100%,0 100%)` from 900 px up.
  - The current slab is a `::before` orange gradient with a slanted end, and the ▶ cursor is `clip-path`. Its entrance is a 180 ms `translateX` on the cursor only.
  - The tunnel stage is gradients only: ceiling-light radials, repeating wall panels, and a floor plane with a yard line.
  - Each figure stands on a radial shadow ellipse.
  - Plates use `transform:skewX(-12deg)` with un-skewed text, a `--school-main` fill, a `--cream-200` leading border, and text in `--school-ink`.
  - The shortcut bar uses cyan `border-inline-start` separators.
  - Below 900 px everything stacks into one column, the panel clip is removed, and figures are `min(46vh,340px)` tall.
  - Below 600 px the shortcuts become a 3-column icon-over-label grid and hints wrap.
- [ ] **Step 4:** Run `npm run build:css && node --test tests/console_frame_css.test.js tests/design_bundle_contract.test.js`. Expected: PASS.
- [ ] **Step 5:** Commit with the message "Night Game frame layer: navy bands, orange slab, tunnel stage".

### Task 3: Content header, mode tabs and keyboard

**Files:**
- Modify: `src/app.js`: `header()` uses `modeTabs(state.tab)`. Add the `mode-prev`/`mode-next` actions, the keydown branch (Esc → menu, Q/E → `adjacentMode`, both ignored while typing or during a showcase) and `.nc-item` roving (↑ ↓ Home End).
- Modify: `tests/live_browser.py` line 71: body background `rgb(9, 11, 16)` → `rgb(7, 18, 46)` (`--navy-950`). This is the only style assertion that changes; record the mapping.
- Test: `tests/console_menus_browser.py` (new, added to the CI matrix job next to `shell-browser`).

- [ ] **Step 1: Write the failing browser test `mode_keys()`.** It asserts:
  - On `#/play`, pressing `e` → hash `#/postseason`, then `e` → `#/film`, then `e` → `#/play`, then `q` → `#/film`.
  - Escape → `#/menu`.
  - Focusing the Team A search and typing `qe` leaves the hash on `#/play` and the input value at `qe`.
  - `.nc-modes .nav-item.active` computed background-image contains `linear-gradient` and its first colour stop is `rgb(240, 102, 31)`.
- [ ] **Step 2:** Run `python /tmp/claude-0/s/970872645630/scratchpad/run_chromium.py tests/console_menus_browser.py`. Expected: FAIL.
- [ ] **Step 3:** Implement (the draft is in `src/app.js`; verify it against the test).
- [ ] **Step 4:** Run the test again. Expected: PASS; then `STOP: webkit` locally.
- [ ] **Step 5:** Commit with the message "Mode tabs with Q/E, Esc to menu, roving side lists".

### Task 4: Main menu and Settings in the frame

**Files:**
- Modify: `src/app.js`: `menuScreen`, `menuStage` (two `stageFigure`s with plates), `settingsScreen`, `frameTop`; and `render()` mounts portraits on frame screens.
- Modify: `src/shell.js`: Season hub unlocked with route `#/season`.
- Modify: `src/retroPortraits.js`: `.nc-figure` gets `retro-rendered`.
- Modify: `tests/shell.test.js` and `tests/shell_browser.py`. Old→new:
  - "Season hub locked, Enter does nothing" becomes "Season hub Enter opens `#/season` and `.nc-hub` is on screen".
  - `parseRoute('#/season')==='menu'` becomes `==='season'`.
  - Deep link `#/season` → `.ng-menu-screen` becomes `#/season` → `.nc-hub`.
- Test: `tests/console_menus_browser.py::menu_composition()`.

- [ ] **Step 1: Write the failing test `menu_composition()`.** At 1448×1086 on `#/menu`, it asserts:
  - the `.nc-top` box height is between 70 and 130;
  - the `.nc-side` box width is between 25% and 36% of the viewport;
  - `.ng-slab[tabindex="0"]::before` background contains `rgb(240, 102, 31)`;
  - exactly 2 `.nc-figure` elements, each with height ≥ 45% of the viewport;
  - the figure `data-uniform-team` values equal `state.config` a and b;
  - each `.nc-plate` computed transform is not `none`;
  - `.nc-shortcuts li` count is 3;
  - `.nc-hints kbd` count ≥ 3;
  - no document overflow at 320 and 390 px;
  - every `a,button,input,select` in the frame is ≥ 44×44.
- [ ] **Step 2:** Run it. Expected: FAIL.
- [ ] **Step 3:** Implement and finish the CSS for these screens.
- [ ] **Step 4:** Run `menu_composition`, `node --test tests/shell.test.js`, and `tests/shell_browser.py` (Chromium). Expected: PASS.
- [ ] **Step 5:** Commit with the message "Main menu and Settings in the console frame; Season hub unlocked".

### Task 5: Team Select on `#/play`

**Files:**
- Modify: `src/app.js`:
  - `consoleGameShell(g)` becomes the side list plus Conditions, the hero (figures + scorecard), the `.nc-team-split` with `teamCard('a')` and `teamCard('b')`, the sub-tabs and pane, the right rail and `consoleFoot('game')`;
  - add `teamCatalog()`, `teamOptions(side)`, `teamCountText(n)` and `ratingsCard(id)`;
  - search filters `<option>`s in place on `input` (no re-render);
  - the conference filter re-renders on `change`;
  - remove the dead `matchupPicker` and `consoleKeys`.
- Modify: `tests/console_era_design.test.js`: the required component `consoleKeys` becomes `consoleFoot`. The assertion keeps the same form and is joined by the stronger Task 7 hint test.
- Test: `tests/console_menus_browser.py::team_select()`.

- [ ] **Step 1: Write the failing test `team_select()`.** It asserts:
  - `.nc-team-card` count is 2.
  - Selecting conference `SEC` on Team A makes every option except the kept selection belong to SEC. Check against `season-2026.json` conference by id, read in Python.
  - Typing `zzz` into the A search gives 1 option with the text `(outside filter)` and the count `0 of 138 FBS teams shown`.
  - Clearing the search gives 138 options.
  - Selecting `oregon` makes the `.era-athlete-left .uniform-athlete-svg[data-uniform-team]` value `oregon` within 2 s; it re-tints immediately.
  - The ratings card's `dt` texts equal `['Elo rating','2026 record','Points per game','Conference']`.
  - The record value equals the `wins–losses` in `season-2026.json` for the selected id.
  - The Elo value equals `round(research-2026.json teamState[id].elo)`.
  - The left list has 6 `.nc-item`s. ArrowDown moves `is-current`. Enter on "Run simulation" changes `.fixture-score-number` seed text.
  - Layout sweep at 320/390/768/1366/1920: no overflow, plates within their figure column, and long names (select `florida-international`) wrap inside the card.
- [ ] **Step 2:** Run it. Expected: FAIL.
- [ ] **Step 3:** Implement the code (draft present) and the CSS: team-colour wash on the cards, `--school-accent` top rule, navy inputs with a cyan focus ring.
- [ ] **Step 4:** Run `team_select`, plus `tests/console_visual_browser.py` and `tests/live_browser.py` on Chromium. Expected: PASS, with the figure height ≥ 500 at ≥ 1040 px and the scorecard side by side still holding.
- [ ] **Step 5:** Commit with the message "Team Select: split team cards with conference filter, search and published ratings".

### Task 6: Season Hub (`#/season`)

**Files:**
- Modify: `src/app.js`:
  - `HUB_PANES`, `hubTeamPicker()`, `hubPane(id)`, `seasonScreen()`;
  - the actions `hub-pane-*` and `hub-play`;
  - the field `hub-team`;
  - the shared `evidenceGrade(p)`, used by both `personnelDesk` and the hub.
- Test: `tests/console_menus_browser.py::season_hub()` and `tests/season_hub.test.js`.

- [ ] **Step 1: Write the failing tests.**
  - Unit (`tests/season_hub.test.js`), reading `src/app.js` source:
    - the hub text contains "not a game-by-game schedule" and "no rating history";
    - the trophy pane guard requires `r.complete`, `r.awards` and `r.champion===t.champion`;
    - `evidenceGrade` is defined once and used by `personnelDesk`.
  - Browser `season_hub()`:
    - the 5 panes switch on click;
    - the Overview Elo equals Team Select's for the same team;
    - Data dates shows the `seasonCutoff` label;
    - Trophy room starts in the empty state;
    - after a `fbs12` bracket (the smallest format: 12 teams) is run to completion with "Next round" clicks, with no ceremony, the Trophy room shows `t.champion`'s name and 4 `.award-card`s;
    - after `playoff-reset` it returns to the empty state;
    - "Play now with X" lands on `#/play` with Team A = X.
- [ ] **Step 2:** Run them. Expected: FAIL.
- [ ] **Step 3:** Implement (draft present) and add hub CSS: one figure on the left, the panel on the right, stacked below 900 px.
- [ ] **Step 4:** Run them. Expected: PASS.
- [ ] **Step 5:** Commit with the message "Season Hub: published record, ratings, data dates, roster grades, trophy room".

### Task 7: Postseason and Film room rails, honest key hints

**Files:**
- Modify: `src/app.js`: `consoleMenu(tab)` adds an `.nc-side-title`; `consoleFoot(kind)` replaces the A/B/X/Y keybar on all three content screens.
- Modify: `10-console-frame.css`: `.era-left-rail` gets the navy panel, `.era-menu-item.selected` gets the orange slab, and `.era-console-board` gets the tunnel background.
- Test: `tests/console_frame_hints.test.js`.

- [ ] **Step 1: Write the failing test.** Every key rendered in `CONTENT_HINTS`, `MENU_HINTS` and `FRAME_HINTS` has a handler in `src/app.js`'s keydown listener:
  - `Escape` appears in a keydown branch for each screen kind;
  - `q`/`e` appear;
  - `Enter` is native on links and buttons;
  - `↑ ↓` map to `ArrowUp`/`ArrowDown`.
  No hint may name A, B, X or Y.
- [ ] **Step 2:** Run it. Expected: FAIL while `consoleKeys` still renders A/B/X/Y.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `npm test`. Expected: all pass.
- [ ] **Step 5:** Commit with the message "Postseason and Film room rails in the frame; key hints list real bindings only".

### Task 8: Visual fidelity pass and release gates

**Files:**
- Modify: `docs/DATA_PROVENANCE.md` ("Art and motion assets": the frame CSS, the 6 icons, all original), `docs/REDESIGN_BASELINE.md` (§8, Phase 4a numbers), and `.github/workflows/ci.yml` (`console-menus-browser` job, both engines).
- Test: screenshots in `/tmp/claude-0/s/970872645630/scratchpad/shots/`.

- [ ] **Step 1:** Screenshot `#/menu`, `#/play`, `#/season`, `#/settings`, `#/postseason` and `#/film` at 1448×1086 and 390×844. Compare side by side with the reference image for:
  - band heights;
  - side panel diagonal;
  - slab colour and shape;
  - figure scale and plates;
  - shortcut bar;
  - hints.
  Fix the differences and repeat until the composition matches.
- [ ] **Step 2:** Run every gate:
  - `npm test`, `npm run check`, `npm run audit:data`;
  - `python -m unittest discover -s tests`;
  - `git diff --stat origin/main -- src/engine.js src/research.js src/observed.js src/playerModel.js src/tournament.js src/playableCalibration.js scripts public/data`. Expected: empty.
  - On Chromium: `shell_browser`, `console_menus_browser`, `console_visual_browser`, `live_browser`, `redesign_baseline_browser` and `css_bundle_equivalence_browser` (`--full`/`--report`).
  Expected: all pass; record counts and exit codes.
- [ ] **Step 3:** Commit, push, open the PR with the brief's required sections and the old→new test mapping. Wait for CI green on Chromium and WebKit, then merge (Joe's "start and then merge").
