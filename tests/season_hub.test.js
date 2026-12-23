import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const app=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
const between=(from,to)=>{const a=app.indexOf(from),b=app.indexOf(to,a+1);assert.ok(a>=0&&b>a,`${from} … ${to}`);return app.slice(a,b);};
const hub=()=>between('/* ---------- Season hub','function render(){');

test('Season hub says what the published data cannot show, and draws no invented trend',()=>{
 const h=hub();
 assert.match(h,/not a game-by-game schedule/,'season file has per-team aggregates only');
 assert.match(h,/no rating history/,'research file has the current Elo only');
 assert.doesNotMatch(h,/<polyline|<path[^>]*\bd="M[^"]*L/,'no trend line without history');
});

test('Trophy room shows awards only from the current completed bracket',()=>{
 assert.match(hub(),/t\?\.champion&&r\?\.complete&&r\.awards&&r\.champion===t\.champion/);
 assert.match(hub(),/awardsShowcase\(r\.awards\)/,'the same award cards as Postseason, from state.report');
});

test('one evidenceGrade, shared by the personnel desk and the hub',()=>{
 assert.equal((app.match(/function evidenceGrade\(/g)||[]).length,1);
 const desk=between('function personnelDesk(','function ');
 assert.match(desk,/grade=evidenceGrade\(p\)/);
 assert.doesNotMatch(desk,/p\.roleVerified\?'SOURCE-REFERENCED'/,'grading is not duplicated inline');
 assert.match(hub(),/evidenceGrade\(/);
});

test('five hub panes, each with an action',()=>{
 const h=hub();
 assert.match(h,/HUB_PANES=\[\['overview','Overview'\],\['record','Record'\],\['dates','Data dates'\],\['roster','Roster evidence'\],\['trophy','Trophy room'\]\]/);
 assert.match(app,/a\.startsWith\('hub-pane-'\)/);
 assert.match(app,/a==='hub-play'/);
});
