import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {FORMATS} from '../src/tournament.js';
import {computeGolden,MATCHUPS,PINNED_SHA} from './golden/modelGolden.mjs';

// Model-integrity gate for the redesign (UI phases 2+): seeded engine and
// tournament outputs must stay byte-identical. Inputs are code plus the frozen
// 7ae82b3 research/season snapshots, never live public/data, so the weekly data
// refresh cannot break this test and only an engine/tournament change can.
// Do not regenerate the fixture to make this pass; a diff here is a model change.
const golden=JSON.parse(readFileSync(new URL(`./fixtures/model-golden-${PINNED_SHA}.json`,import.meta.url),'utf8'));
const now=computeGolden();
const sha=p=>createHash('sha256').update(readFileSync(new URL(p,import.meta.url),'utf8')).digest('hex');

test('golden fixture covers at least 20 matchups, every venue and every bracket format in both contexts',()=>{
 assert.equal(golden.schemaVersion,1);
 assert.equal(golden.baselineSha,PINNED_SHA);
 assert.deepEqual(Object.keys(golden.contexts),['code-only',`pinned-${PINNED_SHA}`]);
 for(const ctx of Object.values(golden.contexts)){
  assert.ok(ctx.games.length>=20&&ctx.games.length===MATCHUPS.length);
  assert.deepEqual(new Set(ctx.games.map(g=>g.venue)),new Set(['neutral','a','b']));
  assert.deepEqual(ctx.tournaments.map(t=>t.format),FORMATS.map(f=>f.id));
  for(const t of ctx.tournaments)assert.equal(t.games,t.participants-1,`${t.format}: a bracket plays N-1 games`);
  assert.ok(ctx.tournaments.some(t=>t.size===138&&t.participants===138));
 }
});
test('pinned context really is the 7ae82b3 published research and season data',()=>{
 assert.equal(sha(`./fixtures/research-2026@${PINNED_SHA}.json`),golden.publicDataSha256['research-2026.json']);
 assert.equal(sha(`./fixtures/season-2026@${PINNED_SHA}.json`),golden.publicDataSha256['season-2026.json']);
});
for(const name of Object.keys(golden.contexts)){
 test(`${name}: every seeded game and batch is byte-identical to the golden`,()=>{
  const want=golden.contexts[name].games,got=now.contexts[name].games;
  assert.equal(got.length,want.length);
  want.forEach((w,i)=>assert.deepEqual(got[i],w,`${name} game ${w.a}-${w.b} (${w.venue}, seed ${w.seed}) changed`));
 });
 test(`${name}: every tournament format reaches the identical bracket and champion`,()=>{
  const want=golden.contexts[name].tournaments,got=now.contexts[name].tournaments;
  assert.equal(got.length,want.length);
  want.forEach((w,i)=>assert.deepEqual(got[i],w,`${name} ${w.format} changed`));
 });
}
