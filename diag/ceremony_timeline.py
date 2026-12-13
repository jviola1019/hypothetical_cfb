"""Throwaway diagnostic: loop the 138-team ceremony in WebKit and log phase timing."""
import json, os, time
from playwright.sync_api import sync_playwright
URL = "http://127.0.0.1:4173/"
OBS = """() => { window.__log = []; const t0 = performance.now(); let maxGap = 0, last = performance.now();
  (function f(){ const n = performance.now(); maxGap = Math.max(maxGap, n - last); last = n; window.__maxGap = maxGap; requestAnimationFrame(f); })();
  new MutationObserver(() => { const o = document.querySelector('#dynasty-showcase'); const p = o ? o.dataset.phase : 'GONE';
    const e = document.querySelector('.error-strip'); const l = window.__log; const tag = p + (e ? ' ERR:' + e.textContent : '');
    if (!l.length || l[l.length-1].p !== tag) l.push({p: tag, t: Math.round(performance.now() - t0), gap: Math.round(maxGap)}); })
   .observe(document.body, {subtree: true, childList: true, attributes: true, attributeFilter: ['data-phase']}); }"""
results = []
with sync_playwright() as pw:
    b = pw.webkit.launch()
    for width in [int(w) for w in os.environ.get('W', '320,1024').split(',')]:
        for rep in range(int(os.environ.get('REPS', '6'))):
            ctx = b.new_context(viewport={"width": width, "height": 852}, device_scale_factor=2 if width < 500 else 1, reduced_motion="reduce")
            page = ctx.new_page(); errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.on("console", lambda m: errs.append('console.' + m.type + ': ' + m.text) if m.type in ('error', 'warning') else None)
            page.goto(URL, wait_until="domcontentloaded")
            page.locator(".market-ledger").wait_for(timeout=60000)
            t1 = time.monotonic()
            while '850' not in page.locator('.market-ledger').inner_text() and time.monotonic() - t1 < 60: time.sleep(0.3)
            page.locator('[data-action="tab-playoff"]').click()
            page.locator('[data-field="format"]').select_option("fullFbs138")
            seed = page.locator('.tournament-overview').get_attribute('data-tournament-seed')
            page.evaluate(OBS); c0 = time.monotonic()
            page.locator('[data-action="playoff-run"]').click(timeout=30000)
            done = False
            while time.monotonic() - c0 < 70:
                if page.evaluate("() => { const o = document.querySelector('#dynasty-showcase'); return !o || o.dataset.phase === 'finish'; }"):
                    done = True; break
                time.sleep(0.2)
            if not done: errs.append('WAIT: no finish within 70 s')
            log = page.evaluate("window.__log"); champ = next((x['t'] for x in log if x['p'].startswith('champion')), None)
            r = {"width": width, "rep": rep, "seed": seed, "wall": round(time.monotonic() - c0, 1), "championAt": champ, "maxFrameGap": page.evaluate("window.__maxGap"), "log": log, "errors": errs[:8]}
            print(json.dumps(r), flush=True); results.append(r); ctx.close()
    b.close()
bad = [r for r in results if r['championAt'] is None or r['championAt'] > 20000]
print('SUMMARY', len(results), 'runs;', len(bad), 'late or missing champion')
