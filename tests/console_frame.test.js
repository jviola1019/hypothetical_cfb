import test from 'node:test';
import assert from 'node:assert/strict';
import {MODES,adjacentMode,conferencesOf,filterTeams,sideList,ICONS,modeTabs,keyHints,shortcutBar,frameWordmark,ratingRow,isTextEntry} from '../src/consoleFrame.js';

const TEAMS=[
 {id:'florida',name:'Florida',conference:'SEC'},
 {id:'florida-state',name:'Florida State',conference:'ACC'},
 {id:'san-jose-state',name:'San José State',conference:'Mountain West'},
 {id:'georgia',name:'Georgia',conference:'SEC'}
];

test('modes run game → playoff → film and Q/E wrap at both ends',()=>{
 assert.deepEqual(MODES.map(m=>[m.id,m.hash]),[['game','#/play'],['playoff','#/postseason'],['research','#/film']]);
 assert.equal(adjacentMode('game',-1),'research');
 assert.equal(adjacentMode('research',1),'game');
 assert.equal(adjacentMode('game',1),'playoff');
 assert.equal(adjacentMode('nope',1),'game');
});

test('conference list is sorted, unique and skips blanks',()=>{
 assert.deepEqual(conferencesOf([...TEAMS,{id:'x',name:'X',conference:''}]),['ACC','Mountain West','SEC']);
});

test('team search folds case and accents; conference filter narrows',()=>{
 assert.deepEqual(filterTeams(TEAMS,{query:'flor'}).map(t=>t.id),['florida','florida-state']);
 assert.deepEqual(filterTeams(TEAMS,{query:'san jose'}).map(t=>t.id),['san-jose-state']);
 assert.deepEqual(filterTeams(TEAMS,{conference:'SEC'}).map(t=>t.id),['florida','georgia']);
 assert.ok(filterTeams(TEAMS,{conference:'SEC'}).every(t=>t.outside===false));
});

test('the current selection is always kept, first, and flagged when outside the filter',()=>{
 const r=filterTeams(TEAMS,{conference:'SEC',keep:'florida-state'});
 assert.equal(r.length,3);
 assert.deepEqual([r[0].id,r[0].outside],['florida-state',true]);
 const none=filterTeams(TEAMS,{query:'zzz',keep:'georgia'});
 assert.deepEqual(none.map(t=>[t.id,t.outside]),[['georgia',true]]);
 assert.equal(filterTeams(TEAMS,{query:'geo',keep:'georgia'})[0].outside,false);
});

test('side list escapes labels, has one tab stop, and renders actions as buttons',()=>{
 const html=sideList({title:'Team select',items:[{id:'m',label:'<img src=x onerror=1>',href:'#a'},{id:'r',label:'Run simulation',action:'new-game'}],current:1});
 assert.ok(!html.includes('<img'),'label must be escaped');
 assert.equal((html.match(/tabindex="0"/g)||[]).length,1);
 assert.match(html,/<button type="button" class="nc-item is-current"[^>]*data-action="new-game"/);
 assert.match(html,/<a href="#a" class="nc-item"/);
 assert.match(html,/<h2 class="nc-side-title">Team select<\/h2>/);
});

test('icons are static, hidden from assistive tech, and carry no handlers or links',()=>{
 for(const [k,svg] of Object.entries(ICONS)){
  assert.match(svg,/^<svg[^>]*aria-hidden="true"/,k);
  assert.doesNotMatch(svg,/\bon\w+=|href|\{|\$/,k);
 }
 assert.deepEqual(Object.keys(ICONS).sort(),['bracket','field','film','hub','play','trophy']);
});

test('mode tabs: three nav-items, one current, Q and E keycaps with shortcuts',()=>{
 const html=modeTabs('playoff');
 assert.equal((html.match(/class="nav-item nc-mode/g)||[]).length,3);
 assert.equal((html.match(/aria-current="page"/g)||[]).length,1);
 assert.match(html,/aria-current="page">Playoff simulation</);
 assert.match(html,/data-action="tab-playoff"/);
 assert.match(html,/data-action="mode-prev"[^>]*aria-keyshortcuts="Q">Q</);
 assert.match(html,/data-action="mode-next"[^>]*aria-keyshortcuts="E">E</);
});

test('hints, shortcuts, wordmark and rating rows render escaped plain markup',()=>{
 assert.match(keyHints([['Esc','Main menu']]),/<kbd class="nc-key">Esc<\/kbd>Main menu/);
 const bar=shortcutBar([{icon:'trophy',label:'Trophy room',href:'#/season'}]);
 assert.match(bar,/<a href="#\/season" class="nc-shortcut"><svg/);
 assert.match(frameWordmark('h1'),/^<h1 class="nc-wordmark">/);
 assert.match(frameWordmark('script'),/^<p class="nc-wordmark">/);
 assert.equal(ratingRow('Elo','<b>','x&y'),'<div class="nc-rating"><dt>Elo</dt><dd><b>&lt;b&gt;</b><small>x&amp;y</small></dd></div>');
});

test('only text entry swallows menu keys: radios, checkboxes and buttons do not',()=>{
 const el=(tag,type,editable)=>({tagName:tag,type,isContentEditable:!!editable});
 for(const t of ['text','search','email','number','password','url','tel',''])assert.equal(isTextEntry(el('INPUT',t)),true,`input ${t}`);
 assert.equal(isTextEntry(el('TEXTAREA')),true);
 assert.equal(isTextEntry(el('SELECT')),true,'select keeps letter type-ahead');
 assert.equal(isTextEntry(el('DIV',undefined,true)),true,'contenteditable');
 for(const t of ['radio','checkbox','button','submit','reset','range','color','file','image'])assert.equal(isTextEntry(el('INPUT',t)),false,`input ${t}`);
 assert.equal(isTextEntry(el('BUTTON')),false);
 assert.equal(isTextEntry(null),false);
});
