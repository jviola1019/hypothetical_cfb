import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
const LAYER='src/design/layers/10-console-frame.css';
const css=()=>read(LAYER);
const strip=s=>s.replace(/\/\*[\s\S]*?\*\//g,'');

test('reference palette tokens exist with the sampled values',()=>{
 const tokens=read('src/design/tokens.css');
 for(const [k,v] of Object.entries({'--navy-950':'#07122E','--navy-900':'#0B1C47','--navy-800':'#11295F','--navy-700':'#1B3B80','--blue-500':'#2F5DB0','--cyan-400':'#4CCBF2','--orange-500':'#F0661F','--orange-600':'#D2500E','--cream-200':'#EFE3C4'}))
  assert.match(tokens,new RegExp(`${k}:${v};`,'i'),k);
});

test('frame layer motion is compositor-only, short, and stops for Off',()=>{
 const c=strip(css());
 const keyframes=[...c.matchAll(/@keyframes\s+([\w-]+)\s*\{((?:[^{}]*\{[^}]*\})*)[^{}]*\}/g)];
 for(const [,name,body] of keyframes)
  for(const p of [...body.matchAll(/([a-z-]+)\s*:/g)].map(m=>m[1]))assert.ok(['transform','opacity'].includes(p),`@keyframes ${name} animates ${p}`);
 for(const m of c.matchAll(/transition:([^;}]+)/g))
  for(const part of m[1].split(','))assert.match(part.trim(),/^(transform|opacity|none)\b/,`transition on ${part}`);
 for(const ms of [...c.matchAll(/(\d+)ms/g)].map(m=>Number(m[1])))assert.ok(ms<300,`${ms}ms`);
 assert.match(c,/html\[data-motion="reduced"\][^{]*\.nc-item-cursor[^{]*\{[^}]*animation:none/);
});

test('frame layer uses tokens for colour, local assets only, hosted faces only',()=>{
 const c=strip(css());
 const bare=[...c.matchAll(/#[0-9a-fA-F]{3,8}\b/g)].map(m=>m[0].toLowerCase()).filter(h=>!['#000','#fff','#000000','#ffffff'].includes(h));
 assert.deepEqual(bare,[],'hex colours must come from tokens');
 assert.doesNotMatch(c,/url\((?!'\.\.\/\.\.\/\.\.\/public\/assets\/)/,'only local assets');
 const fonts=read('src/design/fonts.css');
 const hosted=new Set([...fonts.matchAll(/font-family:'Barlow Condensed';font-style:(\w+);font-weight:(\d+)/g)].map(m=>`${m[1]} ${m[2]}`));
 const used=[...c.matchAll(/font:(italic )?(\d{3}) [^;}]*var\(--font-display\)/g)].map(m=>`${m[1]?'italic':'normal'} ${m[2]}`);
 assert.ok(used.length>=6,'display shorthands found');
 for(const face of used)assert.ok(hosted.has(face),`Barlow Condensed ${face} not self-hosted`);
 for(const m of c.matchAll(/font-family:([^;}]+)/g))assert.match(m[1].trim(),/^var\(--font-(display|ui)\)$/,m[1]);
});

test('selected slab and active mode tab are the reference orange; targets are 44 px; forced colours handled',()=>{
 const c=strip(css());
 assert.match(c,/\.nc-item\.is-current::before[^{]*\{[^}]*var\(--orange-500\)/);
 assert.match(c,/\.ng-slab\[tabindex="0"\]::before[^{]*\{[^}]*var\(--orange-500\)/);
 assert.match(c,/\.nc-modes \.nav-item\.active[^{]*\{[^}]*linear-gradient\([^)]*var\(--orange-500\)/);
 for(const sel of ['\\.nc-item','\\.nc-mode-key','\\.nc-modes \\.nav-item','\\.nc-shortcut'])
  assert.match(c,new RegExp(`(^|[},])${sel}\\{[^}]*min-height:var\\(--target-min\\)`,"m"),sel);
 assert.match(c,/@media \(forced-colors:active\)/);
 assert.match(c,/\.nc-side\{[^}]*clip-path:polygon/,'diagonal side panel');
 assert.match(c,/\.nc-plate\{[^}]*skewX\(/,'slanted name plates');
});
