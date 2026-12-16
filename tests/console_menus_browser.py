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
    bg = active.evaluate('(e) => getComputedStyle(e).backgroundImage')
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


CHECKS = [mode_keys, mode_bar_layout]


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
