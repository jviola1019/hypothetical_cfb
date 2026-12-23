/** Original, illustrative uniform designs for the rendered players: chest name,
 * block 26, sleeve, helmet and pants stripes, trim, facemask and socks.
 * Every team colour comes from teamKits.js; the rest is plain white, black or
 * grey. No logos, patches or marks, and no claim to match a real 2026 uniform.
 * Presentation only: never read by the football model.
 */
import {teamKit} from './teamKits.js';
const WHITE='#FFFFFF',BLACK='#000000',GREY='#C9CCD0';
const rgb=c=>c.slice(1).match(/../g).map(v=>parseInt(v,16));
const luma=c=>rgb(c).map(v=>v/255).map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4).reduce((n,v,i)=>n+v*[.2126,.7152,.0722][i],0);
const contrast=(a,b)=>{const x=luma(a),y=luma(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);};
const same=(a,b)=>a.toUpperCase()===b.toUpperCase();
/** First colour that stands out from its ground; black or white always can. */
const pick=(ground,min,...choices)=>choices.find(c=>contrast(c,ground)>=min)||(contrast(WHITE,ground)>=contrast(BLACK,ground)?WHITE:BLACK);
/** Traditional metallic or gold pants, taken from the same kit entry. */
const PANTS_FROM=Object.freeze({'LSU':'accent','USC':'accent','UCLA':'accent','Ohio State':'accent','Florida State':'accent','Michigan':'accent','Iowa':'accent','West Virginia':'accent','California':'accent','Pittsburgh':'accent','Purdue':'accent','Navy':'accent','Kansas State':'accent','Vanderbilt':'accent','UCF':'accent','Minnesota':'accent','Notre Dame':'helmet','Washington':'helmet','Army':'helmet','Colorado':'helmet'});
/** kit.stripe chooses the pattern; `main` is the lead colour and `edge` its partner. */
function bands(stripe,main,edge){
 if(stripe==='none')return [];
 if(stripe==='single')return [main];
 if(stripe==='double')return [main,main];
 return stripe==='triple'?[main,edge,main]:[edge,main,edge];
}
export function uniformDesign(kit){
 const away=kit.variant==='away',{jersey,accent,helmet}=kit;
 const from=PANTS_FROM[kit.teamName],pants=from?teamKit(kit.id)[from]:kit.pants;
 const number=away?pick(jersey,4.5,accent):kit.number;
 const lead=pick(jersey,1.3,accent),primary=away?accent:jersey,second=away?helmet:accent;
 const outline=[accent,helmet].find(c=>!same(c,number)&&!same(c,jersey)&&contrast(c,number)>=1.5);
 const stripes=ground=>{const main=pick(ground,1.3,second,primary),edge=[primary,second,WHITE,BLACK].find(c=>!same(c,main)&&contrast(c,ground)>=1.3)||main;return bands(kit.stripe,main,edge);};
 return Object.freeze({
  wordmark:kit.teamName.toUpperCase(),jersey,helmet,pants,number,
  numberOutline:outline||null,trim:lead,
  facemask:pick(helmet,1.8,primary,second,GREY),socks:primary,
  sleeve:bands(kit.stripe,lead,same(number,lead)?pick(jersey,1.3,helmet):number),
  helmetStripe:stripes(helmet),pantsStripe:stripes(pants)
 });
}
/** Original chamfered block digits in a unit box (x right, y down). */
export const NUMBER_SHAPES=Object.freeze({
 2:{fill:[[.14,0],[.86,0],[1,.1],[1,.58],[.86,.68],[.32,.79],[1,.8],[1,1],[0,1],[0,.7],[.12,.6],[.64,.41],[.7,.36],[.7,.2],[.3,.2],[.3,.33],[0,.33],[0,.1]],holes:[]},
 6:{fill:[[.14,0],[.86,0],[1,.1],[1,.3],[.7,.3],[.7,.2],[.3,.2],[.3,.4],[.86,.4],[1,.5],[1,.9],[.86,1],[.14,1],[0,.9],[0,.1]],holes:[[[.3,.572],[.7,.572],[.7,.8],[.3,.8]]]}
});
/** Zone codes stored in the blue channel of each chart image. */
export const CHART=Object.freeze({chest:40,shoulder:80,sleeve:160,helmet:200,pants:240});
const LAYOUT={[CHART.sleeve]:['sleeve',.46,.10,0],[CHART.helmet]:['helmetStripe',.5,.075,.03],[CHART.pants]:['pantsStripe',.5,.13,0]};
/** Layers to paint over one pixel, as [colour, weight] pairs, bottom first.
 * r,g are chart coordinates (1..255); samplers return [fill, outline] coverage. */
export function colorAt(r,g,zone,design,chest,shoulder){
 const u=(r-1)/254,v=(g-1)/254,out=[];
 if(zone===CHART.chest||zone===CHART.shoulder){
  const [fill,edge]=(zone===CHART.chest?chest:shoulder)(u,v);
  if(edge>.01&&design.numberOutline)out.push([design.numberOutline,Math.min(1,edge+fill)]);
  if(fill>.01)out.push([design.number,fill]);
  return out;
 }
 const plan=LAYOUT[zone];if(!plan)return out;
 const [key,centre,wide,gap]=plan,list=design[key],w=list.length===1?wide*1.4:wide;
 const start=centre-(list.length*w+(list.length-1)*gap)/2;
 for(let i=0;i<list.length;i++){
  const mid=start+i*(w+gap)+w/2,cover=Math.min(1,Math.max(0,(w/2-Math.abs(u-mid))*160+.5));
  if(cover>.01)out.push([list[i],cover]);
 }
 return out;
}
