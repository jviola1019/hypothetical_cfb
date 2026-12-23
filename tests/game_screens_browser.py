"""Phase 4b checks for Game Day, Results, Postseason and Film Room in real browsers.

readable       every visible text node on the three screens, disclosures open, meets
               4.5:1 (3:1 for large text); gradients count at their worst colour stop
drive_tracker  Previous, Play, Pause and Next work by keyboard, a new game stops playback
gameday_intro  closes itself inside 4 s, tap/Enter/Escape skip, focus returns, motion settings
award_names    roster names appear in the awards table, never on a card or beside a figure
bracket_fit    no text overlaps in a bracket card, a lone round fills the shell, no overflow

Run with a static server on 127.0.0.1:4173. Env as tests/shell_browser.py.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from shell_browser import BASE, ENGINES, fresh_page, launch, no_overflow, on_screen, poll  # noqa: E402
from playwright.sync_api import sync_playwright  # noqa: E402

CONTRAST = r"""()=>{
const parse=c=>{const m=c.replace('srgb','').match(/[\d.]+/g).map(Number),k=c.startsWith('color(')?255:1;return [m[0]*k,m[1]*k,m[2]*k,m[3]===undefined?1:m[3]]};
const lum=c=>{const f=c.slice(0,3).map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4});return .2126*f[0]+.7152*f[1]+.0722*f[2]};
const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);
const bad=[];let nodes=0,photo=0;
document.querySelectorAll('details').forEach(d=>d.open=true);
const walk=document.createTreeWalker(document.querySelector('#app'),NodeFilter.SHOW_TEXT);let n;
while(n=walk.nextNode()){
 const text=n.textContent.trim(),e=n.parentElement;if(!text||e.closest('svg:not(.viz),option,.era-trophy-mark,.era-research-watermark'))continue; // the last two are aria-hidden ornaments
 const s=getComputedStyle(e),r=e.getBoundingClientRect();
 if(s.visibility==='hidden'||r.width<2||r.height<2||e.closest('[disabled]:not(.fixture-bracket)'))continue; // pending bracket cards still carry team names
 // Possible grounds behind the text: every stop of a gradient, laid over what lies below it.
 const layers=[];let x=e,alpha=1,image=false;
 for(;x;x=x.parentElement){
  const c=getComputedStyle(x);alpha*=+c.opacity;
  const flat=parse(c.backgroundColor),thin=/px [0-8](\.\d+)?px$/.test(c.backgroundSize)&&c.backgroundRepeat==='repeat-x', // a dotted rule under the text, not a ground
   stops=thin?[]:(c.backgroundImage.match(/rgba?\([^)]*\)|color\(srgb[^)]*\)/g)||[]).map(parse);
  if(c.backgroundImage.includes('url('))image=true;
  if(stops.length)layers.push(stops);
  if(flat[3]>0)layers.push([flat]);
  if(flat[3]===1||(stops.length&&stops.every(v=>v[3]===1)))break;
  if(image)break;
 }
 if(image){photo++;continue;}
 nodes++;
 let grounds=[[7,18,46,1]];
 for(const layer of layers.reverse())grounds=layer.flatMap(c=>grounds.map(g=>over(c,g))).slice(0,64);
 const ink=parse(e.closest('svg')?s.fill:s.color);ink[3]*=alpha;
 const ratio=Math.min(...grounds.map(g=>{const a=lum(over(ink,g)),b=lum(g);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05)}));
 const px=parseFloat(s.fontSize),large=px>=24||(px>=18.66&&+s.fontWeight>=700);
 if(ratio<(large?3:4.5))bad.push([+ratio.toFixed(2),(e.closest('[class]')?.className||e.tagName).toString().slice(0,44)+' <'+e.tagName.toLowerCase()+'>',text.slice(0,36)]);
}
return {nodes,photo,bad}}"""


def open_screen(ctx, route, errors):
    page = fresh_page(ctx, BASE + route, errors)
    on_screen(page, '.era-reports', route)
    poll(page, "() => !/Analyzing|Preparing|LOADING/.test(document.querySelector('#main').innerText)", timeout=40, what=f'{route} loaded')
    if route == '#/film':  # the uncertainty and player-evaluation panels arrive last
        poll(page, "() => document.querySelector('.era-reports .coverage-bars') && document.querySelector('.evaluation-bar')", timeout=40, what='film evidence')
    return page


def readable(browser, engine):
    out = {}
    for width in (1448, 390):
        ctx = browser.new_context(viewport={'width': width, 'height': 1000}, reduced_motion='reduce')
        for route in ('#/play', '#/postseason', '#/film'):
            errors = []
            page = open_screen(ctx, route, errors)
            if route == '#/postseason':  # after a played round, when winners and scores are showing
                page.locator('[data-action="playoff-next"]').click()
                poll(page, "() => document.querySelector('.fixture-bracket.is-final')", what='round played')
                page.locator('.fixture-bracket.is-final').first.click()  # and with one full playoff game report open
                poll(page, "() => document.querySelector('#game-inspector .score-table')", what='playoff game report')
            got = page.evaluate(CONTRAST)
            assert got['nodes'] > 60, f'{engine} {route} at {width}: only {got["nodes"]} text nodes measured'
            groups = {}
            for ratio, where, text in got['bad']:
                g = groups.setdefault(where, [ratio, 0, text])
                g[0], g[1] = min(g[0], ratio), g[1] + 1
            for where, g in sorted(groups.items(), key=lambda kv: kv[1][0]):
                print('  ', route, width, g[0], f'x{g[1]}', where, '|', g[2])
            out[f'{route}@{width}'] = [got['nodes'], len(got['bad'])]
            assert not errors, f'{engine} JS errors: {errors}'
            page.close()
        ctx.close()
    failed = {k: v for k, v in out.items() if v[1]}
    assert not failed, f'{engine} unreadable text [measured, failing]: {failed}'
    return {'readableTextNodes': out}


def drive_tracker(browser, engine):
    ctx = browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
    errors = []
    page = open_screen(ctx, '#/play', errors)
    read = "() => {const t=document.querySelector('#drive-tracker'),q=k=>t.querySelector(`[data-dt=${k}]`).textContent;return {title:q('title'),a:q('scoreA'),b:q('scoreB'),play:t.querySelector('[data-action=drive-play]').textContent,live:t.querySelector('.dt-line').getAttribute('aria-live'),final:document.querySelector('#broadcast-result .fixture-score-number').textContent.match(/\\d+/g).join()}}"
    first = page.evaluate(read)
    total = int(first['title'].split(' of ')[1])
    assert first['title'] == f'Drive {total} of {total}' and f"{first['a']},{first['b']}" == first['final'], first
    page.locator('[data-action="drive-prev"]').focus()
    page.keyboard.press('Enter')
    assert page.evaluate(read)['title'] == f'Drive {total - 1} of {total}'
    page.locator('[data-action="drive-next"]').focus()
    page.keyboard.press('Enter')
    assert page.evaluate(read)['title'] == f'Drive {total} of {total}'
    assert page.evaluate("() => document.activeElement.dataset.action") == 'drive-play', 'focus must not fall off a disabled button'
    page.keyboard.press('Enter')  # from the last drive, Play starts again at the first
    got = page.evaluate(read)
    assert got['title'] == f'Drive 1 of {total}' and got['play'] == 'Pause drives' and got['live'] == 'off', got
    poll(page, "() => document.querySelector('[data-dt=title]').textContent.startsWith('Drive 2 ')", what='playback moves on')
    assert page.evaluate("() => document.querySelector('.dt-ball').getAnimations().length") == 0, 'Reduced motion must not slide the ball'
    page.keyboard.press('Enter')
    held = page.evaluate(read)
    page.wait_for_timeout(1700)
    assert page.evaluate(read)['title'] == held['title'] and held['play'] == 'Play drives', 'Pause must hold the drive'
    page.keyboard.press('Enter')
    page.locator('.game-canvas [data-action="new-game"]').click()
    page.keyboard.press('Escape')
    poll(page, "() => !document.querySelector('.gameday-intro')", what='intro closed')
    got = page.evaluate(read)
    count = got['title'].split(' of ')
    assert got['play'] == 'Play drives' and count[0] == 'Drive ' + count[1] and f"{got['a']},{got['b']}" == got['final'], got
    small = page.evaluate("() => [...document.querySelectorAll('.dt-controls button')].filter(b=>b.getBoundingClientRect().height<44).length")
    assert small == 0, 'tracker buttons must be 44 px tall'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()


def gameday_intro(browser, engine):
    ctx = browser.new_context(viewport={'width': 1366, 'height': 900})
    errors = []
    page = open_screen(ctx, '#/play', errors)
    play = page.locator('.game-canvas [data-action="new-game"]')
    seed = "() => document.querySelector('.fixture-score').dataset.gameSeed"
    before = page.evaluate(seed)
    open_, gone = "() => document.querySelector('.gameday-intro')?.dataset.mode", "() => !document.querySelector('.gameday-intro')"
    play.click()
    assert page.evaluate(open_) == 'full'
    assert page.evaluate(seed) != before, 'the result must already be on the page behind the intro'
    assert page.evaluate("() => document.activeElement.hasAttribute('data-intro-skip') && document.querySelector('#app').inert")
    poll(page, gone, timeout=4.6, what='intro closes by itself')
    assert page.evaluate("() => document.activeElement.dataset.action === 'new-game' && !!document.activeElement.closest('.game-canvas') && !document.querySelector('#app').inert"), 'focus returns to the button'
    play.click()
    assert page.evaluate(gone), 'a replay of the same matchup goes straight to the game'
    venues = ['a', 'b']
    for how in ('Escape', 'tap'):
        page.locator('[data-field="venue"]').select_option(venues.pop())
        play.click()
        assert page.evaluate(open_) == 'full', how
        page.mouse.click(40, 40) if how == 'tap' else page.keyboard.press(how)
        assert page.evaluate(gone), f'{how} must skip'
        assert page.evaluate('() => location.hash') == '#/play', f'{how} must not leave the screen'
    assert not errors, f'{engine} JS errors: {errors}'
    ctx.close()
    for motion, want in (('reduced', 'static'), ('off', None)):
        ctx = browser.new_context(viewport={'width': 390, 'height': 844})
        ctx.add_init_script(f"localStorage.setItem('gl26:motion','{motion}')")
        page = open_screen(ctx, '#/play', errors)
        assert page.evaluate("() => document.documentElement.dataset.motion") == motion
        page.locator('.game-canvas [data-action="new-game"]').click()
        assert page.evaluate(open_) == want, motion
        if want:
            moving = page.evaluate("() => document.querySelector('.gameday-intro').getAnimations({subtree:true}).length")
            assert moving == 0, 'the static card must not move'
            no_overflow(page, f'{engine} static intro')
            page.keyboard.press('Enter')
            assert page.evaluate(gone), 'Enter must skip'
        ctx.close()


def bracket_fit(browser, engine):
    clash = """()=>[...document.querySelectorAll('.bracket-team,.full-team,.seed-row,.era-bracket-team')].filter(t=>{
      const box=[...t.children].map(c=>{const r=document.createRange();r.selectNodeContents(c);return r.getBoundingClientRect()}).filter(r=>r.width);
      return box.some((a,i)=>box.slice(i+1).some(b=>a.left<b.right-1&&b.left<a.right-1&&a.top<b.bottom-1&&b.top<a.bottom-1))}).map(t=>t.className+': '+t.innerText.replace(/\\s+/g,' ')).slice(0,6)"""
    for width in (320, 390, 1448):
        ctx = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
        errors = []
        page = open_screen(ctx, '#/postseason', errors)
        assert not (bad := page.evaluate(clash)), f'{engine} {width}: overlapping text {bad}'
        fill = page.evaluate("""()=>{const s=document.querySelector('.bracket-shell').getBoundingClientRect(),c=[...document.querySelectorAll('.bracket-shell .fixture-bracket')].map(e=>e.getBoundingClientRect());
          return (Math.max(...c.map(r=>r.right))-Math.min(...c.map(r=>r.left)))/s.width}""")
        assert fill > .8, f'{engine} {width}: a lone round fills only {fill:.0%} of the bracket'
        no_overflow(page, f'{engine} postseason {width}')
        split = page.evaluate("""()=>[...document.querySelectorAll('.tournament-overview strong')].filter(e=>{const n=e.firstChild,w=e.textContent.split(' ').pop(),r=document.createRange();
          r.setStart(n,e.textContent.length-w.length);r.setEnd(n,e.textContent.length);return r.getClientRects().length>1}).map(e=>e.textContent)""")
        assert not split, f'{engine} {width}: a word breaks across lines in {split}'
        page.locator('[data-action="bracket-full"]').click()
        assert not (bad := page.evaluate(clash)), f'{engine} {width} full tree: overlapping text {bad}'
        no_overflow(page, f'{engine} full tree {width}')
        assert not errors, f'{engine} JS errors: {errors}'
        ctx.close()


def award_names(browser, engine):
    """Roster names stay in the awards table: none on a card or beside a figure."""
    for width in (390, 1448):
        ctx = browser.new_context(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
        errors = []
        page = open_screen(ctx, '#/postseason', errors)
        for played in range(1, 5):
            page.locator('.era-playoff-actions [data-action="playoff-next"]').click()
            poll(page, "(n) => document.querySelectorAll('.bracket-shell .bracket-column').length >= n", min(played + 1, 4), what=f'round {played}')
        poll(page, "() => document.querySelectorAll('.award-card').length === 4", what='awards')
        got = page.evaluate("""() => ({names:[...document.querySelectorAll('.award-ledger tbody tr')].map(r=>r.children[1].innerText.trim()),
          awards:[...document.querySelectorAll('.award-ledger tbody th')].map(e=>e.innerText.trim()),
          stats:[...document.querySelectorAll('.award-card .award-stat')].map(e=>(e.innerText.match(/\\d+/g)||[]).map(Number)),
          cards:[...document.querySelectorAll('.award-card')].map(c=>c.innerText), poses:[...document.querySelectorAll('.award-card [data-retro-player]')].map(i=>i.dataset.retroPlayer)})""")
        assert len(got['names']) == 4 and all(got['names']), got
        assert [a.upper() for a in got['awards']] == ['MVP', 'OPOY', 'DPOY', 'TITLE GAME MVP'], got
        want = ['defender' if i == 2 else 'qb' if s[0] > s[1] + s[2] else 'runner' for i, s in enumerate(got['stats'])]
        assert got['poses'] == want, f'a figure contradicts its statistics: {got}'
        for name in got['names']:
            assert not any(name.upper() in card.upper() for card in got['cards']), f'{engine}: {name} is printed on an award card'
        no_overflow(page, f'{engine} awards {width}')
        assert not errors, f'{engine} JS errors: {errors}'
        ctx.close()


CHECKS = [readable, drive_tracker, gameday_intro, bracket_fit, award_names]


def main():
    want = sys.argv[1:]
    with sync_playwright() as pw:
        for engine in ENGINES:
            browser = launch(pw, engine)
            try:
                for check in CHECKS:
                    if want and check.__name__ not in want:
                        continue
                    out = check(browser, engine)
                    print(json.dumps({'engine': engine, 'check': check.__name__, 'ok': True, **(out or {})}), flush=True)
            finally:
                browser.close()
    print('game screen checks passed:', ', '.join(ENGINES))


if __name__ == '__main__':
    main()
