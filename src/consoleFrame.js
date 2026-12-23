/** Night Game 26 console frame: the menu furniture every screen shares
 * (wordmark band, mode tabs, side list, shortcut bar, key hints).
 * Pure string builders with no DOM access, so they are unit tested.
 * Original design: keycaps are keyboard keys, never console button glyphs;
 * icons are fixed geometry with no data-driven attributes.
 */
export const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

/** Content modes in Q/E order. Ids are shell.js route ids. */
export const MODES=Object.freeze([
 Object.freeze({id:'game',label:'Game simulation',hash:'#/play'}),
 Object.freeze({id:'playoff',label:'Playoff simulation',hash:'#/postseason'}),
 Object.freeze({id:'research',label:'Film room',hash:'#/film'})
]);
export function adjacentMode(id,dir){
 const i=MODES.findIndex(m=>m.id===id),n=MODES.length;
 if(i<0)return MODES[0].id;
 return MODES[(i+(dir<0?n-1:1))%n].id;
}

export const conferencesOf=teams=>[...new Set(teams.map(t=>t.conference).filter(Boolean))].sort((a,b)=>a.localeCompare(b));

const fold=s=>String(s??'').normalize('NFKD').replace(/[̀-ͯ]/g,'').toLowerCase().trim();
/** Conference + name filter. `keep` (the current selection) is always
 * returned, first, flagged outside:true when the filter excludes it, so a
 * <select> never loses its value. */
export function filterTeams(teams,{conference='all',query='',keep=null}={}){
 const q=fold(query);
 const out=teams.filter(t=>(conference==='all'||t.conference===conference)&&(!q||fold(t.name).includes(q))).map(t=>({...t,outside:false}));
 if(keep&&!out.some(t=>t.id===keep)){const k=teams.find(t=>t.id===keep);if(k)out.unshift({...k,outside:true});}
 return out;
}

export function frameWordmark(tag='p'){
 const t=['h1','h2','p'].includes(tag)?tag:'p';
 return `<${t} class="nc-wordmark"><span class="nc-wordmark-text">Gridiron Lab</span> <span class="nc-wordmark-year">26</span></${t}><span class="nc-speed" aria-hidden="true"><i></i><i></i><i></i><i></i></span><span class="nc-rule" aria-hidden="true"></span>`;
}

/** Side list; `current` is the one tab stop (roving tabindex). */
export function sideList({title,titleTag='h2',titleId,items,current=0,label}){
 const t=titleTag==='h1'?'h1':'h2';
 const head=title?`<${t} class="nc-side-title"${titleId?` id="${esc(titleId)}"`:''}>${esc(title)}</${t}>`:'';
 const rows=items.map((it,i)=>{
  const on=i===current,attrs=`class="nc-item${on?' is-current':''}" data-nc-index="${i}" tabindex="${on?0:-1}"${it.page?' aria-current="page"':''}`;
  const inner=`<span class="nc-item-cursor" aria-hidden="true"></span><span class="nc-item-label">${esc(it.label)}</span>`;
  return `<li>${it.action?`<button type="button" ${attrs} data-action="${esc(it.action)}">${inner}</button>`:`<a href="${esc(it.href)}" ${attrs}>${inner}</a>`}</li>`;
 }).join('');
 return `${head}<ul class="nc-list" aria-label="${esc(label||title||'Menu')}">${rows}</ul>`;
}

const svg=(body,cls='')=>`<svg viewBox="0 0 48 28" class="nc-icon${cls}" aria-hidden="true" focusable="false">${body}</svg>`;
const S='fill="none" stroke="currentColor" stroke-width="2.4"';
export const ICONS=Object.freeze({
 field:svg(`<path class="nc-turf" d="M5 2h40l-2 24H3z"/><path class="nc-lines" d="M9 2 7 26M15 2l-2 24M21 2l-2 24M27 2l-2 24M33 2l-2 24M39 2l-2 24" fill="none"/>`,' nc-icon-field'),
 bracket:svg(`<path d="M4 3h10v8H4M4 17h10v8H4M14 7h8v14h-8M22 14h10M32 6h12M32 22h12M32 6v16" ${S}/>`),
 trophy:svg(`<path d="M15 2h18v7c0 6-4 10-9 10s-9-4-9-10z" fill="currentColor"/><path d="M15 5H9c0 5 3 8 7 8M33 5h6c0 5-3 8-7 8" ${S}/><path d="M21 19h6v3h4v4H17v-4h4z" fill="currentColor"/>`,' nc-icon-trophy'),
 film:svg(`<circle cx="17" cy="14" r="11" ${S}/><circle cx="17" cy="8" r="2.6" fill="currentColor"/><circle cx="17" cy="20" r="2.6" fill="currentColor"/><circle cx="11" cy="14" r="2.6" fill="currentColor"/><circle cx="23" cy="14" r="2.6" fill="currentColor"/><path d="M28 21h16v-9H28" ${S}/>`),
 hub:svg(`<path d="M9 4h30v21H9zM9 10h30M17 4v21M25 4v21M31 4v21M9 16h30" ${S}/><path d="M12 1v5M36 1v5" ${S}/>`),
 play:svg(`<ellipse cx="24" cy="14" rx="17" ry="10" ${S}/><path d="M17 14h14M20 11v6M24 11v6M28 11v6" ${S}/>`)
});

export const shortcutBar=(items,label='Shortcuts')=>`<nav class="nc-shortcuts" aria-label="${esc(label)}"><ul>${items.map(it=>`<li><a href="${esc(it.href)}" class="nc-shortcut">${ICONS[it.icon]||''}<span>${esc(it.label)}</span></a></li>`).join('')}</ul></nav>`;

export const keyHints=hints=>`<div class="nc-hints" role="note" aria-label="Keyboard shortcuts">${hints.map(([k,text])=>`<span class="nc-hint"><kbd class="nc-key">${esc(k)}</kbd>${esc(text)}</span>`).join('')}</div>`;

export function modeTabs(active){
 const label=id=>MODES.find(m=>m.id===id).label;
 return `<nav class="navigation nc-modes" aria-label="Primary"><button type="button" class="nc-mode-key" data-action="mode-prev" aria-label="Previous mode: ${esc(label(adjacentMode(active,-1)))}" aria-keyshortcuts="Q">Q</button>${MODES.map(m=>`<button type="button" class="nav-item nc-mode${m.id===active?' active':''}" data-action="tab-${m.id}" aria-current="${m.id===active?'page':'false'}">${esc(m.label)}</button>`).join('')}<button type="button" class="nc-mode-key" data-action="mode-next" aria-label="Next mode: ${esc(label(adjacentMode(active,1)))}" aria-keyshortcuts="E">E</button></nav>`;
}

const NON_TEXT_INPUTS=new Set(['radio','checkbox','button','submit','reset','range','color','file','image']);
/** True when keys typed into el are text (or select type-ahead), so menu keys must not navigate. */
export function isTextEntry(el){
 if(!el)return false;
 if(el.isContentEditable)return true;
 const tag=String(el.tagName||'').toUpperCase();
 if(tag==='TEXTAREA'||tag==='SELECT')return true;
 return tag==='INPUT'&&!NON_TEXT_INPUTS.has(String(el.type||'text').toLowerCase());
}

export const ratingRow=(label,value,note)=>`<div class="nc-rating"><dt>${esc(label)}</dt><dd><b>${esc(value)}</b>${note?`<small>${esc(note)}</small>`:''}</dd></div>`;
