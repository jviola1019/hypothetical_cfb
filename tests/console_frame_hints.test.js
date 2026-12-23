import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const app=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const body=(from,to)=>{const i=app.indexOf(from);assert.ok(i>=0,from);const j=app.indexOf(to,i+from.length);assert.ok(j>i,to);return app.slice(i,j);};
const keydown=body("document.addEventListener('keydown'","root.addEventListener('focusin'");
const menuBranch=body("if(state.screen==='menu'){",'const item=');
const sets=Object.fromEntries([...app.matchAll(/^const ([A-Z]+_HINTS)=(\[\[.*\]\]);$/gm)].map(m=>[m[1],Function(`return ${m[2]}`)()]));

/* What each on-screen key must be backed by. Tab, Enter and Space are native on links, buttons and radios. */
const NATIVE=new Set(['Tab','Enter','Space']);

test('every hint row is a named constant and every caller uses one',()=>{
 assert.deepEqual(Object.keys(sets).sort(),['CONTENT_HINTS','FRAME_HINTS','MENU_HINTS','SETTINGS_HINTS']);
 assert.doesNotMatch(app,/(keyHints|frameFoot)\(\[/,'no inline hint rows');
 for(const [name,rows] of Object.entries(sets))for(const [key,label] of rows){
  assert.ok(label,name);
  assert.doesNotMatch(key,/^[ABXY]$/,`${name} names a gamepad button`);
 }
});

test('every hinted key has a real binding on its own screens',()=>{
 const bound={
  MENU_HINTS:{Esc:/e\.key==='Escape'/.test(menuBranch),'↑↓':/slab&&\['ArrowDown','ArrowUp'/.test(menuBranch)},
  SETTINGS_HINTS:{Esc:/state\.screen==='settings'[^\n]*e\.key==='Escape'/.test(keydown)},
  FRAME_HINTS:{Esc:/state\.screen==='season'[^\n]*e\.key==='Escape'/.test(keydown)},
  CONTENT_HINTS:{
   Esc:/isContentScreen\(state\.screen\)[^\n]*\n\s*if\(e\.key==='Escape'\)/.test(keydown),
   Q:/k==='q'/.test(keydown),E:/k==='e'/.test(keydown),
   '↑↓':/closest\('\.nc-list \.nc-item'\)/.test(keydown)&&/item&&\['ArrowDown','ArrowUp'/.test(keydown)}
 };
 for(const [name,rows] of Object.entries(sets))for(const [key] of rows)
  assert.ok(NATIVE.has(key)||bound[name]?.[key],`${name}: "${key}" has no handler`);
});

test('all three content rails hold the titled arrow-key list the hint promises',()=>{
 assert.match(body('function consoleMenu(tab){','\n}'),/sideList\(\{title:/);
 for(const kind of ['playoff','research'])assert.ok(app.includes(`<aside class="era-left-rail nc-side">\${consoleMenu('${kind}')}`),kind);
 assert.match(app,/<aside class="era-left-rail nc-side">\$\{sideList\(\{title:'Team select'/);
});
