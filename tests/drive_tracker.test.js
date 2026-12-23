import test from 'node:test';
import assert from 'node:assert/strict';
import {DEFAULT_CONFIG,simulateGame} from '../src/engine.js';
import {driveSteps,driveTracker} from '../src/driveTracker.js';

const TRIPLE_OT=3; // DEFAULT_CONFIG seed whose game reaches the two-point shootout

test('one step per generated drive, ending on the real final score',()=>{
 for(const seed of [...Array(200).keys(),TRIPLE_OT]){
  const g=simulateGame(DEFAULT_CONFIG,seed),steps=driveSteps(g);
  assert.equal(steps.length,g.drives.length);
  assert.deepEqual([steps.at(-1).scoreA,steps.at(-1).scoreB],g.final);
  let a=0,b=0;
  steps.forEach((s,i)=>{
   const d=g.drives[i];
   assert.equal(s.n,i+1);assert.equal(s.team,d.offense);assert.equal(s.side,d.offense===g.config.a?'a':'b');
   assert.ok(s.scoreA>=a&&s.scoreB>=b,'scores never fall');
   assert.equal(s.scoreA-a+s.scoreB-b,s.points,'only this drive changes the score');
   a=s.scoreA;b=s.scoreB;
  });
 }
});
test('team A drives right and team B drives left, inside the field, and a touchdown reaches the goal line',()=>{
 for(let seed=0;seed<200;seed++){
  for(const s of driveSteps(simulateGame(DEFAULT_CONFIG,seed))){
   assert.ok(s.from>=0&&s.from<=100&&s.to>=0&&s.to<=100);
   assert.ok(s.side==='a'?s.to>=s.from:s.to<=s.from,'the ball moves toward the goal the offense attacks');
   if(s.outcome==='TD')assert.equal(s.to,s.side==='a'?100:0);
  }
 }
});
test('periods come from the drive log, including the overtime shootout',()=>{
 const g=simulateGame(DEFAULT_CONFIG,TRIPLE_OT),steps=driveSteps(g);
 assert.ok(g.ot>=3);
 assert.equal(steps[0].period,'Q1');assert.equal(steps.at(-1).period,'OT'+g.ot);
 assert.ok(steps.some(s=>s.outcome==='2PT GOOD'));
});
test('the tracker shows one drive in words, with working ends and a pause label',()=>{
 const g=simulateGame(DEFAULT_CONFIG,5),names={a:'Ole Miss',b:'Georgia',shortA:'MISS',shortB:'UGA'};
 const first=driveTracker(g,{step:0,playing:false,names}),last=driveTracker(g,{step:999,playing:true,names});
 assert.match(first,/Drive 1 of \d+/);assert.match(first,/Ole Miss/);assert.match(first,/own 24/);
 assert.match(first,/Interception/);
 assert.match(first,/data-action="drive-prev"[^>]*disabled/);
 assert.match(last,/data-action="drive-next"[^>]*disabled/);
 assert.match(last,new RegExp(`Drive ${g.drives.length} of ${g.drives.length}`));
 assert.match(first,/>Play drives</);assert.match(last,/>Pause drives</);
 assert.match(first,/generated/i);
 assert.equal(driveTracker(null,{step:0,playing:false,names}),'');
});
test('names are escaped',()=>{
 const g=simulateGame(DEFAULT_CONFIG,5),x='<img src=x>';
 assert.doesNotMatch(driveTracker(g,{step:0,playing:false,names:{a:x,b:x,shortA:x,shortB:x}}),/<img/);
});
