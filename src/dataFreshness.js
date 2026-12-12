/** Data-freshness policy shared by the in-app stale-data banner and the CI guard
 * (scripts/check_data_freshness.mjs). It reads only the published release
 * manifest's scoring cutoff; it never edits data or invents a newer date.
 *
 * During the college season window, published scores older than maxAgeDays mean
 * the weekly refresh has stopped landing. Outside the window, old data is normal.
 */
export const FRESHNESS_POLICY=Object.freeze({
 maxAgeDays:8,
 // Inclusive UTC month-day bounds. The window crosses New Year (Aug 20 to Jan 25).
 seasonWindow:Object.freeze({start:'08-20',end:'01-25'})
});
const DAY_MS=86_400_000;
const MONTHS=['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const MONTH_DAY=/^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$/;

function validPolicy(policy){
 const w=policy?.seasonWindow;
 if(!policy||!Number.isFinite(policy.maxAgeDays)||policy.maxAgeDays<=0||!w||!MONTH_DAY.test(w.start)||!MONTH_DAY.test(w.end))
  throw new TypeError('Invalid data freshness policy');
 return policy;
}
const monthDay=d=>`${String(d.getUTCMonth()+1).padStart(2,'0')}-${String(d.getUTCDate()).padStart(2,'0')}`;

/** True when `now` falls inside the configured season window (UTC). */
export function inSeasonWindow(now=new Date(),policy=FRESHNESS_POLICY){
 const {start,end}=validPolicy(policy).seasonWindow;
 const md=monthDay(now);
 return start<=end?(md>=start&&md<=end):(md>=start||md<=end);
}

/** Pure freshness verdict for a published cutoff timestamp. */
export function dataFreshness(cutoffIso,now=new Date(),policy=FRESHNESS_POLICY){
 validPolicy(policy);
 const nowMs=now instanceof Date?now.getTime():Number.NaN;
 if(!Number.isFinite(nowMs))throw new TypeError('Invalid clock');
 const inSeason=inSeasonWindow(now,policy);
 const cutoff=typeof cutoffIso==='string'&&/^\d{4}-\d{2}-\d{2}T/.test(cutoffIso)?new Date(cutoffIso):null;
 if(!cutoff||!Number.isFinite(cutoff.getTime())){
  return {cutoff:null,cutoffLabel:null,ageDays:null,inSeason,stale:inSeason,
   reason:inSeason?'missing-or-invalid-cutoff-in-season':'missing-or-invalid-cutoff-off-season'};
 }
 const ageMs=nowMs-cutoff.getTime();
 const ageDays=ageMs/DAY_MS;
 const stale=inSeason&&ageMs>policy.maxAgeDays*DAY_MS;
 return {cutoff:cutoff.toISOString(),cutoffLabel:`${MONTHS[cutoff.getUTCMonth()]} ${cutoff.getUTCDate()}`,
  ageDays:Math.round(ageDays*10)/10,inSeason,stale,
  reason:stale?'older-than-max-age-in-season':inSeason?'fresh-in-season':'off-season'};
}

/** Browser loader: same-origin manifest only, size-capped, never throws. */
export async function loadManifestFreshness(base='./public/data/',now=()=>new Date()){
 const controller=typeof AbortController==='function'?new AbortController():null;
 const timer=controller?setTimeout(()=>controller.abort(),6500):null;
 try{
  const res=await fetch(`${base}manifest.json`,{cache:'no-cache',signal:controller?.signal});
  if(!res.ok)return null;
  const text=await res.text();
  if(text.length>200_000)return null;
  const manifest=JSON.parse(text);
  return dataFreshness(manifest?.scoringSourceCutoffUtc,now());
 }catch{return null;}
 finally{if(timer)clearTimeout(timer);}
}
