#!/usr/bin/env node
/** CI stale-data guard. Fails when the published scoring cutoff in
 * public/data/manifest.json is older than the policy allows during the season.
 *
 *   node scripts/check_data_freshness.mjs [--manifest path] [--now ISO] [--warn-only]
 *
 * --now exists for tests only. --warn-only reports but exits 0 (used on PRs so an
 * upstream refresh outage does not block unrelated reviews).
 */
import {readFileSync,appendFileSync} from 'node:fs';
import {dataFreshness,FRESHNESS_POLICY} from '../src/dataFreshness.js';

const args=process.argv.slice(2);
const opt=name=>{const i=args.indexOf(name);return i>=0?args[i+1]:undefined;};
const manifestPath=opt('--manifest')||new URL('../public/data/manifest.json',import.meta.url);
const nowArg=opt('--now');
const warnOnly=args.includes('--warn-only');
const now=nowArg?new Date(nowArg):new Date();
if(!Number.isFinite(now.getTime())){console.error('Invalid --now value');process.exit(2);}

let manifest;
try{manifest=JSON.parse(readFileSync(manifestPath,'utf8'));}
catch(error){console.error(`Cannot read manifest: ${error.message}`);process.exit(2);}

const f=dataFreshness(manifest.scoringSourceCutoffUtc,now);
const {start,end}=FRESHNESS_POLICY.seasonWindow;
const line=f.cutoff
 ?`Published scores through ${f.cutoff} (${f.ageDays} days old at ${now.toISOString()}).`
 :`Published manifest has no valid scoringSourceCutoffUtc.`;
const policy=`Policy: at most ${FRESHNESS_POLICY.maxAgeDays} days old between ${start} and ${end} (UTC). In season now: ${f.inSeason?'yes':'no'}.`;
const verdict=f.stale?'STALE: the weekly refresh has not published new scores. Check the "Refresh FBS 2023–26" workflow.':'OK';

console.log(line);console.log(policy);console.log(verdict);
if(process.env.GITHUB_STEP_SUMMARY){
 appendFileSync(process.env.GITHUB_STEP_SUMMARY,[
  `### Data freshness: ${f.stale?'❌ stale':'✅ ok'}`,'',`- ${line}`,`- ${policy}`,`- Verdict: ${verdict}`,
  warnOnly&&f.stale?'- Reported as a warning only (pull request run).':'',''
 ].join('\n')+'\n');
}
if(f.stale){
 // GitHub annotation so the warning is visible on the run page.
 console.log(`::${warnOnly?'warning':'error'} title=Stale published data::${line} ${verdict}`);
 if(!warnOnly)process.exit(1);
}
