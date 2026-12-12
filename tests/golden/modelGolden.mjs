/** Model golden harness: seeded engine and tournament outputs that UI phases of
 * the redesign must leave byte-identical. Used by tests/model_golden.test.js and
 * scripts/generate_model_golden.mjs (which writes the fixture once, on a baseline).
 *
 * Two contexts, computed in this order in one process:
 *  - code-only: no data snapshots installed (neutral fallbacks), pure code.
 *  - pinned-7ae82b3: the frozen research and season snapshots from tests/fixtures.
 * Live public/data is deliberately NOT an input, so the weekly refresh never
 * changes these outputs; only a code change can.
 */
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync,statSync} from 'node:fs';
import {join,relative} from 'node:path';
import {fileURLToPath} from 'node:url';
import {DEFAULT_CONFIG,simulateGame,simulateBatch} from '../../src/engine.js';
import {FORMATS,createTournament,defaultParticipants,simulateTournament} from '../../src/tournament.js';
import {installResearchSnapshot} from '../../src/research.js';
import {installSeasonSnapshot} from '../../src/observed.js';

export const PINNED_SHA='7ae82b3';
const ROOT=fileURLToPath(new URL('../../',import.meta.url));
const sha256=x=>createHash('sha256').update(typeof x==='string'?x:JSON.stringify(x)).digest('hex');

// 24 fixed matchups: P4/G5/FCS mixes, all venues, both seasons, pace/shift variants.
export const MATCHUPS=[
 ['ole-miss','georgia','neutral'],['ohio','georgia','neutral'],['clemson','east-carolina','neutral'],
 ['oklahoma','tulsa','a'],['ohio-state','akron','a'],['alabama','auburn','b'],
 ['texas','oregon','neutral'],['boise-state','notre-dame','a'],['army','navy','neutral'],
 ['michigan','ohio-state','b'],['lsu','texas-am','a'],['usc','ucla','neutral'],
 ['miami','florida-state','b'],['byu','utah','a'],['tulane','memphis','neutral'],
 ['georgia','kent-state','a'],['penn-state','rutgers','b'],['washington','oregon-state','neutral'],
 ['james-madison','liberty','a'],['indiana','purdue','neutral'],
].map(([a,b,venue],i)=>({...DEFAULT_CONFIG,a,b,venue,seed:20260000+i*7919}))
 .concat([
  {...DEFAULT_CONFIG,a:'alabama',b:'georgia',seasonA:2025,seasonB:2025,venue:'neutral',seed:2025001},
  {...DEFAULT_CONFIG,a:'texas',b:'oklahoma',seasonA:2025,seasonB:2026,venue:'neutral',seed:2025002},
  {...DEFAULT_CONFIG,a:'oregon',b:'washington',venue:'a',pace:1.2,shift:.3,seed:2026901},
  {...DEFAULT_CONFIG,a:'georgia',b:'kent-state',pregameScoring:{a:31,b:17,base:27,volatility:.15,marginVolatility:0},seed:4512},
 ]);
const BATCH_N=120;

function gameEntry(config){
 const g=simulateGame(config,config.seed);
 const again=simulateGame(config,config.seed);
 if(sha256(g)!==sha256(again))throw new Error(`simulateGame is not deterministic for ${config.a}-${config.b}`);
 const b=simulateBatch(config,BATCH_N,config.seed);
 return {a:config.a,b:config.b,venue:config.venue,seed:config.seed,
  final:g.final,scoringMode:g.scoringMode,gameSha256:sha256(g),
  batch:{n:BATCH_N,pA:b.pA,sha256:sha256(b)}};
}
function tournamentEntry(format,seed){
 const t=createTournament(format.id,defaultParticipants(format.id),seed);
 const done=simulateTournament(t,{seasonA:2026,seasonB:2026});
 const games=done.rounds.flatMap(r=>r.matches.filter(m=>m.game)).length;
 return {format:format.id,size:format.size,seed,participants:t.participants.length,games,
  champion:done.champion,roundsSha256:sha256(done.rounds)};
}
function context(){
 return {games:MATCHUPS.map(gameEntry),
  tournaments:FORMATS.map((f,i)=>tournamentEntry(f,55100+i))};
}
const fixture=name=>JSON.parse(readFileSync(new URL('../fixtures/'+name,import.meta.url),'utf8'));

/** SHA-256 of every published JSON artifact (recorded for the UI-PR data gate). */
export function publicDataHashes(){
 const base=join(ROOT,'public/data'),out={};
 const walk=dir=>{for(const name of readdirSync(dir).sort()){const p=join(dir,name);
  if(statSync(p).isDirectory())walk(p);else if(name.endsWith('.json'))out[relative(base,p)]=sha256(readFileSync(p,'utf8'));}};
 walk(base);
 return out;
}

/** Must be called once per fresh process: contexts install global snapshots. */
export function computeGolden(){
 const codeOnly=context();
 installResearchSnapshot(fixture(`research-2026@${PINNED_SHA}.json`));
 installSeasonSnapshot(fixture(`season-2026@${PINNED_SHA}.json`));
 const pinned=context();
 return {schemaVersion:1,baselineSha:PINNED_SHA,node:process.versions.node,
  contexts:{'code-only':codeOnly,[`pinned-${PINNED_SHA}`]:pinned}};
}
