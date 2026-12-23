/** Game Day intro: a stadium sweep, team slabs, then the matchup card. Pure strings
 * and rules, no DOM. It always sits over a game that has already been generated, so
 * skipping it never changes or delays a result. */
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
/** Start of each beat and the moment the intro closes itself, in milliseconds. */
export const INTRO=Object.freeze({beats:Object.freeze([0,700,1400]),totalMs:3800});
/** 'full' animates, 'static' holds one card, 'none' goes straight to the game. */
export const introMode=(motion,seen)=>seen||motion==='off'?'none':motion==='full'?'full':'static';
export function introCard({a,b,mode,site,seed}){
 const slab=(t,side)=>`<p class="gi-slab gi-${side}" style="${esc(t.style)}"><span>${esc(t.name)}</span></p>`;
 const estimate=a.chance&&b.chance?`<strong>${esc(a.chance)}</strong><strong>${esc(b.chance)}</strong><small>Chance to win, from past results</small>`:'<small>Not available for this matchup</small>';
 return `<div class="gameday-intro" data-mode="${esc(mode)}" role="dialog" aria-modal="true" aria-labelledby="gi-title">
 <div class="gi-sky" aria-hidden="true"></div>
 <div class="gi-stage"><h2 id="gi-title">Game day</h2>
 <div class="gi-slabs">${slab(a,'a')}${slab(b,'b')}</div>
 <div class="gi-card"><div class="gi-estimate"><h3>Research estimate</h3>${estimate}</div><div class="gi-game"><h3>Generated game</h3><strong>${esc(a.score)}</strong><strong>${esc(b.score)}</strong><small>Synthetic and uncalibrated, seed ${esc(seed)}</small></div></div>
 ${site?`<p class="gi-site">${esc(site)}</p>`:''}
 <button type="button" class="action primary" data-intro-skip>Skip intro</button></div></div>`;
}
