import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {installResearchSnapshot,evaluatedMatchup} from '../src/research.js';
import {installSeasonSnapshot} from '../src/observed.js';
import {DEFAULT_CONFIG,simulateGame,simulateBatch,gameplayBalanceFor,teamProfile} from '../src/engine.js';
import {auditGeneratedGame} from '../src/gameAudit.js';
import {FBS_TEAMS} from '../src/catalog.js';
import {committeeRank} from '../src/committee2026.js';
const read=p=>JSON.parse(readFileSync(new URL('../public/data/'+p,import.meta.url),'utf8'));
const pinned=p=>JSON.parse(readFileSync(new URL('./fixtures/'+p,import.meta.url),'utf8'));
// The first four tests name specific real-world 2026 matchups (Oklahoma > Tulsa,
// ECU Elo-better than Clemson). Those facts belong to one dated snapshot, so the
// exact assertions run against the frozen 7ae82b3 fixture. The live-data
// property tests at the bottom check the same rules on whatever the weekly
// refresh publishes, without hard-coding who is strong this week.
const installPinned=()=>{installResearchSnapshot(pinned('research-2026@7ae82b3.json'));installSeasonSnapshot(pinned('season-2026@7ae82b3.json'));};
const installLive=()=>{installResearchSnapshot(read('research-2026.json'));installSeasonSnapshot(read('season-2026.json'));};
installPinned();
const profiles=(a,b)=>[teamProfile(a),teamProfile(b)];
test('opponent-adjusted 2026 gameplay reverses Tulsa-Oklahoma raw-schedule-strength misranking [pinned 7ae82b3 snapshot]',()=>{
 const b=gameplayBalanceFor({...DEFAULT_CONFIG,a:'oklahoma',b:'tulsa',venue:'neutral'},profiles('oklahoma','tulsa'));
 assert.ok(b&&b.a>b.b,'A better Elo team needs higher game intensity on a neutral field');
 assert.ok(b.eloReference>.5);
 assert.equal(b.classification,'opponent-adjusted-elo-guided-synthetic-play-not-forecast');
});
test('2026 current home advantage responds in both directions and is not a universal Power-4 bonus [pinned 7ae82b3 snapshot]',()=>{
 const a='oklahoma',b='tulsa';
 const n=gameplayBalanceFor({...DEFAULT_CONFIG,a,b,venue:'neutral'},profiles(a,b));
 const home=gameplayBalanceFor({...DEFAULT_CONFIG,a,b,venue:'a'},profiles(a,b));
 const away=gameplayBalanceFor({...DEFAULT_CONFIG,a,b,venue:'b'},profiles(a,b));
 assert.ok(home.a/home.b>n.a/n.b);
 assert.ok(n.a/n.b>away.a/away.b);
 const strongG5=gameplayBalanceFor({...DEFAULT_CONFIG,a:'clemson',b:'east-carolina'},profiles('clemson','east-carolina'));
 assert.ok(strongG5.a< strongG5.b,'Do not blindly boost P4 Clemson over Elo-better ECU');
});
test('a new gameplay ratio cannot leak into time-split historical score evaluation [pinned 7ae82b3 snapshot]',()=>{
 const c={...DEFAULT_CONFIG,a:'georgia',b:'kent-state',pregameScoring:{a:31,b:17,base:27,volatility:.15,marginVolatility:0}};
 assert.equal(gameplayBalanceFor(c,profiles(c.a,c.b)),null);
 assert.equal(gameplayBalanceFor({...DEFAULT_CONFIG,seasonA:2025,seasonB:2025},profiles('georgia','kent-state')),null);
 const g=simulateGame(c);
 assert.equal(g.scoringMode,'research-conditioned-drive-intensity-not-player-calibration');
 assert.equal(g.gameplayEvidence,null);
});
test('new opponent-adjusted play still yields a deterministic fully reconciled game [pinned 7ae82b3 snapshot]',()=>{
 const config={...DEFAULT_CONFIG,a:'ohio-state',b:'akron',venue:'a'};
 const a=simulateGame(config,4512),b=simulateGame(config,4512);
 assert.deepEqual(a.final,b.final);
 assert.equal(a.scoringMode,'elo-guided-2026-synthetic-not-calibrated');
 assert.ok(a.gameplayEvidence?.asOf);
 assert.equal(auditGeneratedGame(a),true);
 assert.ok(a.teams.every(t=>t.passYards>=0&&t.rushYards>=0));
});

// ---- Live published data: data-relative properties (no hard-coded standings) ----
// gameplayBalanceFor mixes .18*log(offense/defense ratio) with .82*(Elo gap/200).
// The ratio term is bounded by the [.5,1.65] profile clamp, so an Elo edge larger
// than this epsilon can never be outweighed by profile style alone.
const PROFILE_MAX=1.65,PROFILE_MIN=.5;
const ELO_EPSILON=400*.18*Math.log(PROFILE_MAX/PROFILE_MIN)/(2*.82); // about 52.4 Elo points
const atClamp=x=>x<=PROFILE_MIN||x>=PROFILE_MAX;
function livePairs(){
 const ids=FBS_TEAMS.map(t=>t.id),out=[];
 for(let i=0;i<ids.length;i++)for(let j=i+1;j<ids.length;j++)out.push([ids[i],ids[j]]);
 return out;
}
test('live data: the Elo-better side by more than epsilon never gets the weaker gameplay intensity (no blanket P4 boost)',()=>{
 installLive();
 let checked=0,strict=0;
 for(const [a,b] of livePairs()){
  const c={...DEFAULT_CONFIG,a,b,venue:'neutral'};
  const bal=gameplayBalanceFor(c,profiles(a,b));
  if(!bal)continue;
  checked++;
  const gap=bal.effectiveEloGap;
  if(Math.abs(gap)<=ELO_EPSILON)continue;
  const [fav,dog]=gap>0?[bal.a,bal.b]:[bal.b,bal.a];
  assert.ok(fav>=dog,`${a} vs ${b}: Elo-better side (gap ${gap.toFixed(1)}) must not be the gameplay underdog`);
  if(!(atClamp(fav)&&atClamp(dog))){assert.ok(fav>dog,`${a} vs ${b}: unclamped Elo-better side must be strictly favoured`);strict++;}
 }
 assert.ok(checked>=FBS_TEAMS.length*(FBS_TEAMS.length-1)/2*.9,`live research snapshot must rate nearly every FBS pair (${checked})`);
 assert.ok(strict>1000,'property is exercised on a meaningful number of live pairs');
});
test('live data: the gameplay correction is separate from the Elo reference and only the committee guard edits the gap',()=>{
 installLive();
 for(const [a,b] of livePairs()){
  const c={...DEFAULT_CONFIG,a,b,venue:'neutral'};
  const e=evaluatedMatchup(a,b,'neutral');
  const bal=gameplayBalanceFor(c,profiles(a,b));
  if(!bal)continue;
  assert.equal(bal.eloReference,e.pA,`${a} vs ${b}: Elo reference must be the research estimate`);
  assert.equal(bal.eloGap,e.ratingA-e.ratingB);
  const ra=committeeRank(a),rb=committeeRank(b);
  const guarded=(ra!==null&&ra<=3&&rb===null)||(rb!==null&&rb<=3&&ra===null);
  if(!guarded)assert.equal(bal.effectiveEloGap,bal.eloGap,`${a} vs ${b}: no committee guard, so no gap edit`);
  else assert.ok(Math.abs(bal.effectiveEloGap)>=200&&Math.sign(bal.effectiveEloGap)===(ra!==null&&ra<=3?1:-1),`${a} vs ${b}: guard only widens toward the committee top-three team`);
  assert.equal(bal.committeeContextGuard,bal.effectiveEloGap!==bal.eloGap);
  assert.match(bal.classification,bal.committeeContextGuard?/committee-context-guarded/:/opponent-adjusted-elo-guided-synthetic-play-not-forecast/);
 }
});
test('live data: home advantage moves gameplay intensity in both directions for every rated pair',()=>{
 installLive();
 let strict=0;
 for(const [a,b] of livePairs()){
  const p=profiles(a,b);
  const n=gameplayBalanceFor({...DEFAULT_CONFIG,a,b,venue:'neutral'},p);
  const home=gameplayBalanceFor({...DEFAULT_CONFIG,a,b,venue:'a'},p);
  const away=gameplayBalanceFor({...DEFAULT_CONFIG,a,b,venue:'b'},p);
  if(!n||!home||!away)continue;
  assert.ok(home.a/home.b>=n.a/n.b&&n.a/n.b>=away.a/away.b,`${a} vs ${b}: venue must not reverse direction`);
  const unclamped=[n,home,away].every(x=>!atClamp(x.a)&&!atClamp(x.b))&&Math.abs(n.effectiveEloGap)+55<380;
  if(unclamped){assert.ok(home.a/home.b>n.a/n.b&&n.a/n.b>away.a/away.b,`${a} vs ${b}: unclamped venue effect must be strict`);strict++;}
 }
 assert.ok(strict>1000);
});
test('live data: a seeded opponent-adjusted game is still deterministic and fully reconciled',()=>{
 installLive();
 const config={...DEFAULT_CONFIG,a:'ohio-state',b:'akron',venue:'a'};
 const a=simulateGame(config,4512),b=simulateGame(config,4512);
 assert.deepEqual(a.final,b.final);
 assert.equal(a.scoringMode,'elo-guided-2026-synthetic-not-calibrated');
 assert.ok(a.gameplayEvidence?.asOf);
 assert.equal(auditGeneratedGame(a),true);
});
