/** Original 3D player renders, dressed per team at run time: the neutral uniform is
 * tinted from teamKits and then painted with the illustrative design from
 * uniformDesign.js (chest name, block 26, stripes, trim). Number 26 only; no real
 * player likenesses. Built offline by tools/player_render (see DATA_PROVENANCE).
 * No network, eval, data-layer modification, or third-party image fetches.
 */
import {teamKit} from './teamKits.js';
import {uniformDesign,NUMBER_SHAPES,colorAt} from './uniformDesign.js';
/* hero: neutral beauty render. mask: R jersey, G helmet, B pants. detail: R collar
 * trim, G facemask, B socks. chart: lossless design coordinates (see CHART). */
const PARTS=['hero','mask','detail','chart'];
const URLS=Object.freeze(Object.fromEntries(['qb','runner'].map(role=>[role,PARTS.map(part=>`./public/assets/${role}-${part}.webp`)])));
const sourceCache=new Map();
const tintCache=new Map();
const rgbCache=new Map();
/** Memoised: called several times per pixel with a handful of kit colours. */
const hexRgb=s=>{let v=rgbCache.get(s);if(!v){v=[1,3,5].map(i=>parseInt(s.slice(i,i+2),16));rgbCache.set(s,v);}return v;};
function loadImage(url){
 return new Promise((resolve,reject)=>{
  const image=new Image();image.decoding='async';
  // decode() keeps image decoding off the main thread before the canvas reads it.
  image.onload=()=>Promise.resolve(typeof image.decode==='function'?image.decode():null).catch(()=>{}).then(()=>resolve(image));
  image.onerror=()=>reject(new Error('Local portrait asset could not load: '+url));
  image.src=url;
 });
}
async function readSource(role){
 if(!sourceCache.has(role))sourceCache.set(role,Promise.all(URLS[role].map(loadImage)).then(async images=>{
  const {width,height}=images[0];
  if(images.some(i=>i.width!==width||i.height!==height)||width>1024||height>1024)throw Error('Portrait source/mask dimensions inconsistent');
  const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)throw Error('2D canvas unavailable');
  const layers=[];
  for(const image of images){ctx.clearRect(0,0,width,height);ctx.drawImage(image,0,0);layers.push(ctx.getImageData(0,0,width,height));await yieldToEventLoop();}
  const [raw,mattes,details,chart]=layers;
  return {raw,mattes,details,chart,width,height};
 }));
 return sourceCache.get(role);
}
function blendChannel(original,target,brightness,weight){
 const shadow=Math.max(.1,Math.min(1.2,.1+brightness/190));
 const highlight=Math.max(0,(brightness-205)*.55);
 const tinted=Math.min(255,target*shadow+highlight);
 return Math.round(original*(1-weight)+tinted*weight);
}
/** Repair open-neck/shoulder pixels omitted from the hand-built jersey matte.
 * Applies only to strongly green source jersey pixels, never to masks for
 * helmets, pants, skin, grass, or already neutral artwork. */
export function repairJerseyMask(r,g,b,mr,mg,mb){
 const sourceJerseyGreen=g>62&&g>r*1.25&&g>b*1.18;
 return sourceJerseyGreen&&mg<35&&mb<35?255:mr;
}
/** Pure pixel transform is independently tested with deliberately tiny fixtures. */
export function tintPixel(r,g,b,maskR,maskG,maskB,kit){
 const colors=[kit.jersey,kit.helmet,kit.pants].map(hexRgb);
 let v=[r,g,b];const brightness=r*.2126+g*.7152+b*.0722;
 for(const [i,m] of [maskR,maskG,maskB].entries()){
  const weight=Math.min(1,Math.max(0,m/255));if(weight<.005)continue;
  v=v.map((value,ch)=>blendChannel(value,colors[i][ch],brightness,weight));
 }
 return v;
}
/** Paint the team design over one tinted pixel, keeping the render's shading. */
export function dressPixel(v,r,g,b,detail,chart,design,chest,shoulder){
 const brightness=r*.2126+g*.7152+b*.0722;
 const layers=colorAt(chart[0],chart[1],chart[2],design,chest,shoulder);
 for(const [i,color] of [design.trim,design.facemask,design.socks].entries())if(detail[i]>1)layers.push([color,detail[i]/255]);
 for(const [color,weight] of layers){const c=hexRgb(color);v=v.map((value,ch)=>blendChannel(value,c[ch],brightness,weight));}
 return v;
}
/* The chest name and block 26 are drawn once per team as coverage maps: red is the
 * fill, green the outline. Chart coordinates then place them on the moving cloth. */
const WORDMARK_FONT='"Barlow Condensed"';
function sampler(width,height,draw){
 const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
 const ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)throw Error('2D canvas unavailable');
 ctx.fillStyle='#000';ctx.fillRect(0,0,width,height);ctx.lineJoin='miter';draw(ctx);
 const d=ctx.getImageData(0,0,width,height).data;
 return (u,v)=>{
  const x=Math.min(width-1.001,Math.max(0,u*(width-1))),y=Math.min(height-1.001,Math.max(0,(1-v)*(height-1)));
  const i=Math.floor(x),j=Math.floor(y),a=x-i,b=y-j,p=(j*width+i)*4,q=p+width*4;
  const mix=c=>((d[p+c]*(1-a)+d[p+4+c]*a)*(1-b)+(d[q+c]*(1-a)+d[q+4+c]*a)*b)/255;
  return [mix(0),mix(1)];
 };
}
function draw26(ctx,x,y,w,h,edge){
 const path=new Path2D(),digit=w*.46;
 for(const [n,shape] of ['2','6'].entries())for(const points of [NUMBER_SHAPES[shape].fill,...NUMBER_SHAPES[shape].holes]){
  points.forEach(([px,py],i)=>path[i?'lineTo':'moveTo'](x+n*(w-digit)+px*digit,y+py*h));path.closePath();
 }
 ctx.strokeStyle='#0f0';ctx.lineWidth=edge*2;ctx.stroke(path);ctx.fillStyle='#f00';ctx.fill(path,'evenodd');
}
const shoulderSampler=()=>sampler(180,180,ctx=>draw26(ctx,18,18,144,144,5));
const chestSampler=wordmark=>sampler(360,400,ctx=>{
 draw26(ctx,30,178,300,214,7);
 ctx.font='800 72px '+WORDMARK_FONT;ctx.textAlign='center';ctx.textBaseline='alphabetic';ctx.fillStyle='#f00';
 const fit=Math.min(1.15,236/ctx.measureText(wordmark).width),tall=Math.max(.62,Math.min(1.05,fit*1.25));
 ctx.setTransform(fit,0,0,tall,180,160);ctx.fillText(wordmark,0,0);ctx.setTransform(1,0,0,1,0,0);
});
/* Painting runs in slices of a few milliseconds that yield to the event loop, and
 * the WebP encode is asynchronous, so no portrait blocks input or a screen change
 * (the shell budget is 50 ms per task). Slices are timed, not counted in pixels,
 * so slow or busy phones yield just as often. */
const SLICE_MS=8;
const yieldToEventLoop=()=>new Promise(resolve=>setTimeout(resolve,0));
export function encodeWebp(canvas){
 const sync=()=>canvas.toDataURL('image/webp',.86);
 if(typeof canvas.toBlob!=='function'||typeof FileReader!=='function')return Promise.resolve(sync());
 return new Promise((resolve,reject)=>canvas.toBlob(blob=>{
  if(!blob){resolve(sync());return;}
  const reader=new FileReader(),leaving=['beforeunload','pagehide'];
  // WebKit reports a read that a reload cuts off as a page error, so cancel it first.
  const leave=()=>reader.abort(),settle=done=>()=>{leaving.forEach(e=>window.removeEventListener(e,leave));done();};
  leaving.forEach(e=>window.addEventListener(e,leave));
  reader.onload=settle(()=>resolve(String(reader.result)));
  reader.onerror=settle(()=>reject(reader.error||Error('Portrait encode failed')));
  // If the page stays after all, encode directly instead of losing the portrait.
  reader.onabort=settle(()=>setTimeout(()=>resolve(sync()),0));
  reader.readAsDataURL(blob);
 },'image/webp',.86));
}
async function makePortrait(team,role,variant){
 const selected=teamKit(team,variant),key=[selected.id,role,variant].join('|');
 if(tintCache.has(key))return tintCache.get(key);
 const promise=(async()=>{
  const [{raw,mattes,details,chart,width,height}]=await Promise.all([readSource(role),document.fonts?.load('800 72px '+WORDMARK_FONT).catch(()=>{})]);
  const design=uniformDesign(selected),base={jersey:design.jersey,helmet:design.helmet,pants:design.pants};
  await yieldToEventLoop();
  const chest=chestSampler(design.wordmark),shoulder=shoulderSampler();
  await yieldToEventLoop();
  const canvas=document.createElement('canvas');canvas.width=width;canvas.height=height;
  const ctx=canvas.getContext('2d',{willReadFrequently:true});if(!ctx)throw Error('2D canvas unavailable');
  const out=ctx.createImageData(width,height),s=raw.data,m=mattes.data,t=details.data,c=chart.data,d=out.data;
  let sliceEnd=performance.now()+SLICE_MS;
  for(let start=0;start<s.length;start+=width*4){
   if(performance.now()>sliceEnd){await yieldToEventLoop();sliceEnd=performance.now()+SLICE_MS;}
   for(let i=start;i<start+width*4;i+=4){
    if(!s[i+3])continue;
    const redMask=repairJerseyMask(s[i],s[i+1],s[i+2],m[i],m[i+1],m[i+2]);
    let v=tintPixel(s[i],s[i+1],s[i+2],redMask,m[i+1],m[i+2],base);
    if(c[i+2]||t[i]>1||t[i+1]>1||t[i+2]>1)v=dressPixel(v,s[i],s[i+1],s[i+2],[t[i],t[i+1],t[i+2]],[c[i],c[i+1],c[i+2]],design,chest,shoulder);
    d[i]=v[0];d[i+1]=v[1];d[i+2]=v[2];d[i+3]=s[i+3];
   }
  }
  ctx.putImageData(out,0,0);
  return encodeWebp(canvas);
 })();
 tintCache.set(key,promise);
 if(tintCache.size>40)tintCache.delete(tintCache.keys().next().value);
 return promise;
}
/** Safe async repaint: do not update a DOM node from a previous user selection. */
export function mountRetroPortraits(root){
 const imgs=[...root.querySelectorAll('img[data-retro-player]')];
 const jobs=[];
 for(const element of imgs){
  const role=element.dataset.retroPlayer;
  const id=element.dataset.team;
  const variant=element.dataset.variant||'home';
  if(!Object.hasOwn(URLS,role))continue;
  jobs.push(makePortrait(id,role,variant).then(data=>({element,id,variant,data}),()=>({element,failed:true})));
 }
 // Tinting is sliced across tasks, so portraits finish at different times.
 // Reveal one mount's portraits together: a ceremony shows all four cards at once.
 return Promise.all(jobs).then(results=>{
  for(const {element,id,variant,data,failed} of results){
   if(!element.isConnected)continue;
   // The original SVG remains as a readable fallback rather than a broken image.
   if(failed){element.classList.add('retro-unavailable');continue;}
   if(element.dataset.team!==id||(element.dataset.variant||'home')!==variant)continue;
   element.src=data;
   element.classList.add('retro-loaded');
   element.closest('.era-athlete-panel,.award-card,.era-champion-athlete,.nc-figure')?.classList.add('retro-rendered');
  }
 });
}
