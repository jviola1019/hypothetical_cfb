"""Throwaway: repeat the real live_browser WebKit check to measure the flake rate."""
import runpy, sys, time, traceback
from playwright.sync_api import sync_playwright
mod = runpy.run_path('tests/live_browser.py', run_name='lib')
ok = fail = 0
with sync_playwright() as pw:
    for rep in range(5):
        for width in (320, 1024):
            t = time.monotonic()
            try:
                mod['check'](pw.webkit, 'webkit', width); ok += 1; print('PASS', rep, width, round(time.monotonic() - t), flush=True)
            except Exception as e:
                fail += 1; print('FAIL', rep, width, round(time.monotonic() - t), str(e).splitlines()[0][:400], flush=True)
print('RESULT', ok, 'pass', fail, 'fail')
