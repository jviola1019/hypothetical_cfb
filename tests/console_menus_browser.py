"""Phase 4a console-menu checks in real browsers over HTTP with ES modules.

Covers the reference-style frame on every menu: Q/E mode tabs and Esc,
keys typed into fields never navigating, the main-menu composition
(bands, diagonal side panel, orange slab, two figures with slanted plates,
shortcut bar, key hints), Team Select (conference filter, live search that
keeps the selection, published ratings that equal the data files, instant
re-tint), and the Season Hub (honest record pane, data dates, roster
grades, trophy room tied to the current completed bracket). No document
overflow at 320-1920 px, 44 px targets, zero JS errors.

Run with a static server on 127.0.0.1:4173. Env as tests/shell_browser.py.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shell_browser import BASE, ENGINES, OUT, WIDTHS, fresh_page, launch, no_overflow, on_screen, poll, state  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
ORANGE = 'rgb(240, 102, 31)'


def hash_is(page, want, what):
    poll(page, '(h) => location.hash === h', want, what=f'{what}: hash {want}')


def mode_keys(browser, engine):
    """Q/E cycle the content modes, Esc returns to the menu, and the same keys
    typed into a field stay in the field."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    errors = []
    page = fresh_page(ctx, BASE + '#/play', errors)
    on_screen(page, '.fixture-score-number', 'play')
    page.locator('#main').focus()
    for key, want in (('e', '#/postseason'), ('e', '#/film'), ('e', '#/play'), ('q', '#/film'), ('q', '#/postseason')):
        page.keyboard.press(key)
        hash_is(page, want, f'{engine} key {key}')
    page.keyboard.press('Escape')
    hash_is(page, '#/menu', f'{engine} Esc')
    page.go_back()
    hash_is(page, '#/postseason', f'{engine} back from menu')
    poll(page, "() => (document.querySelector('.nc-modes .nav-item.active') || {}).textContent === 'Playoff simulation'",
         what=f'{engine} active tab after back')
    active = page.locator('.nc-modes .nav-item.active')
    assert active.count() == 1 and active.inner_text().strip().lower() == 'playoff simulation', active.all_inner_texts()
    # One page call: a data-load re-render between lookup and read leaves a detached node.
    bg = page.evaluate("() => getComputedStyle(document.querySelector('.nc-modes .nav-item.active')).backgroundImage")
    assert 'linear-gradient' in bg and ORANGE in bg, f'active mode tab must be the reference orange gradient: {bg}'
    keys = page.locator('.nc-modes .nc-mode-key')
    assert [k.get_attribute('aria-keyshortcuts') for k in keys.all()] == ['Q', 'E']
    keys.nth(1).click()
    hash_is(page, '#/film', f'{engine} E keycap')
    page.locator('.nc-modes .nav-item', has_text='Game simulation').click()
    hash_is(page, '#/play', f'{engine} tab click')
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


MODE_BAR = """() => {
  const nav = document.querySelector('.topbar .nc-modes');
  const items = [...nav.children].filter((el) => getComputedStyle(el).display !== 'none');
  const r = (el) => el.getBoundingClientRect();
  const tops = items.map((el) => Math.round(r(el).top));
  return {display: getComputedStyle(nav).display, names: items.map((el) => el.textContent.trim()),
    tops, rowSpread: Math.max(...tops) - Math.min(...tops),
    scroll: nav.scrollWidth - nav.clientWidth, navWidth: Math.round(r(nav).width),
    viewport: innerWidth, keyWidths: items.filter((el) => el.matches('.nc-mode-key')).map((el) => Math.round(r(el).width)),
    minHeight: Math.min(...items.map((el) => r(el).height))};
}"""


def mode_bar_layout(browser, engine):
    """The reference tab bar: one row of keycap, three mode tabs, keycap, never
    a wrapped or clipped row; keycaps compact; 44 px targets; at 320 px the
    keycaps hide and all three tabs still fit, so none is off-screen."""
    out = {}
    for width in WIDTHS:
        ctx = browser.new_context(viewport={'width': width, 'height': 900})
        errors = []
        page = fresh_page(ctx, BASE + '#/play', errors)
        on_screen(page, '.fixture-score-number', f'play {width}')
        bar = page.evaluate(MODE_BAR)
        label = f'{engine} {width}px mode bar {bar}'
        assert bar['display'] == 'flex', label
        want = ['Game simulation', 'Playoff simulation', 'Film room']
        names = [n for n in bar['names'] if n not in ('Q', 'E')]
        assert [n.lower() for n in names] == [n.lower() for n in want], label
        assert bar['rowSpread'] <= 2, f'tabs wrapped onto two rows: {label}'
        assert bar['minHeight'] >= 44, f'tab target under 44px: {label}'
        if width >= 600:
            assert bar['keyWidths'] and all(36 <= w <= 72 for w in bar['keyWidths']), f'keycaps must be compact: {label}'
        assert bar['scroll'] <= 1, f'a mode tab is clipped off the bar: {label}'
        no_overflow(page, f'{engine} {width} mode bar')
        assert not errors, f'{engine} JS errors: {errors}'
        out[str(width)] = {'scroll': bar['scroll'], 'tops': bar['tops']}
        ctx.close()
    return {'modeBar': out}


MENU_GEOMETRY = """() => {
  const box = (s) => { const e = document.querySelector(s); if (!e) return null; const r = e.getBoundingClientRect(); return {x: r.x, y: r.y, w: r.width, h: r.height}; };
  const slab = document.querySelector('.ng-slab[tabindex="0"]');
  const figures = [...document.querySelectorAll('.nc-figure')];
  const frame = document.querySelector('main.nc-screen');
  const small = [...(frame ? frame.querySelectorAll('a,button,input,select') : [])]
    .filter((e) => e.offsetParent !== null && !e.closest('.sr-only'))
    .map((e) => { const r = e.getBoundingClientRect(); return {t: (e.textContent || e.getAttribute('aria-label') || e.tagName).trim().slice(0, 30), w: Math.round(r.width), h: Math.round(r.height)}; })
    .filter((r) => r.w < 44 || r.h < 44);
  return {top: box('.nc-top'), side: box('.nc-side'), vw: innerWidth, vh: innerHeight,
    slabBefore: slab ? getComputedStyle(slab, '::before').backgroundImage + ' ' + getComputedStyle(slab, '::before').backgroundColor : null,
    figures: figures.map((f) => ({team: f.dataset.uniformTeam, h: f.getBoundingClientRect().height})),
    plates: [...document.querySelectorAll('.nc-plate')].map((p) => getComputedStyle(p).transform),
    shortcuts: document.querySelectorAll('.nc-shortcuts li').length,
    keys: document.querySelectorAll('.nc-hints kbd').length, small};
}"""


def menu_composition(browser, engine):
    """The main menu is the reference layout: wordmark band, diagonal side panel
    whose current slab is the orange bar, two team-kit figures on plates, the
    shortcut bar and key hints; phones never overflow; 44 px targets."""
    ctx = browser.new_context(viewport={'width': 1448, 'height': 1086})
    errors = []
    page = fresh_page(ctx, BASE + '#/play', errors)
    on_screen(page, '.fixture-score-number', 'play')
    config = [page.locator(f'[data-field="{k}"]').input_value() for k in ('a', 'b')]
    page.goto(BASE + '#/menu', wait_until='domcontentloaded')  # same document: config stays in memory
    on_screen(page, '.ng-menu-screen .nc-side .ng-slab', 'menu in frame')
    poll(page, "() => document.querySelectorAll('.nc-figure').length === 2", what=f'{engine} two figures')
    g = page.evaluate(MENU_GEOMETRY)
    label = f'{engine} menu {g}'
    assert g['top'] and 70 <= g['top']['h'] <= 130, f'wordmark band height: {label}'
    assert g['side'] and 0.25 <= g['side']['w'] / g['vw'] <= 0.36, f'side panel width: {label}'
    assert ORANGE in (g['slabBefore'] or ''), f'current slab must be the reference orange: {label}'
    teams = [f['team'] for f in g['figures']]
    assert len(teams) == 2 and all(f['h'] >= 0.45 * g['vh'] for f in g['figures']), f'two tall figures: {label}'
    want = page.evaluate("() => [...document.querySelectorAll('.nc-plate')].map(p => p.dataset.team)")
    assert teams == config and want == config, f'figures and plates must be the configured A and B teams {config}: {teams} {want}'
    assert len(g['plates']) == 2 and all(t not in ('none', '') for t in g['plates']), f'plates are slanted: {label}'
    assert g['shortcuts'] == 3, f'three shortcuts: {label}'
    assert g['keys'] >= 3, f'key hints: {label}'
    assert not g['small'], f'targets under 44px: {g["small"]}'
    look = page.evaluate("""() => ({wordmark: getComputedStyle(document.querySelector('.nc-wordmark')).fontStyle + '/' + getComputedStyle(document.querySelector('.nc-side-title')).fontStyle})""")
    assert look['wordmark'] == 'italic/italic', f'reference wordmark and section title are heavy italic: {look}'
    # Whole players, cleats included: nothing touches the edge of the art, nothing fades or
    # clips it, and the feet stand above the name plate.
    poll(page, "() => document.querySelectorAll('.nc-figure img.retro-loaded').length === 2", what=f'{engine} figures dressed')
    whole = page.evaluate("""() => Promise.all([...document.querySelectorAll('.nc-figure')].map(async (f) => {
      const i = f.querySelector('.retro-player-image'), cs = getComputedStyle(i); await i.decode();
      const c = document.createElement('canvas'), w = c.width = i.naturalWidth, h = c.height = i.naturalHeight, x = c.getContext('2d'); x.drawImage(i, 0, 0);
      const d = x.getImageData(0, 0, w, h).data, a = (px, py) => d[(py * w + px) * 4 + 3];
      let edge = 0, last = 0; for (let n = 0; n < w; n++) edge = Math.max(edge, a(n, 0), a(n, h - 1)); for (let n = 0; n < h; n++) edge = Math.max(edge, a(0, n), a(w - 1, n));
      for (let py = 0; py < h; py++) for (let px = 0; px < w; px += 2) if (a(px, py) > 128) { last = py; break; }
      const b = i.getBoundingClientRect(), g = f.getBoundingClientRect(), plate = f.querySelector('.nc-plate').getBoundingClientRect();
      return {edge, mask: cs.maskImage || cs.webkitMaskImage || 'none', feet: b.top + b.height * last / h, plate: plate.top, top: b.top - g.top};
    }))""")
    for f in whole:
        assert f['edge'] < 8, f'player art is cut off at its own edge: {f}'
        assert f['mask'] == 'none', f'the player fades out: {f}'
        assert f['feet'] <= f['plate'] + 6 and f['top'] >= 0, f'cleats must stand above the name plate: {f}'
    # The figures follow the matchup: pick new teams on Play now and the menu re-tints.
    page.goto(BASE + '#/play', wait_until='domcontentloaded')
    on_screen(page, '.fixture-score-number', 'play')
    page.select_option('[data-field="a"]', 'oregon')
    page.goto(BASE + '#/menu', wait_until='domcontentloaded')
    poll(page, "() => document.querySelector('.nc-figure')?.dataset.uniformTeam === 'oregon'", what=f'{engine} menu figure follows team A')
    poll(page, "() => !!document.querySelector('.nc-figure.retro-rendered')", what=f'{engine} figure portrait tinted')
    page.screenshot(path=str(OUT / f'{engine}-menu-1448.png'), animations='disabled')
    for width in (320, 390):
        page.set_viewport_size({'width': width, 'height': 844})
        page.wait_for_timeout(200)
        drawn = page.evaluate("() => [...document.querySelectorAll('.nc-figure img')].map(i => { const b = i.getBoundingClientRect(), f = i.closest('.nc-figure').getBoundingClientRect(); return {tall: Math.min(b.height, b.width * i.naturalHeight / i.naturalWidth), room: f.height, w: b.width}; })")
        assert all(d['tall'] >= 0.7 * d['room'] for d in drawn), f'phone players are drawn too small at {width}: {drawn}'
        no_overflow(page, f'{engine} menu {width}')
        small = page.evaluate(MENU_GEOMETRY)['small']
        assert not small, f'{engine} {width} targets under 44px: {small}'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


SEASON = {t['id']: t for t in json.loads((REPO / 'public/data/season-2026.json').read_text())['teams']}
ELO = {k: v['elo'] for k, v in json.loads((REPO / 'public/data/research-2026.json').read_text())['teamState'].items()}


def options(page, side):
    return page.evaluate("(s) => [...document.querySelector(`.nc-team-card [data-field=\"${s}\"]`).options].map(o => [o.value, o.textContent])", side)


def figure_loading(browser, engine):
    """The old line-art figure appears only if the player art cannot load, never as a first flash."""
    state = """() => [...document.querySelectorAll('.nc-figure')].map(f => { const v = e => { const c = getComputedStyle(e); return c.display === 'none' ? 0 : Number(c.opacity); };
      return {svg: v(f.querySelector('.uniform-athlete-svg')), art: v(f.querySelector('.retro-player-image'))}; })"""
    for mode in ('slow', 'broken'):
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        page = ctx.new_page()
        held = []
        page.route('**/*-chart.webp', lambda r: held.append(r) if mode == 'slow' else r.abort())
        page.goto(BASE + '#/menu', wait_until='domcontentloaded')
        poll(page, "() => document.querySelectorAll('.nc-figure').length === 2", what=f'{engine} menu figures')
        if mode == 'slow':
            for _ in range(100):
                if held:
                    break
                page.wait_for_timeout(100)
            assert held, 'the player art was never requested'
            seen = page.evaluate(state)
            assert all(f['svg'] == 0 and f['art'] > 0 for f in seen), f'{engine} line art flashes while the player loads: {seen}'
            for r in held:
                r.continue_()
            poll(page, "() => document.querySelectorAll('.nc-figure img.retro-loaded').length === 2", what=f'{engine} figures dressed')
        else:
            poll(page, "() => document.querySelectorAll('.nc-figure img.retro-unavailable').length === 2", what=f'{engine} art failure noticed')
            seen = page.evaluate(state)
            assert all(f['svg'] == 1 and f['art'] == 0 for f in seen), f'{engine} no fallback figure: {seen}'
        ctx.close()
    # Reloading while a finished kit is being read back must stay silent. Startup
    # downloads settle first, so the only work a reload can cut off is the portrait's.
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
    ctx.add_init_script("""(() => {
      const read = FileReader.prototype.readAsDataURL;
      FileReader.prototype.readAsDataURL = function (blob) {
        this.addEventListener('abort', () => { sessionStorage.cut = +(sessionStorage.cut || 0) + 1; });
        read.call(this, blob);
        if (window.__reloadOnRead) { window.__reloadOnRead = false; sessionStorage.reloads = +(sessionStorage.reloads || 0) + 1; location.reload(); }
      };
    })()""")
    errors = []
    page = fresh_page(ctx, BASE + '#/menu', errors)
    dressed = "() => document.querySelectorAll('.nc-figure img.retro-loaded').length === 2"
    teams = ('iowa', 'lsu', 'rice', 'navy', 'oregon', 'utah')
    for team in teams:
        page.wait_for_load_state('networkidle')
        poll(page, dressed, what=f'{engine} dressed before {team}')
        with page.expect_navigation(wait_until='domcontentloaded'):
            page.evaluate("""(team) => {
              window.__reloadOnRead = true;
              import(new URL('src/retroPortraits.js', document.baseURI).href).then(m => {
                const box = document.createElement('div');
                box.innerHTML = '<img alt="" data-retro-player="qb">';
                box.firstChild.dataset.team = team;
                document.body.append(box);
                m.mountRetroPortraits(box);
              });
            }""", team)
    page.wait_for_load_state('networkidle')
    poll(page, dressed, what=f'{engine} dressed after reloads')
    cut = page.evaluate("({reloads: +sessionStorage.reloads, cut: +(sessionStorage.cut || 0)})")
    print(f'{engine} portrait reads cut off by a reload: {cut}')
    assert cut['reloads'] == len(teams), cut
    assert engine != 'chromium' or cut['cut'] == cut['reloads'], f'an unfinished read must be cancelled before the page goes: {cut}'
    assert not errors, f'{engine} reload during a portrait read: {errors}'
    ctx.close()


def team_select(browser, engine):
    """Team Select on #/play: two team cards with a conference filter, live
    search that keeps the current pick, and a ratings card whose numbers are
    the published data files; picking a school re-tints its figure at once."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    errors = []
    page = fresh_page(ctx, BASE + '#/play', errors)
    on_screen(page, '.fixture-score-number', 'play')
    poll(page, "() => document.querySelectorAll('.nc-team-card [data-field=\"conf-a\"] option').length > 5", what=f'{engine} conferences loaded')
    assert page.locator('.nc-team-card').count() == 2
    assert len(options(page, 'a')) == 138, len(options(page, 'a'))
    # Conference filter.
    page.select_option('[data-field="conf-a"]', 'SEC')
    poll(page, "() => document.querySelector('[data-field=\"conf-a\"]').value === 'SEC'", what='SEC kept')
    keep = page.locator('[data-field="a"]').input_value()
    opts = options(page, 'a')
    assert len(opts) > 10, opts
    assert all(SEASON[v]['conference'] == 'SEC' for v, _ in opts if v != keep), f'non-SEC option under SEC filter: {opts}'
    page.select_option('[data-field="conf-a"]', 'all')
    # Live search keeps the selection and says how many match.
    search = page.locator('.nc-team-card [data-field="search-a"]')
    search.fill('zzz')
    poll(page, "() => document.querySelector('[data-field=\"a\"]').options.length === 1", what=f'{engine} zzz filters to the kept pick')
    assert options(page, 'a')[0][1].endswith('(outside filter)'), options(page, 'a')
    assert page.locator('.nc-team-card[data-side="a"] .nc-team-count').text_content().strip() == '0 of 138 FBS teams shown'
    assert page.locator('[data-field="a"]').input_value() == keep, 'search must never change the pick'
    search.fill('')
    poll(page, "() => document.querySelector('[data-field=\"a\"]').options.length === 138", what='search cleared')
    # Picking a school re-tints its figure immediately.
    page.select_option('[data-field="a"]', 'oregon')
    poll(page, "() => document.querySelector('.era-athlete-left .uniform-athlete-svg[data-uniform-team]')?.dataset.uniformTeam === 'oregon'", timeout=2, what=f'{engine} instant re-tint')
    # Published ratings only, each labelled, equal to the data files.
    card = page.locator('.nc-team-card[data-side="a"] .nc-ratings')
    dts = [t.strip() for t in card.locator('dt').all_text_contents()]
    assert dts == ['Elo rating', '2026 record', 'Points per game', 'Conference'], dts
    vals = [t.strip() for t in card.locator('dd b').all_text_contents()]
    o = SEASON['oregon']
    assert vals[0] == str(round(ELO['oregon'])), (vals, ELO['oregon'])
    assert vals[1] == f"{o['wins']}–{o['losses']}", (vals, o)
    assert vals[3] == o['conference'], (vals, o)
    # Side list: seven entries, roving cursor, Run simulation reruns the game.
    items = page.locator('.era-left-rail .nc-item')
    assert [t.strip() for t in items.all_text_contents()] == ['Matchup', 'Conditions', 'Run simulation', 'Results', 'Player props', 'Spreads & totals', 'Compare'], items.all_text_contents()
    items.first.focus()
    for _ in range(2):
        page.keyboard.press('ArrowDown')
    assert page.evaluate("document.activeElement.textContent.trim()") == 'Run simulation'
    assert page.locator('.era-left-rail .nc-item.is-current').text_content().strip() == 'Run simulation'
    before = page.locator('.fixture-summary, .fixture-score-number').first.inner_text()
    seed = page.evaluate("() => document.body.innerText.match(/seed (\\d+)/i)?.[1]")
    page.keyboard.press('Enter')
    poll(page, "(s) => document.body.innerText.match(/seed (\\d+)/i)?.[1] !== s", seed, what=f'{engine} Run simulation makes a new seeded game')
    assert before is not None
    # Layout sweep with a long school name.
    page.select_option('[data-field="a"]', 'florida-international')
    for width in WIDTHS:
        page.set_viewport_size({'width': width, 'height': 900})
        page.wait_for_timeout(250)
        no_overflow(page, f'{engine} team select {width}')
        bad = page.evaluate("""() => {
          const out = [];
          for (const card of document.querySelectorAll('.nc-team-card')) if (card.scrollWidth > card.clientWidth + 1) out.push('card ' + card.dataset.side);
          for (const panel of document.querySelectorAll('.era-athlete-panel')) {
            const p = panel.getBoundingClientRect(), n = panel.querySelector('.era-athlete-name')?.getBoundingClientRect();
            if (n && (n.left < p.left - 1 || n.right > p.right + 1)) out.push('plate outside ' + panel.className);
          }
          return out;
        }""")
        assert not bad, f'{engine} {width}: {bad}'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


def typing_stays_in_field(browser, engine):
    """Q, E and Esc typed into the team search are text, never navigation."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    errors = []
    page = fresh_page(ctx, BASE + '#/play', errors)
    on_screen(page, '.nc-team-card [data-field="search-b"]', 'search')
    field = page.locator('.nc-team-card [data-field="search-b"]')
    field.click()
    page.keyboard.type('queen e')
    page.wait_for_timeout(300)
    assert page.evaluate('location.hash') == '#/play', 'a key typed in the search navigated'
    assert field.input_value() == 'queen e', field.input_value()
    page.keyboard.press('Escape')
    page.wait_for_timeout(300)
    assert page.evaluate('location.hash') == '#/play', 'Esc in the search left the screen'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


HUB_PANES = ['Overview', 'Record', 'Data dates', 'Roster evidence', 'Trophy room']


def hub_pane(page, label):
    page.locator('.nc-hub [data-action^="hub-pane-"]', has_text=label).click()
    poll(page, "(l) => document.querySelector('.nc-hub [aria-pressed=\"true\"][data-action^=\"hub-pane-\"]')?.textContent.trim() === l", label, what=f'pane {label}')
    return page.locator('.nc-hub-pane')


def season_hub(browser, engine):
    """Season Hub: five honest panes from the published files; the Trophy room
    is empty until a bracket completes, then shows that bracket's champion and
    award cards, and empties again on reset; Play now carries the team over."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    errors = []
    page = fresh_page(ctx, BASE + '#/play', errors)
    on_screen(page, '.fixture-score-number', 'play')
    poll(page, "() => !/Not loaded/.test(document.querySelector('.nc-team-card[data-side=\"a\"] .nc-ratings')?.textContent || 'Not loaded')", what=f'{engine} ratings loaded')
    team = page.locator('[data-field="a"]').input_value()
    elo = page.locator('.nc-team-card[data-side="a"] .nc-ratings dd b').first.text_content().strip()
    cutoff = page.locator('.nc-team-card[data-side="a"] .nc-rating').nth(1).locator('dd small').text_content().strip().removeprefix('Through ')
    page.goto(BASE + '#/season', wait_until='domcontentloaded')
    on_screen(page, '.nc-hub .nc-hub-pane', 'hub')
    tabs = page.locator('.nc-hub [data-action^="hub-pane-"]')
    assert [t.strip() for t in tabs.all_text_contents()] == HUB_PANES, tabs.all_text_contents()
    assert page.locator('[data-field="hub-team"]').input_value() == team
    for label in HUB_PANES:
        assert hub_pane(page, label).count() == 1
    pane = hub_pane(page, 'Overview')
    assert pane.locator('.nc-ratings dd b').first.text_content().strip() == elo, 'hub Elo must equal Team Select'
    assert 'no rating history' in pane.text_content()
    assert 'not a game-by-game schedule' in hub_pane(page, 'Record').text_content()
    assert cutoff and cutoff in hub_pane(page, 'Data dates').text_content(), cutoff
    assert hub_pane(page, 'Roster evidence').locator('.nc-grade').count() >= 1
    pane = hub_pane(page, 'Trophy room')
    assert pane.locator('.nc-hub-empty').count() == 1 and pane.locator('.award-card').count() == 0, 'trophy room starts empty'
    # Complete the 12-team bracket round by round (no ceremony), then revisit.
    page.goto(BASE + '#/postseason', wait_until='domcontentloaded')
    on_screen(page, '[data-action="playoff-next"]', 'postseason')
    champ = page.locator('.era-bracket-champion strong')
    for _ in range(8):
        if champ.text_content().strip() != 'NOT DECIDED':
            break
        page.locator('[data-action="playoff-next"]').first.click()
        page.wait_for_timeout(400)
    winner = champ.text_content().strip()
    assert winner != 'NOT DECIDED', 'bracket did not finish in 8 rounds'
    page.goto(BASE + '#/season', wait_until='domcontentloaded')
    on_screen(page, '.nc-hub', 'hub again')
    pane = hub_pane(page, 'Trophy room')
    assert winner.lower() in pane.text_content().lower(), (winner, pane.text_content()[:300])
    assert pane.locator('.award-card').count() == 4
    page.goto(BASE + '#/postseason', wait_until='domcontentloaded')
    on_screen(page, '[data-action="playoff-reset"]', 'postseason reset')
    page.locator('[data-action="playoff-reset"]').first.click()
    poll(page, "() => document.querySelector('.era-bracket-champion strong')?.textContent.trim() === 'NOT DECIDED'", what='reset')
    page.goto(BASE + '#/season', wait_until='domcontentloaded')
    on_screen(page, '.nc-hub', 'hub after reset')
    pane = hub_pane(page, 'Trophy room')
    assert pane.locator('.nc-hub-empty').count() == 1 and pane.locator('.award-card').count() == 0, 'reset empties the trophy room'
    # Play now carries the hub team to Team A.
    page.select_option('[data-field="hub-team"]', 'oregon')
    poll(page, "() => document.querySelector('[data-action=\"hub-play\"]')?.textContent.includes('Oregon')", what='play label')
    page.locator('[data-action="hub-play"]').click()
    hash_is(page, '#/play', f'{engine} hub play')
    on_screen(page, '.fixture-score-number', 'play from hub')
    assert page.locator('[data-field="a"]').input_value() == 'oregon'
    # The roster pane must not depend on whether Play now loaded the school first.
    rows = "() => [...document.querySelectorAll('.nc-hub-pane .nc-grades li')].map(li => [...li.children].map(c => c.textContent.trim()).join('|'))"
    settled = "() => document.querySelector('.nc-hub-pane .nc-grades') && !document.querySelector('.nc-hub-pane [data-loading]')"
    rosters = {}
    for route in ('hub', 'play'):
        fresh = browser.new_context(viewport={'width': 1366, 'height': 900})
        p2 = fresh_page(fresh, BASE + '#/play', errors)
        on_screen(p2, '.fixture-score-number', 'roster play')
        if route == 'play':
            with p2.expect_response(lambda r: r.url.endswith('/players-2026/air-force.json')):
                p2.select_option('[data-field="a"]', 'air-force')
        p2.goto(BASE + '#/season', wait_until='domcontentloaded')
        on_screen(p2, '.nc-hub .nc-hub-pane', 'roster hub')
        hub_pane(p2, 'Roster evidence')
        if route == 'hub':
            held = []
            p2.route('**/players-2026/air-force.json', lambda r: held.append(r))
            p2.select_option('[data-field="hub-team"]', 'air-force')
            assert p2.locator('.nc-hub-pane [data-loading]').count() == 1, f'{engine} hub must say the roster evidence is loading, not grade it early'
            for _ in range(50):
                if held:
                    break
                p2.wait_for_timeout(50)
            assert held, f'{engine} hub never asked for the school evidence file'
            held[0].continue_()
        poll(p2, settled, what=f'{engine} roster settled')
        p2.wait_for_timeout(300)
        rosters[route] = p2.evaluate(rows)
        fresh.close()
    assert rosters['hub'] and rosters['hub'] == rosters['play'], f'{engine} hub roster differs by route: {rosters}'
    # A missing evidence file falls back to the roster-only grades, never a stuck loader.
    fresh = browser.new_context(viewport={'width': 1366, 'height': 900})
    p2 = fresh_page(fresh, BASE + '#/season', [])
    on_screen(p2, '.nc-hub .nc-hub-pane', 'fallback hub')
    hub_pane(p2, 'Roster evidence')
    p2.route('**/players-2026/air-force.json', lambda r: r.fulfill(status=404, body=''))
    p2.select_option('[data-field="hub-team"]', 'air-force')
    poll(p2, settled, what=f'{engine} roster fallback')
    assert all(r.lower().endswith('roster only') for r in p2.evaluate(rows)), p2.evaluate(rows)
    fresh.close()
    assert not errors, f'{engine} JS errors before the width loop: {errors}'
    # Report only, on a page of its own: does this engine reload on opening the URL it is already on?
    probe_errors, reloads = [], 0
    probe = fresh_page(ctx, BASE + '#/season', probe_errors)
    for _ in range(6):
        on_screen(probe, '.nc-hub', 'probe')
        probe.wait_for_timeout(200)
        probe.evaluate('window.__same = 1')
        probe.goto(BASE + '#/season', wait_until='domcontentloaded')
        reloads += not probe.evaluate('window.__same === 1')
    print(f'{engine} opening the same URL: {reloads}/6 reloads, page errors {probe_errors}', flush=True)
    probe.close()
    for width in (320, 390, 768, 900, 1100, 1448):
        # A fresh page per width: some engines may reload a live page here (see fresh_page).
        page = fresh_page(ctx, BASE + '#/season', errors, page)
        page.set_viewport_size({'width': width, 'height': 844})
        on_screen(page, '.nc-hub', f'hub {width}')
        page.wait_for_timeout(200)
        no_overflow(page, f'{engine} hub {width}')
        drawn = page.evaluate("() => { const i = document.querySelector('.nc-hub .nc-figure img, .nc-figure img'), b = i.getBoundingClientRect(), f = i.closest('.nc-figure').getBoundingClientRect(); return {tall: Math.min(b.height, b.width * i.naturalHeight / i.naturalWidth), room: f.height}; }")
        assert drawn['tall'] >= 0.7 * drawn['room'], f'{engine} hub player is squeezed at {width}: {drawn}'
        # Clipped content inside overflow:hidden never shows as page overflow:
        # every pane tab and the pane itself must sit inside the viewport, unclipped.
        clipped = page.evaluate('''() => [...document.querySelectorAll('.nc-hub-tabs button, .nc-hub-pane')]
            .filter(el => { const r = el.getBoundingClientRect();
              return r.left < -1 || r.right > innerWidth + 1 || el.scrollWidth > el.clientWidth + 1; })
            .map(el => el.textContent.trim().slice(0, 24))''')
        assert clipped == [], f'{engine} hub {width}: clipped {clipped}'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


def rail_lists(browser, engine):
    """Postseason and Film room rails: a title, one orange current item, and
    the up/down keys that the hint row promises."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    errors = []
    page = None
    for route, title in (('#/postseason', 'Postseason'), ('#/film', 'Film room')):
        page = fresh_page(ctx, BASE + route, errors, page)
        on_screen(page, '.era-left-rail .nc-list', route)
        poll(page, "(t) => document.querySelector('.era-left-rail .nc-side-title')?.textContent === t", title, what=f'{engine} {route} title')
        items = page.locator('.era-left-rail .nc-list').first.locator('.nc-item')
        current = page.locator('.era-left-rail .nc-item[aria-current="page"]')
        assert current.count() == 1 and current.text_content().strip() == title, f'{engine} {route} current item'
        bg = page.evaluate("() => getComputedStyle(document.querySelector('.era-left-rail .nc-item[aria-current=page]'), '::before').backgroundImage")
        assert ORANGE in bg, f'{engine} {route} current item is not the orange slab: {bg}'
        items.first.focus()
        page.keyboard.press('ArrowDown')
        assert page.evaluate("() => document.activeElement.dataset.ncIndex") == '1', f'{engine} {route} ArrowDown'
        page.keyboard.press('ArrowUp')
        assert page.evaluate("() => document.activeElement.dataset.ncIndex") == '0', f'{engine} {route} ArrowUp'
        for width in (320, 390, 768, 1366):
            page.set_viewport_size({'width': width, 'height': 900})
            page.wait_for_timeout(150)
            no_overflow(page, f'{engine} {route} {width}')
            # The rail may never cover the board (a negative margin once hid bracket names).
            cover = page.evaluate('''() => { const r = document.querySelector('.era-left-rail').getBoundingClientRect(),
                m = document.querySelector('.era-stage-main').getBoundingClientRect();
              return Math.min(r.right, m.right) - Math.max(r.left, m.left) > 1 && Math.min(r.bottom, m.bottom) - Math.max(r.top, m.top) > 1; }''')
            assert not cover, f'{engine} {route} {width}: rail covers the board'
            small = page.evaluate("() => [...document.querySelectorAll('.era-left-rail .nc-item')].filter(e => e.getBoundingClientRect().height < 44).length")
            assert small == 0, f'{engine} {route} {width}: {small} rail targets under 44 px'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


def kept_features(browser, engine):
    """The redesign keeps the simulator's outputs: team-coloured player models,
    player lines and props for both teams, reconciled spreads and totals, and
    every tournament format up to all 138 teams."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    errors = []
    page = fresh_page(ctx, BASE + '#/play', errors)
    on_screen(page, '.fixture-score-number', 'play')
    for side, team in (('a', 'oregon'), ('b', 'alabama')):
        page.locator(f'[data-field="{side}"]').select_option(team)
    on_screen(page, '.market-ledger', 'spread ledger')
    names = [page.locator(f'[data-field="{s}"] option:checked').text_content().strip() for s in 'ab']
    # Player models belong to the two selected teams, and the art itself differs by team.
    poll(page, "() => document.querySelectorAll('.era-uniform-stage img.retro-loaded').length === 2", what=f'{engine} models tinted')
    assert page.locator('.era-uniform-stage img[data-retro-player]').evaluate_all('(e) => e.map((x) => x.dataset.team)') == ['oregon', 'alabama']
    before = page.locator('.era-athlete-left img').get_attribute('src')
    # The chest name and 26 stay readable: the scoreboard never covers them.
    for width, height in ((1448, 1086), (1100, 900), (390, 844)):
        page.set_viewport_size({'width': width, 'height': height})
        page.wait_for_timeout(150)
        # Players slide up as they fade in, again on every redraw: measure them at rest, never mid-slide.
        measure = """() => { const imgs = ['left', 'right'].map(s => document.querySelector('.era-athlete-' + s + ' img'));
          if (imgs.some(i => !i.classList.contains('retro-loaded') || i.getAnimations().some(a => a.playState !== 'finished'))) return null;
          const card = document.querySelector('.era-score-card').getBoundingClientRect(), out = {card: card.top};
          for (const [n, [side, low]] of [['left', .432], ['right', .45]].entries()) { const b = imgs[n].getBoundingClientRect(); out[side] = b.top + b.height * low; } return out; }"""
        cover = None
        for _ in range(100):
            cover = page.evaluate(measure)
            if cover:
                break
            page.wait_for_timeout(100)
        assert cover, f'{engine} players never came to rest at {width}'
        assert max(cover['left'], cover['right']) <= cover['card'], f'{engine} scoreboard covers the jersey numbers at {width}: {cover}'
    page.set_viewport_size({'width': 1448, 'height': 1086})
    # Player outputs: generated lines and props for both teams.
    for table in ('.athletes', '.prop-table'):
        text = page.locator(table).first.text_content()
        assert all(n in text for n in names), f'{engine} {table} must list both teams {names}'
    assert page.locator('.player-card').count() >= 2
    # Spreads and totals: opposite lines for the two teams, counts that add up to the sample.
    rows = page.locator('.market-ledger table').first.locator('tbody tr')
    lines = [float(rows.nth(i).locator('th').text_content().split('covers ')[1]) for i in (2, 3)]
    assert lines[0] == -lines[1], f'{engine} spreads must mirror: {lines}'
    counts = [[int(x.replace(',', '')) for x in rows.nth(i).locator('strong').text_content().split(' / ')] for i in range(5)]
    n = counts[0][1]
    assert n > 0 and counts[0][0] + counts[1][0] == n and sum(c[0] for c in counts[2:5]) == n, counts
    link = page.locator('.nc-team-select .nc-item', has_text='Spreads & totals')
    assert link.get_attribute('href') == '#game-sim-outcomes'
    link.click()
    poll(page, "() => { const r = document.querySelector('#game-sim-outcomes').getBoundingClientRect(); return r.top < innerHeight && r.bottom > 0; }", what=f'{engine} spreads link scrolls')
    page.locator('[data-field="a"]').select_option('texas')
    poll(page, "(b) => { const i = document.querySelector('.era-athlete-left img.retro-loaded'); return i && i.dataset.team === 'texas' && i.src !== b; }", before, what=f'{engine} model re-tints for the new team')
    # Full tournament: every format, up to all 138 FBS teams.
    page.goto(BASE + '#/postseason', wait_until='domcontentloaded')
    on_screen(page, '[data-field="format"]', 'formats')
    formats = page.locator('[data-field="format"] option').evaluate_all('(e) => e.map((x) => x.value)')
    want = {'fbs12', 'fbs24', 'fullFbs138', *(f'custom{k}' for k in (2, 4, 8, 16, 32, 48, 64, 68, 96, 128))}
    assert want <= set(formats), f'{engine} missing formats {want - set(formats)}'
    page.locator('[data-field="format"]').select_option('fullFbs138')
    poll(page, "() => /0 \\/ 137/.test(document.querySelector('.tournament-overview')?.textContent || '')", what=f'{engine} 138-team field')
    for action in ('playoff-run', 'playoff-next', 'playoff-mc', 'playoff-reset'):
        assert page.locator(f'[data-action="{action}"]').first.count() == 1, action
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


CHECKS = [mode_keys, mode_bar_layout, menu_composition, figure_loading, team_select, typing_stays_in_field, season_hub, rail_lists, kept_features]


def main():
    report = {}
    with sync_playwright() as pw:
        for engine in ENGINES:
            browser = launch(pw, engine)
            try:
                done = []
                for check in CHECKS:
                    out = check(browser, engine)
                    done.append(check.__name__)
                    if isinstance(out, dict):
                        report.setdefault(engine, {}).update(out)
                report.setdefault(engine, {})['checks'] = done
                print(json.dumps({'engine': engine, **report[engine], 'javascriptErrors': 0}), flush=True)
            finally:
                browser.close()
    (OUT / 'console-menus-report.json').write_text(json.dumps(report, indent=1) + '\n')
    print('console menu checks passed:', ', '.join(report))


if __name__ == '__main__':
    main()
