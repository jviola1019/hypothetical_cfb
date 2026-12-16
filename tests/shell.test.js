import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {ROUTES,parseRoute,hashFor,isContentScreen,MENU_ITEMS,moveCursor,MOTION_PREFS,MOTION_STORAGE_KEY,normalizeMotionPref,effectiveMotion,
  tickerItems,tickerPage,cutoffLabel,TIPS,tipFor,loadProgress} from '../src/shell.js';

const read=p=>readFileSync(new URL(`../${p}`,import.meta.url),'utf8');

test('every route round-trips through hashFor and parseRoute',()=>{
  for(const screen of Object.keys(ROUTES))assert.equal(parseRoute(hashFor(screen)),screen);
  assert.equal(new Set(Object.values(ROUTES).map(r=>r.hash)).size,Object.keys(ROUTES).length,'hashes are unique');
  assert.equal(hashFor('season'),'#/season');
  assert.throws(()=>hashFor('nope'),/Unknown screen/);
});

test('empty hash is the title; unknown #/ routes fall back to the menu; anchors are not routes',()=>{
  for(const h of ['','#','#/','#/title',undefined,null])assert.equal(parseRoute(h),'title',String(h));
  assert.equal(parseRoute('#/season'),'season');
  for(const h of ['#/nope','#/menu/extra','#/season/extra'])assert.equal(parseRoute(h),'menu',h);
  for(const h of ['#game-details','#main','#ledger'])assert.equal(parseRoute(h),null,h);
  assert.equal(parseRoute('#/'+'x'.repeat(80)),null,'over-long hashes are ignored');
});

test('content screens are exactly the three existing app tabs',()=>{
  assert.deepEqual(Object.keys(ROUTES).filter(isContentScreen),['game','playoff','research']);
  const app=read('src/app.js');
  assert.match(app,/state\.tab==='game'\?gamePage\(\):state\.tab==='playoff'\?playoffPage\(\):researchPage\(\)/,'app.js still renders all three tabs');
});

test('menu items: five slabs, none locked, every slab has a route, no promise of a later update',()=>{
  assert.deepEqual(MENU_ITEMS.map(m=>m.label),['Play now','Season hub','Postseason','Film room','Settings']);
  assert.deepEqual(MENU_ITEMS.filter(m=>m.locked).map(m=>m.id),[],'Season hub ships in Phase 4a, so nothing is locked');
  for(const m of MENU_ITEMS)assert.ok(ROUTES[m.id],`${m.id} has a route`);
  for(const m of MENU_ITEMS)assert.doesNotMatch(m.detail,/next update|coming soon/i,`${m.id} detail promises nothing unshipped`);
  for(const m of MENU_ITEMS)assert.ok(m.detail.length>10&&m.detail.length<90,`${m.id} detail is one short line`);
  assert.ok(Object.isFrozen(MENU_ITEMS)&&MENU_ITEMS.every(Object.isFrozen));
});

test('cursor wraps both ways, Home/End jump, unknown keys and bad indices are safe',()=>{
  const n=MENU_ITEMS.length;
  assert.equal(moveCursor(0,'ArrowDown'),1);
  assert.equal(moveCursor(n-1,'ArrowDown'),0);
  assert.equal(moveCursor(0,'ArrowUp'),n-1);
  assert.equal(moveCursor(3,'Home'),0);
  assert.equal(moveCursor(1,'End'),n-1);
  assert.equal(moveCursor(2,'a'),2);
  assert.equal(moveCursor(-4,'ArrowDown'),1);
  assert.equal(moveCursor(99,'ArrowUp'),n-1);
  assert.equal(moveCursor(1.5,'Home'),0);
  let i=0;for(let k=0;k<n;k++)i=moveCursor(i,'ArrowDown');assert.equal(i,0,'n presses return to start');
});

test('motion preference: system follows the OS, explicit choices win, junk falls back to system',()=>{
  assert.deepEqual(MOTION_PREFS,['system','full','reduced','off']);
  assert.equal(MOTION_STORAGE_KEY,'gl26:motion');
  assert.equal(effectiveMotion('system',false),'full');
  assert.equal(effectiveMotion('system',true),'reduced');
  for(const os of [true,false]){
    assert.equal(effectiveMotion('full',os),'full');
    assert.equal(effectiveMotion('reduced',os),'reduced');
    assert.equal(effectiveMotion('off',os),'off');
  }
  for(const junk of [null,undefined,'','FULL','<script>',42,{}])assert.equal(normalizeMotionPref(junk),'system');
  assert.equal(effectiveMotion('bogus',true),'reduced');
});

test('ticker uses only valid season records, sorted by win rate, labelled W–L with rounded points',()=>{
  const recs=[
    {id:'a',name:'Alpha',wins:10,losses:2,pointsFor:31.04,pointsAgainst:17.96},
    {id:'b',name:'Bravo',wins:11,losses:1,pointsFor:35,pointsAgainst:14},
    {id:'c',name:'Charlie',wins:10,losses:2,pointsFor:40,pointsAgainst:20},
    {id:'d',name:'Delta',wins:0,losses:0,pointsFor:0,pointsAgainst:0},
    {id:'e',name:'Echo',wins:'9',losses:3,pointsFor:20,pointsAgainst:20},
    {id:'f',name:'Foxtrot',wins:9,losses:3,pointsFor:NaN,pointsAgainst:20},
    null
  ];
  const items=tickerItems(recs);
  assert.deepEqual(items.map(i=>i.id),['b','c','a'],'invalid and zero-game rows are dropped; ties break on point differential');
  assert.equal(items[2].record,'10–2');
  assert.equal(items[2].pointsFor,31);
  assert.equal(items[2].pointsAgainst,18);
  assert.deepEqual(tickerItems(recs,{limit:1}).map(i=>i.id),['b']);
  assert.deepEqual(tickerItems('nope'),[]);
  assert.deepEqual(Object.keys(items[0]).sort(),['id','name','pointsAgainst','pointsFor','record'],'no invented fields such as scores or opponents');
});

test('ticker paging wraps and never returns an empty page for non-empty input',()=>{
  const items=Array.from({length:10},(_,i)=>({id:String(i)}));
  assert.deepEqual(tickerPage(items,0).items.map(i=>i.id),['0','1','2','3']);
  assert.equal(tickerPage(items,0).pages,3);
  assert.deepEqual(tickerPage(items,2).items.map(i=>i.id),['8','9']);
  assert.equal(tickerPage(items,3).page,0);
  assert.equal(tickerPage(items,-1).page,2);
  assert.equal(tickerPage([],5).pages,1);
});

test('cutoff label is UTC and rejects bad input',()=>{
  assert.equal(cutoffLabel('2026-11-21T21:00:00.000Z'),'Nov 21, 2026');
  assert.equal(cutoffLabel('2026-12-01T02:00:00Z'),'Dec 1, 2026','UTC, not local time');
  for(const bad of [null,'','not a date',undefined])assert.equal(cutoffLabel(bad),null);
});

test('every title tip rests on a passage still present verbatim in the model card',()=>{
  const card=read('docs/MODEL_CARD.md');
  assert.ok(TIPS.length>=5);
  for(const t of TIPS){
    assert.ok(card.includes(t.quote),`MODEL_CARD.md no longer contains: ${t.quote}`);
    assert.ok(t.text.length<=110,`tip fits two lines: ${t.text}`);
  }
  assert.equal(tipFor(0),TIPS[0]);
  assert.equal(tipFor(TIPS.length),TIPS[0]);
  assert.equal(tipFor(-1),TIPS[TIPS.length-1]);
  assert.equal(tipFor('x'),TIPS[0]);
});

test('load progress is clamped and integer',()=>{
  assert.equal(loadProgress(0,7),0);
  assert.equal(loadProgress(7,7),100);
  assert.equal(loadProgress(3,7),43);
  assert.equal(loadProgress(9,7),100);
  assert.equal(loadProgress(-1,7),0);
  assert.equal(loadProgress(1,0),0);
  assert.equal(loadProgress(NaN,7),0);
});

test('shell CSS: compositor-only motion, reduced/off honoured, ticker pausable, targets and forced colours',()=>{
  const css=read('src/design/layers/09-shell.css');
  const keyframes=[...css.matchAll(/@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^}]*\})*)[^{}]*\}/g)];
  assert.ok(keyframes.length>=8,'keyframes parsed');
  for(const [,name,body] of keyframes){
    const props=[...body.matchAll(/([a-z-]+)\s*:/g)].map(m=>m[1]);
    for(const p of props)assert.ok(['transform','opacity'].includes(p),`@keyframes ${name} animates ${p}; only transform and opacity are allowed`);
  }
  for(const m of css.matchAll(/transition:([^;}]+)/g))
    for(const part of m[1].split(','))assert.match(part.trim(),/^(transform|opacity|background-color|none)\b/,`transition on a layout property: ${part}`);
  assert.match(css,/html\[data-motion="off"\] \*[^{]*\{animation:none!important;transition:none!important\}/);
  assert.match(css,/html\[data-motion="reduced"\][^{]*\.ng-ticker-track\{animation:none\}/);
  assert.match(css,/\.ng-ticker\[data-paused="true"\] \.ng-ticker-track,\.ng-ticker-viewport:hover \.ng-ticker-track,\.ng-ticker-viewport:focus-within \.ng-ticker-track/);
  assert.match(css,/animation-play-state:paused/);
  for(const loop of ['ng-scan','ng-pulse'])
    for(const m of css.matchAll(new RegExp(`[^}]*animation:${loop}\\b`,'g')))
      assert.match(m[0],/html\[data-motion="full"\] \.ng-title\[data-attract="running"\]/,`${loop} runs only in full motion while not paused`);
  assert.match(css,/@media \(forced-colors:active\)/);
  assert.match(css,/\.ng-ghost\{[^}]*min-height:var\(--target-min\)/);
  assert.match(css,/\.ng-choice\{[^}]*min-height:var\(--target-min\)/);
  assert.doesNotMatch(css,/url\((?!'\.\.\/\.\.\/\.\.\/public\/assets\/)/,'only local assets');
  for(const ms of [...css.matchAll(/(\d+)ms/g)].map(m=>Number(m[1])))assert.ok(ms<300,`UI motion under 300 ms (found ${ms}ms)`);
});

test('shell display type uses only self-hosted Barlow faces (no synthesized italics)',()=>{
  const css=read('src/design/layers/09-shell.css'),fonts=read('src/design/fonts.css');
  const hosted=new Set([...fonts.matchAll(/font-family:'Barlow Condensed';font-style:(\w+);font-weight:(\d+)/g)].map(m=>`${m[1]} ${m[2]}`));
  const used=[...css.matchAll(/font:(italic )?(\d{3}) [^;}]*var\(--font-display\)/g)].map(m=>`${m[1]?'italic':'normal'} ${m[2]}`);
  assert.ok(used.length>=8,'display shorthands found');
  for(const face of used)assert.ok(hosted.has(face),`Barlow Condensed ${face} is used in 09-shell.css but not self-hosted`);
});

test('app wires the shell without inline handlers, string eval or unescaped hash text',()=>{
  const app=read('src/app.js');
  assert.match(app,/from '\.\/shell\.js'/);
  assert.match(app,/addEventListener\('popstate'/);
  assert.match(app,/history\.pushState\(/);
  assert.match(app,/startViewTransition/);
  assert.match(app,/localStorage\.setItem\(MOTION_STORAGE_KEY/);
  assert.match(app,/matchMedia\?\.\('\(prefers-reduced-motion: reduce\)'\)/);
  assert.doesNotMatch(app,/behavior:window\.matchMedia/,'scroll behaviour follows the Motion setting, not only the OS');
  assert.doesNotMatch(app,/\son[a-z]+="/,'no inline event handlers');
  assert.doesNotMatch(app,/\beval\(|new Function\(/);
  assert.doesNotMatch(app,/innerHTML\s*=[^;]*location\.hash/,'hash text is never written as HTML');
});
