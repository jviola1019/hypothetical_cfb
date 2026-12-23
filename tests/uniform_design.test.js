import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync} from 'node:fs';
import {FBS_TEAMS,FCS_REFERENCE} from '../src/catalog.js';
import {teamKit} from '../src/teamKits.js';
import {dressPixel,encodeWebp,tintPixel} from '../src/retroPortraits.js';
import {uniformDesign,NUMBER_SHAPES,colorAt,CHART} from '../src/uniformDesign.js';
const root=new URL('../',import.meta.url);
const TEAMS=[...FBS_TEAMS,...FCS_REFERENCE];
const lum=h=>h.slice(1).match(/../g).map(v=>parseInt(v,16)/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((n,v,i)=>n+v*[.2126,.7152,.0722][i],0);
const contrast=(a,b)=>{const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
const sameColor=(a,b)=>a.toUpperCase()===b.toUpperCase();

test('every program gets its own named, legible uniform at home and away',()=>{
 const looks=new Map();
 for(const t of TEAMS)for(const variant of ['home','away']){
  const kit=teamKit(t.id,variant),d=uniformDesign(kit),at=t.name+' '+variant;
  assert.equal(d.wordmark,t.name.toUpperCase(),at+' chest name');
  assert.equal(d.jersey,kit.jersey,at);assert.equal(d.helmet,kit.helmet,at);
  assert.ok(contrast(d.number,d.jersey)>=4.5,at+' number is unreadable');
  for(const key of ['jersey','helmet','pants','number','trim','facemask','socks'])assert.match(d[key],/^#[0-9A-F]{6}$/i,at+' '+key);
  for(const [ground,bands] of [['jersey','sleeve'],['helmet','helmetStripe'],['pants','pantsStripe']]){
   for(const c of d[bands])assert.match(c,/^#[0-9A-F]{6}$/i,at+' '+bands);
   if(kit.stripe==='none')assert.deepEqual(d[bands],[],at+' has no stripes in its kit');
   else assert.ok(d[bands].some(c=>contrast(c,d[ground])>=1.3),at+' '+bands+' cannot be seen on its '+ground);
  }
  if(d.numberOutline)assert.ok(!sameColor(d.numberOutline,d.number)&&!sameColor(d.numberOutline,d.jersey),at+' outline');
  if(variant==='home')looks.set(t.id,JSON.stringify(d));
 }
 assert.equal(new Set(looks.values()).size,TEAMS.length,'two programs share one uniform');
});
test('uniform colours come only from the team kit or plain white, black and grey',()=>{
 const neutral=new Set(['#FFFFFF','#000000','#C9CCD0']);
 for(const t of TEAMS)for(const variant of ['home','away']){
  const home=teamKit(t.id),kit=teamKit(t.id,variant),d=uniformDesign(kit);
  const allowed=new Set([...neutral,...[home,kit].flatMap(k=>[k.jersey,k.accent,k.helmet,k.pants])].map(c=>c.toUpperCase()));
  for(const c of [d.jersey,d.helmet,d.pants,d.number,d.trim,d.facemask,d.socks,d.numberOutline,...d.sleeve,...d.helmetStripe,...d.pantsStripe].filter(Boolean))
   assert.ok(allowed.has(c.toUpperCase()),t.name+' uses an unsourced colour '+c);
 }
});
test('traditional gold and silver pants follow the kit; other home pants stay light',()=>{
 assert.equal(uniformDesign(teamKit('lsu')).pants,'#FDD023');
 assert.equal(uniformDesign(teamKit('ohio-state')).pants,'#B1B6B9');
 assert.equal(uniformDesign(teamKit('auburn')).pants,teamKit('auburn').pants);
 assert.equal(uniformDesign(teamKit('lsu','away')).pants,'#FDD023');
});
test('26 is the only number, drawn as original block shapes inside the unit square',()=>{
 assert.deepEqual(Object.keys(NUMBER_SHAPES),['2','6']);
 for(const [k,s] of Object.entries(NUMBER_SHAPES))for(const p of [s.fill,...s.holes])for(const [x,y] of p)
  assert.ok(x>=0&&x<=1&&y>=0&&y<=1,k+' leaves its box');
});
test('chart zones place each part of the design where it belongs',()=>{
 const d=uniformDesign(teamKit('auburn'));
 const chest=(u,v)=>u>.4&&u<.6?[1,0]:[0,0],shoulder=()=>[0,1];
 const at=(u,v,zone)=>colorAt(1+u*254,1+v*254,zone,d,chest,shoulder);
 assert.deepEqual(at(.5,.5,CHART.chest),[[d.number,1]]);
 assert.deepEqual(at(.1,.5,CHART.chest),[]);
 assert.deepEqual(at(.5,.5,CHART.shoulder),d.numberOutline?[[d.numberOutline,1]]:[]);
 assert.equal(at(.46,0,CHART.sleeve).at(-1)[0],'#E87722','Auburn sleeve centre band is orange');
 assert.equal(at(.5,0,CHART.helmet).at(-1)[0],'#E87722','Auburn helmet centre stripe is orange');
 assert.deepEqual(at(.02,0,CHART.helmet),[]);
 assert.deepEqual(at(.5,.5,0),[],'unmapped pixels take no design');
});
test('dressing a pixel paints the design with the render shading and leaves skin alone',()=>{
 const d=uniformDesign(teamKit('auburn')),none=()=>[0,0],full=()=>[1,0];
 const cloth=tintPixel(180,180,180,255,0,0,d);
 const lit=dressPixel(cloth,180,180,180,[0,0,0],[128,128,CHART.chest],d,full,none);
 const shaded=dressPixel(tintPixel(70,70,70,255,0,0,d),70,70,70,[0,0,0],[128,128,CHART.chest],d,full,none);
 assert.ok(Math.min(...lit)>200,'white number reads on navy cloth');
 assert.ok(shaded[0]<lit[0]*.6,'folds still darken the number');
 const mask=dressPixel([150,150,150],150,150,150,[0,255,0],[0,0,0],d,none,none);
 assert.ok(mask[2]>mask[0],'Auburn facemask takes the navy of its design');
 assert.deepEqual(dressPixel([120,80,60],120,80,60,[0,0,0],[0,0,0],d,full,full),[120,80,60]);
});
test('player renders, masks and design charts ship locally within the art budget',()=>{
 let total=0;
 for(const role of ['qb','runner'])for(const part of ['hero','mask','detail','chart']){
  const url=new URL('public/assets/'+role+'-'+part+'.webp',root),b=readFileSync(url);
  assert.equal(b.toString('utf8',0,4),'RIFF');assert.equal(b.toString('utf8',8,12),'WEBP');
  if(part==='chart')assert.equal(b.toString('utf8',12,16),'VP8L','chart coordinates must be lossless');
  total+=statSync(url).size;
 }
 assert.ok(total<=150*1024,'new art is '+total+' bytes, over the 150 KB budget');
});
test('leaving the page cancels an unfinished portrait read without an error, and staying still gets an image',async()=>{
 const saved={FileReader:globalThis.FileReader,window:globalThis.window},page=globalThis.window=new EventTarget(),made=[];
 globalThis.FileReader=class{constructor(){this.aborted=0;made.push(this);}readAsDataURL(){}abort(){this.aborted++;this.onabort?.();}};
 const canvas={toDataURL:()=>'data:image/webp;base64,direct',toBlob:cb=>queueMicrotask(()=>cb({}))};
 try{
  for(const leave of ['beforeunload','pagehide']){
   const pending=encodeWebp(canvas);await new Promise(r=>setTimeout(r,0));
   page.dispatchEvent(new Event(leave));
   assert.equal(made.at(-1).aborted,1,leave+' must cancel the read');
   assert.equal(await pending,'data:image/webp;base64,direct',leave);
  }
  const done=encodeWebp(canvas);await new Promise(r=>setTimeout(r,0));
  const reader=made.at(-1);reader.result='data:image/webp;base64,read';reader.onload();
  assert.equal(await done,'data:image/webp;base64,read');
  page.dispatchEvent(new Event('pagehide'));
  assert.equal(reader.aborted,0,'a finished read leaves no listener behind');
  const failed=encodeWebp(canvas);await new Promise(r=>setTimeout(r,0));
  made.at(-1).onerror();
  assert.equal(await failed,'data:image/webp;base64,direct','a failed read must still give a portrait, not the fallback figure');
 }finally{Object.assign(globalThis,saved);}
});
