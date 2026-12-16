#!/usr/bin/env python3
"""Phase 2 proof: the pruned single stylesheet renders exactly like the full cascade.

Loads the real app twice per state, side by side:
  A) src/design/bundle.css replaced (via request routing) by the UNPRUNED
     concatenation of the eight former stylesheets (build_css_bundle.mjs --no-prune),
  B) the shipped, pruned src/design/bundle.css,
with identical seeded entropy. Then it compares getComputedStyle() for EVERY
property of EVERY element, plus ::before / ::after, across tabs, sub-tabs, the
138-team bracket, the championship ceremony and the research page, at 320, 768
and 1366 px. Animations are paused at t=0 in both, so timing cannot differ.

It also checks, per engine:
  - every declaration the build removed has a winning declaration the browser
    actually accepts (CSS.supports), so the winner cannot be silently dropped;
  - every text-bearing element asks for a font face that is self-hosted
    (no request falls back because a weight/style was not shipped);
  - no request leaves the origin (no remote fonts or CSS).

  python3 tests/css_bundle_equivalence_browser.py --full /tmp/full.css --report /tmp/removed.json
Env: GRIDIRON_ENGINES (default chromium,webkit), GRIDIRON_CHROMIUM_EXECUTABLE (optional).
"""
from __future__ import annotations
import argparse, functools, http.server, json, os, socketserver, threading
from pathlib import Path
import time
from playwright.sync_api import sync_playwright


def poll_until(page, fn, timeout_ms, what, arg=None):
    """Poll a predicate with page.evaluate(fn). A string wait_for_function is
    compiled with eval-like semantics, which the page CSP (script-src 'self')
    blocks in WebKit; a function passed to evaluate is not."""
    deadline = time.monotonic() + timeout_ms / 1000
    while True:
        if page.evaluate(fn, arg):
            return
        if time.monotonic() > deadline:
            raise AssertionError(f"timed out after {timeout_ms} ms waiting for {what}")
        page.wait_for_timeout(100)

REPO = Path(__file__).resolve().parents[1]
WIDTHS = tuple(int(w) for w in os.environ.get('GRIDIRON_EQ_WIDTHS', '320,768,1366').split(','))
# Faces Google Fonts declared at 7ae82b3 (from the removed @import URLs) and faces shipped now.
BASELINE_DECLARED = {'Barlow Condensed': {'normal': set(range(400, 901, 100)), 'italic': {600, 700, 800, 900}},
                     'Roboto Condensed': {'normal': set(range(400, 901, 100)), 'italic': set()}}
HOSTED = {'Barlow Condensed': {'normal': {400, 600, 700, 800, 900}, 'italic': {700, 900}},
          'Roboto Condensed': {'normal': set(range(400, 901, 50)), 'italic': set()}}  # variable 400-900


def font_regression(fam, weight, style):
    """None when text asking for (fam, weight, style) resolves to the same face now as at 7ae82b3.
    Exact-face requests must be hosted; a style the baseline never declared was synthesised from
    the upright face then and still is, so it needs the upright weight hosted."""
    if fam not in HOSTED:
        return None
    if weight in HOSTED[fam][style]:
        return None
    if weight not in BASELINE_DECLARED[fam][style] and not BASELINE_DECLARED[fam][style]:
        return None if weight in HOSTED[fam]['normal'] else f'{fam} {weight} (synthesised {style}) has no upright face'
    if weight not in BASELINE_DECLARED[fam][style]:
        return None if weight in HOSTED[fam][style] else f'{fam} {weight} {style}: matched a different declared face at baseline too; check manually'
    return f'{fam} {weight} {style} was declared at 7ae82b3 but is not self-hosted'

DETERMINISM = """
(() => {
  let s = 0x2026C0DE >>> 0;
  const next = () => { s = (s + 0x9E3779B9) >>> 0; let z = s; z = Math.imul(z ^ (z >>> 16), 0x85EBCA6B); z = Math.imul(z ^ (z >>> 13), 0xC2B2AE35); return (z ^ (z >>> 16)) >>> 0; };
  if (globalThis.crypto && crypto.getRandomValues) crypto.getRandomValues = (a) => { for (let i = 0; i < a.length; i++) a[i] = next() & (a.BYTES_PER_ELEMENT === 1 ? 0xFF : a.BYTES_PER_ELEMENT === 2 ? 0xFFFF : 0xFFFFFFFF); return a; };
  Math.random = () => next() / 4294967296;
})();
"""

SNAPSHOT = """
() => {
  // A screen-change View Transition still in flight is finished, not frozen: pausing its
  // ::view-transition animations (WebKit lists them here) would leave the overlay up and
  // block every later click. Element animations are paused at t=0 as before.
  for (const a of document.getAnimations()) { try { if (String(a.effect && a.effect.pseudoElement || '').startsWith('::view-transition')) a.finish(); else { a.pause(); a.currentTime = 0; } } catch (e) {} }
  const out = [];
  const els = [...document.querySelectorAll('*')];
  const fnv = (str) => { let h = 2166136261; for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619); } return (h >>> 0).toString(16); };
  const props = (cs) => { const o = []; for (let i = 0; i < cs.length; i++) { const p = cs[i]; o.push(p + ':' + cs.getPropertyValue(p)); } return o.sort().join(';'); };
  els.forEach((e, i) => {
    const key = i + ':' + e.tagName + '.' + String(e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className).slice(0, 60);
    // A pseudo-element whose content is none/normal generates no box: compare its content only.
    const pseudo = (which) => { const cs = getComputedStyle(e, which); const c = cs.content; return (c === 'none' || c === 'normal') ? 'nobox:' + c : fnv(props(cs)); };
    out.push([key, fnv(props(getComputedStyle(e))), pseudo('::before'), pseudo('::after')]);
  });
  return out;
}
"""

DETAIL = """
(idx) => {
  const e = document.querySelectorAll('*')[idx];
  const pick = (cs) => { const o = {}; for (let i = 0; i < cs.length; i++) o[cs[i]] = cs.getPropertyValue(cs[i]); return o; };
  return {self: pick(getComputedStyle(e)), before: pick(getComputedStyle(e, '::before')), after: pick(getComputedStyle(e, '::after'))};
}
"""

FONT_REQUESTS = """
() => {
  const seen = {};
  for (const e of document.querySelectorAll('body *')) {
    if (![...e.childNodes].some(n => n.nodeType === 3 && n.textContent.trim())) continue;
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    const fam = cs.fontFamily.split(',')[0].trim().replace(/^["']|["']$/g, '');
    const k = fam + '|' + cs.fontWeight + '|' + (cs.fontStyle.startsWith('oblique') ? 'italic' : cs.fontStyle);
    seen[k] = (seen[k] || 0) + 1;
  }
  return seen;
}
"""


def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def handle(self):
            try:
                super().handle()
            except (BrokenPipeError, ConnectionResetError):
                pass
    handler = functools.partial(Quiet, directory=str(REPO))
    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f'http://127.0.0.1:{httpd.server_address[1]}/'


def ready(page):
    page.locator('.fixture-score-number').first.wait_for(timeout=45000)
    page.locator('.market-ledger').wait_for(timeout=90000)
    poll_until(page, "() => Boolean(document.querySelector('.market-ledger') && document.querySelector('.market-ledger').innerText.includes('850'))", 90000, 'the 850-game market ledger')
    poll_until(page, "() => document.fonts.status==='loaded'", 20000, 'fonts loaded')
    page.wait_for_timeout(500)


def states():
    """(name, action) pairs applied in order to both pages."""
    def click(sel):
        def act(p):
            p.locator(sel).first.click()
            p.wait_for_timeout(700)
        return act

    seq = [('game', lambda p: None)]
    seq += [(f'game-subtab-{i}', (lambda i: lambda p: (p.locator('.era-subtabs button').nth(i).click(), p.wait_for_timeout(700)))(i)) for i in range(4)]
    seq += [('playoffs-12', click('[data-action="tab-playoff"]'))]
    seq += [('playoffs-138', lambda p: (p.locator('[data-field="format"]').select_option('fullFbs138'), p.wait_for_timeout(1200)))]

    def finish(p):
        p.locator('[data-action="playoff-run"]').click(timeout=30000)
        p.locator('#dynasty-showcase.stage-finish').wait_for(timeout=90000)
        p.wait_for_timeout(800)

    def trophy(p):
        p.locator('#dynasty-showcase [data-action="showcase-dismiss"]').click()
        p.locator('.awards-showcase').first.wait_for(timeout=20000)
        p.wait_for_timeout(1200)

    seq += [('ceremony-finish', finish), ('trophy-case', trophy)]
    seq += [('research', lambda p: (p.locator('[data-action="tab-research"]').first.click(), p.locator('.audit-section').first.wait_for(timeout=30000), p.wait_for_timeout(1200)))]

    # Phase 3 shell screens (layer 09): menu with crawling ticker, settings,
    # Reduced motion (paged ticker), title. Animations are paused at t=0 by SNAPSHOT.
    def shell(action, selector):
        def act(p):
            action(p)
            p.locator(selector).first.wait_for(timeout=20000)
            poll_until(p, "() => document.fonts.status==='loaded'", 20000, 'fonts loaded')
            p.wait_for_timeout(700)
        return act
    seq += [('shell-menu', shell(lambda p: p.locator('a.brand').first.click(), '.ng-menu-screen .ng-ticker-track'))]
    seq += [('shell-settings', shell(lambda p: p.locator('a.ng-slab[href="#/settings"]').click(), '.ng-settings .ng-motion'))]
    seq += [('shell-settings-reduced', shell(lambda p: p.locator('input[data-field="motion"][value="reduced"]').check(), 'html[data-motion="reduced"] .ng-settings'))]
    seq += [('shell-menu-reduced', shell(lambda p: p.locator('a.ng-back').click(), '.ng-menu-screen .ng-ticker.is-paged'))]
    seq += [('shell-title', shell(lambda p: p.keyboard.press('Escape'), '.ng-title .ng-start'))]
    return seq


def compare(engine_name, width, state, a, b, failures):
    sa, sb = a.evaluate(SNAPSHOT), b.evaluate(SNAPSHOT)
    if [x[0] for x in sa] != [x[0] for x in sb]:
        failures.append(f'{engine_name} {width} {state}: DOM differs between variants ({len(sa)} vs {len(sb)} elements); cannot compare')
        return 0
    bad = [i for i, (x, y) in enumerate(zip(sa, sb)) if x[1:] != y[1:]]
    for i in bad[:5]:
        da, db = a.evaluate(DETAIL, i), b.evaluate(DETAIL, i)
        diffs = []
        for part in ('self', 'before', 'after'):
            for k in sorted(set(da[part]) | set(db[part])):
                if da[part].get(k) != db[part].get(k):
                    diffs.append(f'{part}.{k}: full={da[part].get(k)!r} bundle={db[part].get(k)!r}')
        failures.append(f'{engine_name} {width} {state}: {sa[i][0]} differs: ' + '; '.join(diffs[:6]))
    if len(bad) > 5:
        failures.append(f'{engine_name} {width} {state}: ... {len(bad) - 5} more differing elements')
    return len(sa)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--full', required=True, help='unpruned concatenation from build_css_bundle.mjs --no-prune')
    ap.add_argument('--report', required=True, help='JSON from build_css_bundle.mjs --report')
    args = ap.parse_args()
    full_css = Path(args.full).read_text(encoding='utf-8')
    removed = json.loads(Path(args.report).read_text(encoding='utf-8'))['removed']
    winners = sorted({w['winner'] for r in removed for w in r['winners']})
    pairs = [[r['removed'], w['winner']] for r in removed for w in r['winners']]
    engines = [e for e in os.environ.get('GRIDIRON_ENGINES', 'chromium,webkit').split(',') if e]
    httpd, url = serve()
    failures, summary = [], []
    try:
        with sync_playwright() as pw:
            for engine_name in engines:
                kw = {'headless': True}
                if engine_name == 'chromium':
                    kw['args'] = ['--no-sandbox']
                    if os.environ.get('GRIDIRON_CHROMIUM_EXECUTABLE'):
                        kw['executable_path'] = os.environ['GRIDIRON_CHROMIUM_EXECUTABLE']
                browser = getattr(pw, engine_name).launch(**kw)
                try:
                    # 1. Every winning declaration is accepted by this engine.
                    probe = browser.new_page()
                    probe.goto(url + 'index.html', wait_until='domcontentloaded')
                    # Unsafe only if this engine accepts the removed declaration but rejects its winner:
                    # then the removed one would have applied. If it rejects both, neither ever applied.
                    rejected = probe.evaluate("""(pairs) => { const ok = t => { const k = t.indexOf(':'); const p = t.slice(0, k).trim();
                        const v = t.slice(k + 1).replace(/!\\s*important\\s*$/i, '').trim(); return CSS.supports(p, v); };
                        const unsafe = [], both = [];
                        for (const [rem, win] of pairs) { if (ok(win)) continue; (ok(rem) ? unsafe : both).push(rem + '  ->  ' + win); }
                        return {unsafe, both}; }""", pairs)
                    probe.close()
                    for t in rejected['unsafe']:
                        failures.append(f'{engine_name}: winner rejected but removed declaration accepted, so removal changes rendering: {t}')
                    for t in rejected['both']:
                        print(f'{engine_name}: note, engine rejects both removed and winner (no effect): {t}')
                    summary.append(f'{engine_name}: {len(pairs)} removed/winner pairs checked with CSS.supports: {len(rejected["unsafe"])} unsafe, {len(rejected["both"])} rejected on both sides')
                    for width in WIDTHS:
                        pages, offsite = [], []
                        for variant in ('full', 'bundle'):
                            ctx = browser.new_context(viewport={'width': width, 'height': 900})
                            ctx.add_init_script(DETERMINISM)
                            if variant == 'full':
                                ctx.route('**/src/design/bundle.css', lambda r: r.fulfill(status=200, content_type='text/css', body=full_css))
                            page = ctx.new_page()
                            page.on('request', lambda r: offsite.append(r.url) if not r.url.startswith(url) and not r.url.startswith('data:') else None)
                            page.goto(url + '#/play', wait_until='domcontentloaded', timeout=45000)  # '#/' is now the title screen
                            ready(page)
                            pages.append(page)
                        compared = 0
                        fonts_needed = {}
                        for name, act in states():
                            for p in pages:
                                act(p)
                            compared += compare(engine_name, width, name, pages[0], pages[1], failures)
                            for k, n in pages[1].evaluate(FONT_REQUESTS).items():
                                fonts_needed[k] = fonts_needed.get(k, 0) + n
                        for k in fonts_needed:
                            fam, weight, style = k.split('|')
                            problem = font_regression(fam, int(float(weight)), style)
                            if problem:
                                failures.append(f'{engine_name} {width}: {problem}')
                        if offsite:
                            failures.append(f'{engine_name} {width}: off-origin requests: {sorted(set(offsite))[:5]}')
                        summary.append(f'{engine_name} {width}: {len(states())} states, {compared} element snapshots compared, fonts requested: {sorted(fonts_needed)}')
                        print(summary[-1], flush=True)
                        for p in pages:
                            p.context.close()
                finally:
                    browser.close()
    finally:
        httpd.shutdown()
    print('\n'.join(summary))
    if failures:
        print('FAILURES:\n' + '\n'.join(failures[:60]))
        raise SystemExit(1)
    print(f'PASS: pruned bundle is computed-style identical to the full cascade; no removal of the {len(removed)} declarations can change rendering in this engine')


if __name__ == '__main__':
    main()
