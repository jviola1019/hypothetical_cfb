/** Night Game 26 shell: routes, main-menu items, results ticker, motion setting
 * and title-screen tips. Pure functions only (no DOM), so every rule is unit-tested.
 * Nothing here simulates, estimates or invents a number. */

/** Linkable screens. Content screens map onto the existing app tabs. */
export const ROUTES=Object.freeze({
  title:{hash:'#/',label:'Title'},
  menu:{hash:'#/menu',label:'Main menu'},
  game:{hash:'#/play',label:'Play now'},
  playoff:{hash:'#/postseason',label:'Postseason'},
  research:{hash:'#/film',label:'Film room'},
  season:{hash:'#/season',label:'Season hub'},
  settings:{hash:'#/settings',label:'Settings'}
});
const BY_HASH=new Map(Object.entries(ROUTES).map(([screen,r])=>[r.hash,screen]));
BY_HASH.set('',"title");BY_HASH.set('#','title');BY_HASH.set('#/title','title');

/** Screen for a location hash. In-page anchors such as "#game-details" are not
 * routes and return null, so they never navigate away from the current screen. */
export function parseRoute(hash){
  const h=String(hash??'');
  if(h.length>64)return null;
  if(BY_HASH.has(h))return BY_HASH.get(h);
  if(h.startsWith('#/'))return 'menu'; // unknown route: main menu
  return null;
}
export const hashFor=screen=>{if(!ROUTES[screen])throw Error('Unknown screen');return ROUTES[screen].hash;};
export const isContentScreen=screen=>screen==='game'||screen==='playoff'||screen==='research';

/** Main-menu slabs, top to bottom. Every slab opens a real screen. A slab may
 * set locked:true (rendered disabled, never a placeholder page); none does. */
export const MENU_ITEMS=Object.freeze([
  Object.freeze({id:'game',label:'Play now',detail:'One seeded game between any two FBS schools'}),
  Object.freeze({id:'season',label:'Season hub',detail:'Your team’s 2026 record, data dates and trophy room'}),
  Object.freeze({id:'playoff',label:'Postseason',detail:'Brackets from 2 to all 138 FBS teams'}),
  Object.freeze({id:'research',label:'Film room',detail:'How the model was checked, including what failed'}),
  Object.freeze({id:'settings',label:'Settings',detail:'Motion and accessibility'})
]);

/** Arrow-key cursor movement over the menu, wrapping, skipping nothing (locked
 * slabs stay reachable so their status can be read). */
export function moveCursor(index,key,count=MENU_ITEMS.length){
  if(!Number.isInteger(index)||index<0||index>=count)index=0;
  if(key==='ArrowDown')return (index+1)%count;
  if(key==='ArrowUp')return (index-1+count)%count;
  if(key==='Home')return 0;
  if(key==='End')return count-1;
  return index;
}

/** Motion setting: 'system' follows prefers-reduced-motion. */
export const MOTION_PREFS=Object.freeze(['system','full','reduced','off']);
export const MOTION_STORAGE_KEY='gl26:motion';
export function normalizeMotionPref(value){return MOTION_PREFS.includes(value)?value:'system';}
export function effectiveMotion(pref,systemPrefersReduced){
  const p=normalizeMotionPref(pref);
  if(p==='system')return systemPrefersReduced?'reduced':'full';
  return p;
}

/** Ticker entries from the published season snapshot only: each school's
 * season-to-date record and scoring averages, labelled with the cutoff. The
 * snapshot carries no individual game finals, so none are shown. */
export function tickerItems(records,{limit=25}={}){
  if(!Array.isArray(records))return [];
  const rows=records.filter(r=>r&&typeof r.name==='string'&&Number.isInteger(r.wins)&&Number.isInteger(r.losses)&&r.wins+r.losses>0
    &&Number.isFinite(r.pointsFor)&&Number.isFinite(r.pointsAgainst));
  rows.sort((a,b)=>(b.wins/(b.wins+b.losses))-(a.wins/(a.wins+a.losses))||b.wins-a.wins||(b.pointsFor-b.pointsAgainst)-(a.pointsFor-a.pointsAgainst)||a.name.localeCompare(b.name));
  return rows.slice(0,Math.max(0,limit)).map(r=>({id:r.id,name:r.name,record:`${r.wins}–${r.losses}`,
    pointsFor:Math.round(r.pointsFor*10)/10,pointsAgainst:Math.round(r.pointsAgainst*10)/10}));
}
/** Static paging for Reduced/Off motion. */
export function tickerPage(items,page,size=4){
  const pages=Math.max(1,Math.ceil(items.length/size));
  const p=((Number.isInteger(page)?page:0)%pages+pages)%pages;
  return {page:p,pages,items:items.slice(p*size,p*size+size)};
}

/** "2026-11-21T21:00:00.000Z" -> "Nov 21, 2026" (UTC), or null. */
export function cutoffLabel(iso){
  const d=new Date(iso);
  if(!iso||Number.isNaN(d.getTime()))return null;
  return d.toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'UTC'});
}

/** Title-screen tips. Each restates a fact in docs/MODEL_CARD.md; `quote` is
 * the verbatim passage it rests on (a test checks it is still there). */
export const TIPS=Object.freeze([
  {text:'Every generated game is synthetic. The drive simulator is not fitted to real results.',quote:'Synthetic drive simulator (still not fitted)'},
  {text:'The 2026 season is not a pristine holdout. Earlier versions of the model already looked at it.',quote:'2026 cannot be called untouched'},
  {text:'The fitted replay adapter is switched off: its 2025 coverage was 71.16%, below the 74% gate.',quote:'2025 nominal-80% margin coverage was only 71.16%, below the 74% minimum'},
  {text:'Box-score audits prove the bookkeeping adds up, not that the football is realistic.',quote:'Passing tests prove accounting integrity'},
  {text:'Playoff fields here are hypothetical, not the committee’s actual selections.',quote:'does not claim to reproduce the actual future CFP committee selections'},
  {text:'Player lines stay synthetic even when a real roster name is shown.',quote:'Player prop thresholds remain synthetic regardless of whether a full name is printed'}
].map(Object.freeze));
export const tipFor=n=>TIPS[((Number.isInteger(n)?n:0)%TIPS.length+TIPS.length)%TIPS.length];

/** Boot progress from settled loads, clamped to 0-100. */
export function loadProgress(settled,total){
  if(!Number.isFinite(settled)||!Number.isFinite(total)||total<=0)return 0;
  return Math.round(100*Math.min(1,Math.max(0,settled/total)));
}
