/** Phase 2 contract: one generated stylesheet, self-hosted open-licensed fonts,
 * no remote style or font hosts, budgets from docs/REDESIGN_BASELINE.md. */
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync,readdirSync,statSync} from 'node:fs';
import {gzipSync} from 'node:zlib';
import {SOURCES,build} from '../tools/build_css_bundle.mjs';

const root=new URL('../',import.meta.url);
const read=p=>readFileSync(new URL(p,root),'utf8');
const html=read('index.html');
const bundle=read('src/design/bundle.css');
const policy=html.match(/Content-Security-Policy" content="([^"]+)/)?.[1]||'';
const directive=name=>policy.split(';').map(s=>s.trim()).find(s=>s.startsWith(name+' '))||'';

test('committed bundle is byte-identical to a fresh build, and the full build keeps every source',()=>{
  assert.equal(bundle,build().css,'run npm run build:css');
  assert.match(bundle,/^\/\* GENERATED/);
  const full=build({pruned:false});
  assert.equal(full.removed.length,0);
  assert.equal(SOURCES[0],'tokens.css');assert.equal(SOURCES[1],'fonts.css');
  assert.deepEqual(SOURCES.slice(2),['01-base','02-stadium-edition','03-cartridge','04-heritage-dynasty','05-retro-06','06-console-era','07-team-uniform-stage','08-retro-authentic','09-shell','10-console-frame','11-game-screens'].map(n=>`layers/${n}.css`));
});

test('page loads exactly one stylesheet and nothing from a remote style or font host',()=>{
  const links=[...html.matchAll(/<link\b[^>]*rel="stylesheet"[^>]*>/g)].map(m=>m[0].match(/href="([^"]+)"/)[1]);
  assert.deepEqual(links,['./src/design/bundle.css']);
  for(const text of [html,bundle,...SOURCES.map(s=>read('src/design/'+s))]){
    assert.doesNotMatch(text,/fonts\.googleapis|fonts\.gstatic|@import/i);
    assert.doesNotMatch(text.replace(/<!--[\s\S]*?-->/g,''),/url\(\s*['"]?(https?:)?\/\//i);
  }
});

test('CSP allows styles and fonts from self only, and keeps the existing script rules',()=>{
  assert.equal(directive('font-src'),"font-src 'self'");
  assert.equal(directive('style-src'),"style-src 'self' 'unsafe-inline'");
  assert.doesNotMatch(policy,/https?:|\*|googleapis|gstatic/);
  for(const d of ["default-src 'self'","script-src 'self'","worker-src 'self'","object-src 'none'","connect-src 'self'","base-uri 'self'"])
    assert.ok(policy.includes(d),`missing ${d}`);
  assert.ok(!policy.includes("'unsafe-eval'"));
});

test('every url() in the bundle resolves to a committed file',()=>{
  const urls=[...bundle.matchAll(/url\(\s*(['"]?)([^'")]+)\1\s*\)/g)].map(m=>m[2]).filter(u=>!u.startsWith('data:')&&!u.startsWith('#'));
  assert.ok(urls.length>=7);
  for(const u of new Set(urls))assert.ok(existsSync(new URL(u,new URL('src/design/',root))),`missing ${u}`);
});

// Requested only by <option> text in an open desktop dropdown; not part of first load.
const LAZY_FONTS=new Set(['barlow-condensed-400.woff2']);

test('self-hosted fonts are woff2, OFL-licensed, first-load faces within the 120 KB budget, and match the @font-face list',()=>{
  const dir=new URL('public/fonts/',root);
  const woff=readdirSync(dir).filter(f=>f.endsWith('.woff2')).sort();
  const declared=[...read('src/design/fonts.css').matchAll(/public\/fonts\/([^')]+\.woff2)/g)].map(m=>m[1]).sort();
  assert.deepEqual(declared,woff,'every shipped font is declared and every declared font is shipped');
  let firstLoad=0;
  for(const f of woff){const b=readFileSync(new URL(f,dir));assert.equal(b.subarray(0,4).toString('latin1'),'wOF2',f);if(!LAZY_FONTS.has(f))firstLoad+=statSync(new URL(f,dir)).size;}
  assert.ok(firstLoad<=120*1024,`first-load fonts ${firstLoad} bytes > 120 KB`);
  for(const f of LAZY_FONTS)assert.ok(woff.includes(f),f);
  for(const lic of ['OFL-BarlowCondensed.txt','OFL-RobotoCondensed.txt']){
    const t=readFileSync(new URL(lic,dir),'utf8');
    assert.match(t,/SIL OPEN FONT LICENSE Version 1\.1/);
    assert.doesNotMatch(t.split(/SIL OPEN FONT LICENSE/)[0],/Reserved Font Name/i,'copyright header declares no Reserved Font Name');
  }
  const faces=[...read('src/design/fonts.css').matchAll(/@font-face\{([^}]+)\}/g)].map(m=>m[1]);
  assert.equal(faces.length,8);
  for(const f of faces)assert.match(f,/font-display:swap/);
  assert.match(read('public/fonts/README.md'),/pyftsubset/);
  assert.match(read('docs/DATA_PROVENANCE.md'),/## Art and motion assets[\s\S]*Barlow Condensed[\s\S]*Roboto Condensed/);
});

test('first-load CSS meets the Phase 2 budget (<= 45 KB gzip)',()=>{
  const gz=gzipSync(Buffer.from(bundle),{level:6}).length;
  assert.ok(gz<=45*1024,`bundle ${gz} bytes gzip`);
});

test('design tokens are defined once, on :root, before every layer',()=>{
  const t=read('src/design/tokens.css');
  for(const name of ['--ink-900','--steel-800','--chrome-100','--signal-red-600','--amber-400','--target-min','--font-display','--font-ui','--dur-base','--ease-snap'])
    assert.match(t,new RegExp(`${name}:`),name);
  assert.ok(bundle.indexOf('--ink-900:')<bundle.indexOf('.topbar'),'tokens precede layers');
});
