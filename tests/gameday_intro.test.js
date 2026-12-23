import test from 'node:test';
import assert from 'node:assert/strict';
import {INTRO,introMode,introCard} from '../src/gamedayIntro.js';

const team=(name,extra={})=>({name,style:'--uniform-jersey:#112233',chance:'35.7%',score:24,...extra});
test('the intro has three beats and is over within four seconds',()=>{
 assert.equal(INTRO.beats.length,3);
 assert.ok(INTRO.totalMs<=4000);
 assert.equal(INTRO.beats[0],0);
 for(let i=1;i<3;i++)assert.ok(INTRO.beats[i]>INTRO.beats[i-1]&&INTRO.beats[i]<INTRO.totalMs);
});
test('motion setting decides the intro, and a replay of the same matchup skips it',()=>{
 assert.equal(introMode('full',false),'full');
 assert.equal(introMode('reduced',false),'static');
 assert.equal(introMode('off',false),'none');
 for(const m of ['full','reduced','off'])assert.equal(introMode(m,true),'none');
});
test('the card keeps the research estimate apart from the generated game',()=>{
 const html=introCard({a:team('Ole Miss'),b:team('Georgia',{chance:'64.3%',score:21}),mode:'full',site:'Neutral field',seed:77});
 const [estimate,game]=['gi-estimate','gi-game'].map(c=>html.match(new RegExp(`<div class="${c}">.*?</div>`,'s'))[0]);
 assert.match(estimate,/Research estimate/);assert.match(estimate,/35\.7%/);assert.match(estimate,/64\.3%/);assert.doesNotMatch(estimate,/24/);
 assert.match(game,/Generated game/);assert.match(game,/24/);assert.match(game,/21/);assert.doesNotMatch(game,/%/);
 assert.match(html,/uncalibrated/i);
 assert.match(html,/role="dialog"/);assert.match(html,/aria-modal="true"/);assert.match(html,/data-intro-skip/);
});
test('without a published estimate the card says so instead of inventing one',()=>{
 const html=introCard({a:team('A',{chance:null}),b:team('B',{chance:null}),mode:'static',site:'',seed:1});
 assert.match(html,/not available/i);assert.doesNotMatch(html,/null|%/);
});
test('names are escaped',()=>{
 assert.doesNotMatch(introCard({a:team('<img src=x>'),b:team('B'),mode:'full',site:'<b>',seed:1}),/<img|<b>/);
});
