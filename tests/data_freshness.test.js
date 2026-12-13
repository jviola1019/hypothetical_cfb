import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,writeFileSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {dataFreshness,inSeasonWindow,FRESHNESS_POLICY} from '../src/dataFreshness.js';

const script=fileURLToPath(new URL('../scripts/check_data_freshness.mjs',import.meta.url));
const DAY=86_400_000;
const NOW=new Date('2026-12-12T12:00:00Z');
const daysBefore=(d,n)=>new Date(d.getTime()-n*DAY).toISOString();
function runGuard(cutoff,extra=[]){
 const dir=mkdtempSync(join(tmpdir(),'freshness-'));
 const path=join(dir,'manifest.json');
 writeFileSync(path,JSON.stringify(cutoff===undefined?{}:{scoringSourceCutoffUtc:cutoff}));
 const env={...process.env};delete env.GITHUB_STEP_SUMMARY;
 return spawnSync(process.execPath,[script,'--manifest',path,'--now',NOW.toISOString(),...extra],{encoding:'utf8',env});
}

test('policy is 8 days inside an Aug 20 to Jan 25 season window',()=>{
 assert.equal(FRESHNESS_POLICY.maxAgeDays,8);
 assert.deepEqual({...FRESHNESS_POLICY.seasonWindow},{start:'08-20',end:'01-25'});
 assert.ok(Object.isFrozen(FRESHNESS_POLICY));
});
test('season window crosses New Year with inclusive UTC bounds',()=>{
 for(const iso of ['2026-08-20T00:00:00Z','2026-10-01T12:00:00Z','2026-12-31T23:59:59Z','2027-01-01T00:00:00Z','2027-01-25T23:59:59Z'])
  assert.equal(inSeasonWindow(new Date(iso)),true,iso);
 for(const iso of ['2026-08-19T23:59:59Z','2027-01-26T00:00:00Z','2026-05-01T00:00:00Z','2026-07-04T00:00:00Z'])
  assert.equal(inSeasonWindow(new Date(iso)),false,iso);
});
test('in season: 9 days old is stale, 8 days old is not',()=>{
 const nine=dataFreshness(daysBefore(NOW,9),NOW);
 assert.equal(nine.stale,true);assert.equal(nine.ageDays,9);assert.equal(nine.reason,'older-than-max-age-in-season');
 const eight=dataFreshness(daysBefore(NOW,8),NOW);
 assert.equal(eight.stale,false);assert.equal(eight.reason,'fresh-in-season');
 assert.equal(dataFreshness(new Date(NOW.getTime()-8*DAY-1000).toISOString(),NOW).stale,true,'just past 8 days is stale');
});
test('the real Nov 21 cutoff is stale on Dec 12 and labelled for the banner',()=>{
 const f=dataFreshness('2026-11-21T21:00:00.000Z',NOW);
 assert.equal(f.stale,true);
 assert.equal(f.cutoffLabel,'Nov 21');
 assert.equal(f.ageDays,20.6);
});
test('off season: old data is expected and never flagged',()=>{
 const july=new Date('2027-07-01T00:00:00Z');
 const f=dataFreshness('2027-01-12T03:00:00Z',july);
 assert.equal(f.inSeason,false);assert.equal(f.stale,false);assert.equal(f.reason,'off-season');
});
test('missing or malformed cutoff is stale in season and never invents a date',()=>{
 for(const bad of [undefined,null,'','yesterday','2026-13-45T00:00:00Z',42]){
  const f=dataFreshness(bad,NOW);
  assert.equal(f.stale,true,String(bad));assert.equal(f.cutoff,null);assert.equal(f.cutoffLabel,null);
 }
 assert.equal(dataFreshness(undefined,new Date('2026-06-01T00:00:00Z')).stale,false);
});
test('invalid policy or clock is rejected rather than silently passing',()=>{
 assert.throws(()=>dataFreshness(daysBefore(NOW,1),NOW,{maxAgeDays:0,seasonWindow:{start:'08-20',end:'01-25'}}),TypeError);
 assert.throws(()=>dataFreshness(daysBefore(NOW,1),NOW,{maxAgeDays:8,seasonWindow:{start:'8-20',end:'01-25'}}),TypeError);
 assert.throws(()=>dataFreshness(daysBefore(NOW,1),new Date('nope')),TypeError);
});
test('CI guard script fails on a 9-day-old manifest and passes on an 8-day-old one',()=>{
 const stale=runGuard(daysBefore(NOW,9));
 assert.equal(stale.status,1,stale.stdout+stale.stderr);
 assert.match(stale.stdout,/STALE/);
 assert.match(stale.stdout,/::error title=Stale published data::/);
 const fresh=runGuard(daysBefore(NOW,8));
 assert.equal(fresh.status,0,fresh.stdout+fresh.stderr);
 assert.match(fresh.stdout,/\nOK\n/);
});
test('CI guard script: missing cutoff fails, warn-only reports without failing',()=>{
 assert.equal(runGuard(undefined).status,1);
 const warn=runGuard(daysBefore(NOW,9),['--warn-only']);
 assert.equal(warn.status,0);
 assert.match(warn.stdout,/::warning title=Stale published data::/);
});
test('CI guard script writes a job summary when GitHub provides one',()=>{
 const dir=mkdtempSync(join(tmpdir(),'freshness-summary-'));
 const manifest=join(dir,'manifest.json'),summary=join(dir,'summary.md');
 writeFileSync(manifest,JSON.stringify({scoringSourceCutoffUtc:daysBefore(NOW,9)}));
 writeFileSync(summary,'');
 const r=spawnSync(process.execPath,[script,'--manifest',manifest,'--now',NOW.toISOString()],{encoding:'utf8',env:{...process.env,GITHUB_STEP_SUMMARY:summary}});
 assert.equal(r.status,1);
 assert.match(readFileSync(summary,'utf8'),/### Data freshness: ❌ stale/);
});
test('the browser banner hook is wired to the manifest loader and the module has no markup sinks',()=>{
 const app=readFileSync(new URL('../src/app.js',import.meta.url),'utf8');
 assert.match(app,/import \{loadManifestFreshness\} from '\.\/dataFreshness\.js';/);
 assert.match(app,/class="stale-data-banner" role="status"/);
 assert.match(app,/Refresh pending/);
 const mod=readFileSync(new URL('../src/dataFreshness.js',import.meta.url),'utf8');
 assert.doesNotMatch(mod,/innerHTML|eval\(|new Function/);
 assert.match(mod,/manifest\.json/);
});
