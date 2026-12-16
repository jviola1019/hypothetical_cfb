#!/usr/bin/env python3
"""Redesign baseline: screenshots and phone performance numbers (Phase 0).

Records, it does not judge: this harness captures the current site so later
redesign PRs can be compared against it. It fails only when it cannot capture
(page does not load, controls missing, browser crash), never on a budget.

  - Screenshots: Game, Playoffs, Model & Validation at 320, 390, 430, 768, 1024,
    1366 and 1920 px, in every engine listed in GRIDIRON_ENGINES.
  - Performance (Chromium only, needs CDP): Pixel-class viewport, 4x CPU
    throttle, Slow-4G-style network; LCP, CLS, long tasks, interaction-to-paint
    on a menu tap, and first-load JS/CSS/font bytes (raw and gzip).

The site is served by a small built-in gzip static server (GitHub Pages serves
gzip; python -m http.server does not), from GRIDIRON_BASELINE_DIR (default:
dist/ if built, else the repository root, which build.mjs copies verbatim).

Env: GRIDIRON_ENGINES=chromium,webkit  GRIDIRON_BASELINE_OUT=/tmp/redesign-baseline
     GRIDIRON_CHROMIUM_EXECUTABLE (optional local browser override)
"""
from __future__ import annotations
import gzip, http.server, json, os, socketserver, threading, time
from functools import partial
from pathlib import Path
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
SITE = Path(os.environ.get('GRIDIRON_BASELINE_DIR') or (REPO / 'dist' if (REPO / 'dist/index.html').exists() else REPO))
OUT = Path(os.environ.get('GRIDIRON_BASELINE_OUT', '/tmp/redesign-baseline'))
ENGINES = [e for e in os.environ.get('GRIDIRON_ENGINES', 'chromium,webkit').split(',') if e]
WIDTHS = (320, 390, 430, 768, 1024, 1366, 1920)
TABS = (('game', 'tab-game'), ('playoffs', 'tab-playoff'), ('research', 'tab-research'))
GZIP_TYPES = ('.html', '.js', '.mjs', '.css', '.json', '.svg')
# Chrome DevTools-style Slow 4G: 150 ms RTT x 3.75, 1.6 Mbps down / 750 kbps up x 0.9.
SLOW_4G = {'offline': False, 'latency': 562.5, 'downloadThroughput': 1.6e6 * .9 / 8, 'uploadThroughput': 750e3 * .9 / 8}
CPU_THROTTLE = 4
PHONE = {'viewport': {'width': 412, 'height': 915}, 'device_scale_factor': 2.625, 'is_mobile': True, 'has_touch': True}


class GzipHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_head(self):
        path = Path(self.translate_path(self.path))
        if path.is_dir():
            path = path / 'index.html'
        if path.suffix in GZIP_TYPES and 'gzip' in self.headers.get('Accept-Encoding', '') and path.is_file():
            body = gzip.compress(path.read_bytes(), compresslevel=6)
            self.send_response(200)
            self.send_header('Content-Type', self.guess_type(str(path)))
            self.send_header('Content-Encoding', 'gzip')
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            return _Body(body)
        return super().send_head()


class _Body:
    def __init__(self, data):
        self.data = data

    def read(self, *_):
        d, self.data = self.data, b''
        return d

    def close(self):
        pass


def serve():
    handler = partial(GzipHandler, directory=str(SITE))
    httpd = socketserver.ThreadingTCPServer(('127.0.0.1', 0), handler)
    httpd.daemon_threads = True
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f'http://127.0.0.1:{httpd.server_address[1]}/'


def launch(pw, engine):
    kw = {'headless': True}
    if engine == 'chromium':
        kw['args'] = ['--no-sandbox']
        if os.environ.get('GRIDIRON_CHROMIUM_EXECUTABLE'):
            kw['executable_path'] = os.environ['GRIDIRON_CHROMIUM_EXECUTABLE']
    return getattr(pw, engine).launch(**kw)


def wait_shell(page, selector):
    page.locator(selector).first.wait_for(timeout=45000)
    poll_until(page, "() => document.fonts ? document.fonts.status==='loaded' : true", 20000, 'fonts loaded')
    page.wait_for_timeout(400)


def wait_ready(page):
    page.locator('.fixture-score-number').first.wait_for(timeout=45000)
    poll_until(page, "() => document.fonts ? document.fonts.status==='loaded' : true", 20000, 'fonts loaded')
    page.wait_for_timeout(400)


def screens(pw, engine, url):
    results = []
    browser = launch(pw, engine)
    try:
        for width in WIDTHS:
            ctx = browser.new_context(viewport={'width': width, 'height': 900}, device_scale_factor=1)
            page = ctx.new_page()
            errors = []
            page.on('pageerror', lambda e: errors.append(str(e)))
            row = {'engine': engine, 'width': width, 'shots': [], 'pageOverflowPx': {}}
            # Phase 3 shell: title (#/) and main menu (#/menu), captured before the content tabs.
            resp = page.goto(url, wait_until='domcontentloaded', timeout=45000)
            assert resp and resp.ok, f'{engine} {width}: page did not load'
            wait_shell(page, '.ng-title .ng-start')
            for name, ready_sel in (('title', None), ('menu', '.ng-menu-screen .ng-slab')):
                if ready_sel:
                    page.keyboard.press('Enter')
                    wait_shell(page, ready_sel)
                row['pageOverflowPx'][name] = page.evaluate('document.documentElement.scrollWidth-document.documentElement.clientWidth')
                shot = OUT / 'screens' / f'{engine}-{width}-{name}.png'
                page.screenshot(path=str(shot), full_page=width < 600, animations='disabled')
                row['shots'].append(shot.name)
            resp = page.goto(url + '#/play', wait_until='domcontentloaded', timeout=45000)
            wait_ready(page)
            for name, action in TABS:
                if name != 'game':
                    page.locator(f'[data-action="{action}"]').first.click()
                    page.wait_for_timeout(600)
                over = page.evaluate('document.documentElement.scrollWidth-document.documentElement.clientWidth')
                row['pageOverflowPx'][name] = over
                shot = OUT / 'screens' / f'{engine}-{width}-{name}.png'
                page.screenshot(path=str(shot), full_page=width < 600, animations='disabled')
                row['shots'].append(shot.name)
            row['uncaughtErrors'] = errors
            results.append(row)
            print(f'captured {engine} {width}: {", ".join(row["shots"])} overflow={row["pageOverflowPx"]} errors={len(errors)}', flush=True)
            ctx.close()
    finally:
        browser.close()
    return results


OBSERVERS = """
window.__perf={lcp:0,cls:0,longtasks:[],events:[]};
const po=(type,fn,opts={})=>{try{new PerformanceObserver(l=>l.getEntries().forEach(fn)).observe({type,buffered:true,...opts})}catch(e){}};
po('largest-contentful-paint',e=>{window.__perf.lcp=Math.max(window.__perf.lcp,e.renderTime||e.loadTime||e.startTime)});
po('layout-shift',e=>{if(!e.hadRecentInput)window.__perf.cls+=e.value});
po('longtask',e=>window.__perf.longtasks.push({start:e.startTime,duration:e.duration}));
po('event',e=>window.__perf.events.push({name:e.name,start:e.startTime,duration:e.duration}),{durationThreshold:16});
"""


def performance(pw, url):
    browser = launch(pw, 'chromium')
    try:
        ctx = browser.new_context(**PHONE)
        ctx.add_init_script(OBSERVERS)
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send('Network.enable')
        cdp.send('Network.emulateNetworkConditions', SLOW_4G)
        cdp.send('Emulation.setCPUThrottlingRate', {'rate': CPU_THROTTLE})
        resources = {}

        def on_response(r):
            kind = r.request.resource_type
            if kind not in ('script', 'stylesheet', 'font', 'image', 'fetch', 'document'):
                return
            if r.url in resources:
                return  # keep the earliest request (the worker re-requests shared modules)
            try:
                body = r.body()
            except Exception:
                return
            start = r.request.timing.get('startTime', 0)  # epoch ms when the request started
            resources[r.url] = {'type': kind, 'raw': len(body), 'gzip': len(gzip.compress(body, 6)), 'startEpochMs': start}
        page.on('response', on_response)
        t0 = time.time()
        # Game screen entered directly, as in the Phase 0 baseline (comparable LCP and bytes).
        page.goto(url + '#/play', wait_until='load', timeout=120000)
        wait_ready(page)
        page.wait_for_timeout(3000)
        load_wall = time.time() - t0
        first = page.evaluate('({lcp:__perf.lcp,cls:__perf.cls,longtasks:__perf.longtasks.slice(),nav:performance.getEntriesByType("navigation")[0]?.toJSON()})')
        # First load = requests that STARTED before the tap (request timing), not
        # handler arrival order, which the sync API may deliver late.
        tap_epoch_ms = time.time() * 1000
        before = page.evaluate('performance.now()')
        page.locator('[data-action="tab-playoff"]').first.tap()
        page.wait_for_timeout(2500)
        after = page.evaluate('({events:__perf.events.filter(e=>e.start>=%f),longtasks:__perf.longtasks.filter(t=>t.start>=%f),cls:__perf.cls})' % (before, before))
        for u, v in resources.items():
            v['phase'] = 'first-load' if 0 < v['startEpochMs'] < tap_epoch_ms else 'after-interaction'
        taps = [e for e in after['events'] if e['name'] in ('pointerdown', 'pointerup', 'click', 'touchstart', 'touchend')]

        def total(phase, types):
            rows = [v for v in resources.values() if v['phase'] == phase and v['type'] in types]
            return {'files': len(rows), 'raw': sum(r['raw'] for r in rows), 'gzip': sum(r['gzip'] for r in rows)}
        fonts_remote = sorted({u.split('/')[2] for u, v in resources.items() if v['type'] == 'font' and not u.startswith(url)})
        return {
            'profile': {'device': 'Pixel-class 412x915 @2.625x, mobile+touch', 'cpuThrottle': CPU_THROTTLE, 'network': SLOW_4G,
                        'server': 'built-in gzip static server (level 6), no-cache'},
            'lcpMs': round(first['lcp'], 1), 'clsAfterLoad': round(first['cls'], 4),
            'longTasksDuringLoad': {'count': len(first['longtasks']), 'maxMs': round(max([t['duration'] for t in first['longtasks']] or [0]), 1),
                                    'totalMs': round(sum(t['duration'] for t in first['longtasks']), 1)},
            'menuTap': {'interactionToNextPaintProxyMs': round(max([e['duration'] for e in taps] or [0]), 1),
                        'eventsObserved': taps,
                        'longTasksDuringTransition': {'count': len(after['longtasks']), 'maxMs': round(max([t['duration'] for t in after['longtasks']] or [0]), 1)},
                        'clsAfterTap': round(after['cls'], 4)},
            'firstLoadBytes': {'js': total('first-load', ('script',)), 'css': total('first-load', ('stylesheet',)),
                               'fonts': total('first-load', ('font',)), 'images': total('first-load', ('image',)),
                               'data': total('first-load', ('fetch',)), 'document': total('first-load', ('document',))},
            'remoteFontHosts': fonts_remote,
            'wallClockToReadySec': round(load_wall, 1),
            'resources': resources,
            'title': title_screen(browser, url),
        }
    finally:
        browser.close()


def title_screen(browser, url):
    """Phase 3 entry point (#/): LCP and long tasks on the same throttled phone profile."""
    ctx = browser.new_context(**PHONE)
    ctx.add_init_script(OBSERVERS)
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send('Network.enable')
    cdp.send('Network.emulateNetworkConditions', SLOW_4G)
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': CPU_THROTTLE})
    try:
        page.goto(url, wait_until='load', timeout=120000)
        wait_shell(page, '.ng-title .ng-start')
        page.wait_for_timeout(3000)
        first = page.evaluate('({lcp:__perf.lcp,cls:__perf.cls,longtasks:__perf.longtasks.slice()})')
        before = page.evaluate('performance.now()')
        page.keyboard.press('Enter')
        page.locator('.ng-menu-screen .ng-slab').first.wait_for(timeout=45000)
        page.wait_for_timeout(1500)
        after = page.evaluate('__perf.longtasks.filter(t=>t.start>=%f)' % before)
        return {'lcpMs': round(first['lcp'], 1), 'clsAfterLoad': round(first['cls'], 4),
                'longTasksDuringLoad': {'count': len(first['longtasks']), 'maxMs': round(max([t['duration'] for t in first['longtasks']] or [0]), 1)},
                'titleToMenuLongTasks': {'count': len(after), 'maxMs': round(max([t['duration'] for t in after] or [0]), 1)}}
    finally:
        ctx.close()


def main():
    (OUT / 'screens').mkdir(parents=True, exist_ok=True)
    httpd, url = serve()
    report = {'site': str(SITE), 'widths': WIDTHS, 'engines': ENGINES, 'screens': [], 'performance': None}
    try:
        with sync_playwright() as pw:
            for engine in ENGINES:
                report['screens'] += screens(pw, engine, url)
            if 'chromium' in ENGINES:
                report['performance'] = performance(pw, url)
    finally:
        httpd.shutdown()
    (OUT / 'baseline.json').write_text(json.dumps(report, indent=1) + '\n')
    p = report['performance']
    if p:
        print('PERF', json.dumps({k: p[k] for k in ('lcpMs', 'clsAfterLoad', 'longTasksDuringLoad', 'firstLoadBytes', 'remoteFontHosts')}), flush=True)
        print('PERF menuTap', json.dumps({k: v for k, v in p['menuTap'].items() if k != 'eventsObserved'}), flush=True)
        print('PERF title', json.dumps(p['title']), flush=True)
    print(f'Baseline written to {OUT}/baseline.json', flush=True)


if __name__ == '__main__':
    main()
