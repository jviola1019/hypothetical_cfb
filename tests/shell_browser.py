"""Phase 3 shell checks in real browsers over HTTP with ES modules.

Covers: title -> menu -> every menu path by keyboard only; Back button and deep
links; Season hub opens #/season; Reduced and Off motion (system emulation and the
Settings radio, persisted across reload); ticker pause by button, hover and
focus; navigation blocked while a ceremony runs; no document overflow at
320-1920 px; zero JS errors. Chromium also measures title LCP and long tasks
during shell transitions.

Run with a static server on 127.0.0.1:4173 (python -m http.server 4173).
Env: GRIDIRON_TEST_URL, GRIDIRON_ENGINES=chromium,webkit, GRIDIRON_SHELL_OUT,
GRIDIRON_CHROMIUM_EXECUTABLE.

Polling uses page.evaluate with a function, not wait_for_function with a
string: the page CSP has no 'unsafe-eval', and WebKit enforces that for
Playwright's string predicates.
"""
import json
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

BASE = os.environ.get('GRIDIRON_TEST_URL', 'http://127.0.0.1:4173/').split('#')[0]
ENGINES = [e for e in os.environ.get('GRIDIRON_ENGINES', 'chromium,webkit').split(',') if e]
OUT = Path(os.environ.get('GRIDIRON_SHELL_OUT', '/tmp/gridiron-shell'))
OUT.mkdir(parents=True, exist_ok=True)
WIDTHS = (320, 390, 768, 1366, 1920)

OBSERVERS = """
window.__shellPerf={lcp:0,longtasks:[]};
try{new PerformanceObserver(l=>l.getEntries().forEach(e=>{window.__shellPerf.lcp=Math.max(window.__shellPerf.lcp,e.renderTime||e.loadTime||e.startTime)})).observe({type:'largest-contentful-paint',buffered:true})}catch(e){}
try{new PerformanceObserver(l=>l.getEntries().forEach(e=>window.__shellPerf.longtasks.push({start:e.startTime,duration:e.duration}))).observe({type:'longtask',buffered:true})}catch(e){}
"""


def poll(page, fn, arg=None, timeout=20.0, what='condition'):
    end = time.time() + timeout
    while True:
        if page.evaluate(fn, arg):
            return
        if time.time() > end:
            raise AssertionError(f'timed out waiting for {what}')
        page.wait_for_timeout(100)


def state(page):
    return page.evaluate("""() => ({hash: location.hash, screen: document.querySelector('main')?.className || '',
        motion: document.documentElement.dataset.motion, active: document.activeElement?.className || document.activeElement?.tagName,
        title: document.title})""")


def on_screen(page, selector, what):
    page.locator(selector).first.wait_for(timeout=30000)
    poll(page, "() => !document.fonts || document.fonts.status === 'loaded'", what=f'fonts for {what}')


def records_loaded(page, what):
    """The ticker renders an empty "appears once the season snapshot loads"
    state until season-2026.json arrives; motion assertions need real records."""
    on_screen(page, '.ng-ticker:not(.ng-ticker-empty)', f'{what}: season records')


def no_overflow(page, label):
    over = page.evaluate('document.documentElement.scrollWidth - document.documentElement.clientWidth')
    assert over <= 1, f'{label}: document overflows by {over}px'


def fresh_page(ctx, url, errors, previous=None):
    """A full load of url in a new page. The previous page is closed, never navigated
    away: WebKit reports requests that a navigation aborts ("... due to access control
    checks") as page errors even when the app catches them, which would be noise from
    the test, not the app. Each page reports errors only while it is under test."""
    if previous is not None:
        previous._gl_live['on'] = False
        previous.close()
    page = ctx.new_page()
    page._gl_live = live = {'on': True}
    page.on('pageerror', lambda e: errors.append(str(e)) if live['on'] else None)
    page.goto(url, wait_until='domcontentloaded', timeout=30000)
    return page


def launch(pw, engine):
    kw = {'headless': True}
    if engine == 'chromium':
        kw['args'] = ['--no-sandbox']
        if os.environ.get('GRIDIRON_CHROMIUM_EXECUTABLE'):
            kw['executable_path'] = os.environ['GRIDIRON_CHROMIUM_EXECUTABLE']
    return getattr(pw, engine).launch(**kw)


def keyboard_walk(browser, engine):
    """Every menu path by keyboard only, starting from the title screen."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    ctx.add_init_script(OBSERVERS)
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(BASE, wait_until='domcontentloaded', timeout=30000)
    on_screen(page, '.ng-title .ng-start', 'title')
    assert state(page)['hash'] in ('', '#/'), state(page)
    assert page.title().startswith('Title | '), f'title: {page.title()}'
    poll(page, "() => document.querySelector('.ng-load-bar')?.getAttribute('aria-valuenow') === '100'", what='load bar 100%')
    page.screenshot(path=str(OUT / f'{engine}-title.png'), animations='disabled')

    perf = {}
    if engine == 'chromium':
        page.wait_for_timeout(1500)
        perf['titleLcpMs'] = round(page.evaluate('window.__shellPerf.lcp'), 1)
        assert 0 < perf['titleLcpMs'] < 2500, f"title LCP {perf['titleLcpMs']} ms"
        mark = page.evaluate('performance.now()')

    page.keyboard.press('Enter')
    on_screen(page, '.ng-menu-screen .ng-slab', 'menu')
    s = state(page)
    assert s['hash'] == '#/menu' and 'ng-slab' in s['active'], s
    assert page.title().startswith('Main menu | '), f'title: {page.title()}'
    assert page.locator('.ng-slab[tabindex="0"]').count() == 1, 'exactly one slab in the tab order'
    page.screenshot(path=str(OUT / f'{engine}-menu.png'), animations='disabled')

    labels = page.locator('.ng-slab .ng-slab-label').all_text_contents()
    assert labels == ['Play now', 'Season hub', 'Postseason', 'Film room', 'Settings'], labels

    # Season hub (index 1) is a real link now: no disabled state, and Enter opens it (targets below).
    page.keyboard.press('ArrowDown')
    assert page.evaluate("[document.activeElement.tagName, document.activeElement.getAttribute('href'), document.activeElement.getAttribute('aria-disabled')]") == ['A', '#/season', None], f'expected the Season hub link focused, got {state(page)}'

    targets = [(0, '#/play', '.fixture-score-number', 'Play now', 'site-main'), (1, '#/season', '.nc-hub', 'Season hub', 'nc-side-title'), (2, '#/postseason', '[data-action="playoff-run"]', 'Postseason', 'site-main'),
               (3, '#/film', '.audit-section', 'Film room', 'site-main'), (4, '#/settings', '.ng-settings .ng-motion', 'Settings', 'ng-panel-title')]
    for index, hsh, ready, label, focus in targets:
        page.keyboard.press('Home')
        for _ in range(index):
            page.keyboard.press('ArrowDown')
        focused = page.evaluate("document.activeElement.querySelector('.ng-slab-label')?.textContent")
        assert focused == label, f'cursor on {focused}, expected {label}'
        page.keyboard.press('Enter')
        on_screen(page, ready, label)
        s = state(page)
        assert s['hash'] == hsh, (label, s)
        # Focus lands when the screen change completes (a View Transition is at most 260 ms).
        try:
            poll(page, "(f) => (document.activeElement && (document.activeElement.className || document.activeElement.tagName)) === f", focus, timeout=3, what='focus')
        except AssertionError:
            raise AssertionError(f'{label}: focus should move to .{focus}, got {state(page)}')
        page.wait_for_timeout(1500)  # async results re-render the screen; focus must survive it
        s = state(page)
        assert s['active'] == focus, f'{label}: focus lost after re-render, got {s}'
        no_overflow(page, f'{engine} {label}')
        # Return to the menu by keyboard: Escape on Settings, browser Back elsewhere.
        if hsh == '#/settings':
            page.keyboard.press('Escape')
        else:
            page.go_back()
        on_screen(page, '.ng-menu-screen .ng-slab', 'menu again')
        s = state(page)
        assert s['hash'] == '#/menu', s
        cursor = page.evaluate("document.querySelector('.ng-slab[tabindex=\"0\"] .ng-slab-label').textContent")
        assert cursor == label, f'menu should reopen on {label}, got {cursor}'

    page.keyboard.press('Escape')
    on_screen(page, '.ng-title .ng-start', 'title via Escape')
    assert state(page)['hash'] in ('', '#/')

    if engine == 'chromium':
        tasks = page.evaluate('(m) => window.__shellPerf.longtasks.filter(t => t.start >= m)', mark)
        perf['shellLongTasks'] = tasks
        # Content screens (game, 138-team postseason, film room) render the existing
        # heavy pages; only title/menu/settings renders are budgeted here.
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()
    return perf


def late_result_during_change(browser, engine):
    """A result that lands between a screen change starting and being drawn must
    not draw the next screen early: focus would still be on the old page and the
    first arrow keys would be lost. Hold the drawing until the result is in."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    ctx.add_init_script("""(() => {
      const start = document.startViewTransition?.bind(document), Real = window.Worker;
      if (!start) return;
      window.Worker = function (...args) {
        const w = new Real(...args);
        w.addEventListener('message', (e) => { if (window.__hold && e.data.type !== 'progress') setTimeout(() => window.__draw?.(), 150); });
        return w;
      };
      document.startViewTransition = (update) => window.__hold
        ? start(() => new Promise((done) => { window.__draw = () => { window.__draw = null; window.__held = true; update(); done(); }; }))
        : start(update);
    })()""")
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(BASE + '#/play', wait_until='domcontentloaded', timeout=30000)
    on_screen(page, '.fixture-score-number', 'play')
    poll(page, "() => !document.querySelector('.loading-panel')", timeout=30, what='first forecast')
    if not page.evaluate("typeof document.startViewTransition === 'function'"):
        ctx.close()
        return False
    page.evaluate("""() => {
      window.__hold = true;
      new MutationObserver((_, o) => {
        if (!document.querySelector('.ng-slab')) return;
        o.disconnect();
        window.__first = document.activeElement.className || document.activeElement.tagName;
      }).observe(document, {childList: true, subtree: true});
      document.querySelector('[data-action="new-game"]').click();
      document.querySelector('a[href="#/menu"]').click();
    }""")
    poll(page, "() => !!window.__first && window.__held === true", timeout=30, what='menu drawn')
    first = page.evaluate('window.__first')
    assert 'ng-slab' in first, f'{engine}: the menu was drawn with focus on {first}, so arrow keys were lost'
    page.keyboard.press('Home')
    page.keyboard.press('ArrowDown')
    assert page.evaluate("document.activeElement.querySelector('.ng-slab-label')?.textContent") == 'Season hub'
    assert not errors, f'{engine} late result: {errors}'
    ctx.close()
    return True


def shell_long_tasks(browser):
    """Chromium only: no long task over 50 ms on title/menu/settings transitions."""
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    ctx.add_init_script(OBSERVERS)
    page = ctx.new_page()
    page.goto(BASE, wait_until='domcontentloaded', timeout=30000)
    on_screen(page, '.ng-title .ng-start', 'title')
    poll(page, "() => document.querySelector('.ng-load-bar')?.getAttribute('aria-valuenow') === '100'", what='load complete')
    page.wait_for_timeout(1500)
    mark = page.evaluate('performance.now()')
    for key, sel in (('Enter', '.ng-menu-screen .ng-slab'), ('End', None), ('Enter', '.ng-settings .ng-motion'),
                     ('Escape', '.ng-menu-screen .ng-slab'), ('Escape', '.ng-title .ng-start')):
        page.keyboard.press(key)
        if sel:
            page.locator(sel).first.wait_for(timeout=20000)
        page.wait_for_timeout(500)
    tasks = page.evaluate('(m) => window.__shellPerf.longtasks.filter(t => t.start >= m)', mark)
    ctx.close()
    worst = max([t['duration'] for t in tasks] or [0])
    assert worst <= 50, f'long task {worst:.0f} ms during shell transitions: {tasks}'
    return {'shellTransitionLongTasks': len(tasks), 'shellTransitionMaxMs': round(worst, 1)}


def deep_links(browser, engine):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844})
    page = None
    errors = []
    for hsh, sel in (('#/menu', '.ng-menu-screen'), ('#/settings', '.ng-settings'), ('#/play', '.fixture-score-number'),
                     ('#/postseason', '[data-action="playoff-run"]'), ('#/film', '.audit-section'), ('#/season', '.nc-hub'),
                     ('#/does-not-exist', '.ng-menu-screen'), ('#/', '.ng-title')):
        page = fresh_page(ctx, BASE + hsh, errors, page)
        on_screen(page, sel, hsh)
        if hsh == '#/does-not-exist':
            assert state(page)['hash'] == '#/menu', f'{hsh} should settle on #/menu, got {state(page)}'
        if hsh == '#/season':
            assert state(page)['hash'] == '#/season', f'#/season is a real route now, got {state(page)}'
    # In-page anchors are not routes: the skip link keeps the current screen.
    page = fresh_page(ctx, BASE + '#/play', errors, page)
    on_screen(page, '.fixture-score-number', 'play')
    page.locator('.skip-link').focus()
    page.keyboard.press('Enter')
    page.wait_for_timeout(300)
    assert state(page)['hash'] == '#/play' and page.locator('.fixture-score-number').count() > 0, state(page)
    # Brand returns to the menu at every width (the top-bar text link is hidden on phones).
    page.locator('a.brand').click()
    on_screen(page, '.ng-menu-screen', 'brand to menu')
    # Back and Forward walk the screen history.
    page.go_back()
    on_screen(page, '.fixture-score-number', 'back to play')
    page.go_forward()
    on_screen(page, '.ng-menu-screen', 'forward to menu')
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


def motion(browser, engine):
    # System reduced motion: html[data-motion=reduced], paged ticker, no running animations on the menu.
    ctx = browser.new_context(viewport={'width': 1024, 'height': 800}, reduced_motion='reduce')
    errors = []
    page = fresh_page(ctx, BASE + '#/menu', errors)
    on_screen(page, '.ng-menu-screen', 'menu reduced')
    assert state(page)['motion'] == 'reduced', state(page)
    records_loaded(page, 'menu reduced')
    assert page.locator('.ng-ticker.is-paged').count() == 1 and page.locator('.ng-ticker-track').count() == 0, f'reduced ticker should be paged: {state(page)}'
    first = page.locator('.ng-ticker-page li b').first.text_content()
    page.locator('[data-action="ticker-next"]').click()
    page.wait_for_timeout(200)
    assert page.locator('.ng-ticker-page li b').first.text_content() != first, 'next page shows other records'
    running = page.evaluate("() => document.getAnimations().filter(a => a.playState === 'running' && a.effect?.getTiming().iterations === Infinity).length")
    assert running == 0, f'{running} infinite animations under reduced motion'
    page = fresh_page(ctx, BASE + '#/', errors, page)
    on_screen(page, '.ng-title', 'title reduced')
    running = page.evaluate("() => document.getAnimations().filter(a => a.playState === 'running' && a.effect?.getTiming().iterations === Infinity).length")
    assert running == 0, f'{running} looping title animations under reduced motion'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()

    # Settings radio: Off, persisted across reload, wins over a full-motion system.
    ctx = browser.new_context(viewport={'width': 1024, 'height': 800}, reduced_motion='no-preference')
    page = fresh_page(ctx, BASE + '#/settings', errors)
    on_screen(page, '.ng-settings .ng-motion', 'settings')
    assert state(page)['motion'] == 'full', f'expected full motion, got {state(page)}'
    page.locator('input[data-field="motion"][value="off"]').check()
    poll(page, "() => document.documentElement.dataset.motion === 'off'", what='motion off')
    assert page.locator('input[data-field="motion"][value="off"]').is_checked(), 'Off radio not checked'
    assert 'Off' in page.locator('.ng-settings-now').text_content(), page.locator('.ng-settings-now').text_content()
    page = fresh_page(ctx, BASE + '#/settings', errors, page)  # a fresh load; localStorage persists in the context
    on_screen(page, '.ng-settings .ng-motion', 'settings after reload')
    assert state(page)['motion'] == 'off' and page.locator('input[value="off"]').is_checked(), 'Off persists across reload'
    page.keyboard.press('Escape')
    on_screen(page, '.ng-menu-screen', 'menu off')
    page.wait_for_timeout(300)
    assert page.evaluate('document.getAnimations().length') == 0, 'Off: no CSS animations at all'
    records_loaded(page, 'menu off')
    assert page.locator('.ng-ticker.is-paged').count() == 1, f'Off ticker should be paged: {state(page)}'
    # Back to Full: the crawling ticker returns.
    page.goto(BASE + '#/settings', wait_until='domcontentloaded')
    on_screen(page, '.ng-settings .ng-motion', 'settings')
    page.locator('input[data-field="motion"][value="full"]').check()
    poll(page, "() => document.documentElement.dataset.motion === 'full'", what='motion full')
    page.keyboard.press('Escape')
    on_screen(page, '.ng-menu-screen .ng-ticker-track', 'ticker crawl')
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


def ticker(browser, engine):
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    page = ctx.new_page()
    page.goto(BASE + '#/menu', wait_until='domcontentloaded')
    on_screen(page, '.ng-ticker-track', 'ticker')
    is_state = "(want) => document.querySelector('.ng-ticker-track')?.getAnimations()[0]?.playState === want"
    poll(page, is_state, 'running', what='ticker running')
    # The ticker shows only season records with the cutoff, never invented finals.
    flag = page.locator('.ng-ticker-flag').get_attribute('aria-label')
    assert flag.startswith('2026 records through '), flag
    first = page.locator('.ng-ticker-track li').first
    assert first.locator('.ng-tick-record').text_content().count('–') == 1, first.text_content()
    # Hover pauses.
    page.locator('.ng-ticker-viewport').hover()
    poll(page, is_state, 'paused', what='hover pause')
    page.mouse.move(5, 5)
    poll(page, is_state, 'running', what='resume after hover')
    # Focus pauses.
    page.locator('.ng-ticker-viewport').focus()
    poll(page, is_state, 'paused', what='focus pause')
    page.locator('.ng-slab').first.focus()
    poll(page, is_state, 'running', what='resume after blur')
    # Button pauses and survives re-render.
    btn = page.locator('[data-action="ticker-toggle"]')
    assert btn.get_attribute('aria-pressed') == 'false', btn.get_attribute('aria-pressed')
    btn.click()
    assert btn.get_attribute('aria-pressed') == 'true' and btn.text_content() == 'Play ticker', (btn.get_attribute('aria-pressed'), btn.text_content())
    page.mouse.move(5, 5)
    poll(page, is_state, 'paused', what='button pause')
    btn.click()
    poll(page, is_state, 'running', what='button resume')
    # Copies used for the seamless loop are hidden from assistive tech.
    total, hidden = page.evaluate("() => [document.querySelectorAll('.ng-ticker-track li').length, document.querySelectorAll('.ng-ticker-track li[aria-hidden=\"true\"]').length]")
    assert total == 2 * hidden and hidden > 0, (total, hidden)
    ctx.close()


def ceremony_guard(browser, engine):
    """While a ceremony runs, Back and menu routes are refused."""
    ctx = browser.new_context(viewport={'width': 1024, 'height': 800})
    page = ctx.new_page()
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(BASE + '#/menu', wait_until='domcontentloaded')
    on_screen(page, '.ng-menu-screen', 'menu')
    page.locator('a.ng-slab[href="#/postseason"]').click()
    on_screen(page, '[data-action="playoff-run"]', 'postseason')
    page.locator('[data-action="playoff-run"]').click()
    page.locator('#dynasty-showcase').wait_for(timeout=20000)
    page.go_back()
    page.wait_for_timeout(600)
    assert state(page)['hash'] == '#/postseason', f'Back during a ceremony must not leave the screen: {state(page)}'
    assert page.locator('#dynasty-showcase').count() == 1, 'showcase gone after Back'
    page.locator('#dynasty-showcase.stage-finish').wait_for(timeout=40000)
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


def layouts(browser, engine):
    errors = []
    rows = []
    for width in WIDTHS:
        ctx = browser.new_context(viewport={'width': width, 'height': 800 if width < 1000 else 900})
        page = None
        for hsh, sel in (('#/', '.ng-title .ng-start'), ('#/menu', '.ng-menu-screen .ng-slab'), ('#/settings', '.ng-settings .ng-motion')):
            page = fresh_page(ctx, BASE + hsh, errors, page)
            on_screen(page, sel, f'{hsh} {width}')
            page.wait_for_timeout(250)
            no_overflow(page, f'{engine} {width} {hsh}')
            small = page.evaluate("""() => [...document.querySelectorAll('main button, main summary, main a.ng-slab, main a.ng-ghost, main input[type=radio]')].filter(e => {
                const t = e.matches('input') ? e.closest('label') : e; const r = t.getBoundingClientRect(); const cs = getComputedStyle(t);
                return cs.visibility !== 'hidden' && r.width > 0 && (r.height < 44 || r.width < 44); }).map(e => e.className || e.tagName)""")
            # Inline links inside running text are exempt (WCAG 2.5.8 inline exception); every control is checked.
            assert not small, f'{engine} {width} {hsh}: targets under 44px: {small}'
            name = {'#/': 'title', '#/menu': 'menu', '#/settings': 'settings'}[hsh]
            page.screenshot(path=str(OUT / f'{engine}-{width}-{name}.png'), full_page=width < 600, animations='disabled')
            rows.append(f'{width}:{name}')
        page._gl_live['on'] = False
        ctx.close()
    assert not errors, f'{engine} JS errors: {errors}'
    if engine == 'chromium':  # forced-colors emulation is Chromium-only in Playwright
        ctx = browser.new_context(viewport={'width': 390, 'height': 844}, forced_colors='active')
        page = ctx.new_page()
        page.goto(BASE + '#/menu', wait_until='domcontentloaded')
        on_screen(page, '.ng-menu-screen .ng-slab', 'menu forced colors')
        styles = page.evaluate("""() => [...document.querySelectorAll('.ng-slab')].map(e => {const cs = getComputedStyle(e);
            return {border: cs.borderTopStyle + ' ' + cs.borderTopWidth, outline: cs.outlineStyle, current: e.tabIndex === 0}})""")
        assert all(st['border'] != 'none 0px' for st in styles), styles
        assert [st['outline'] for st in styles if st['current']] == ['solid'], 'selected slab is marked by more than colour'
        page.screenshot(path=str(OUT / f'{engine}-390-menu-forced-colors.png'), full_page=True)
        ctx.close()
        rows.append('390:menu-forced-colors')
    return rows


def main():
    report = {}
    with sync_playwright() as pw:
        for engine in ENGINES:
            browser = launch(pw, engine)
            try:
                r = {'keyboard': keyboard_walk(browser, engine)}
                deep_links(browser, engine)
                r['lateResultHeld'] = late_result_during_change(browser, engine)
                motion(browser, engine)
                ticker(browser, engine)
                ceremony_guard(browser, engine)
                r['layouts'] = len(layouts(browser, engine))
                if engine == 'chromium':
                    r['perf'] = shell_long_tasks(browser)
                report[engine] = r
                print(json.dumps({'engine': engine, **{k: v for k, v in r.items() if k != 'keyboard'},
                                  'titleLcpMs': r['keyboard'].get('titleLcpMs'), 'javascriptErrors': 0}), flush=True)
            finally:
                browser.close()
    (OUT / 'shell-report.json').write_text(json.dumps(report, indent=1) + '\n')
    print('shell checks passed:', ', '.join(report))


if __name__ == '__main__':
    main()
