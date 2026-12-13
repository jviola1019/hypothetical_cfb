/** Phase 2 style-contract helpers. The eight stacked stylesheets of 7ae82b3 now
 * live, in the same cascade order, as src/design/layers/NN-*.css and ship as ONE
 * generated file, src/design/bundle.css. Old -> new mapping:
 *   src/styles.css           -> layers/01-base.css
 *   src/stadium-edition.css  -> layers/02-stadium-edition.css
 *   src/cartridge.css        -> layers/03-cartridge.css
 *   src/heritage-dynasty.css -> layers/04-heritage-dynasty.css
 *   src/retro-06.css         -> layers/05-retro-06.css
 *   src/console-era.css      -> layers/06-console-era.css
 *   src/teamUniformStage.css -> layers/07-team-uniform-stage.css
 *   src/retroAuthentic.css   -> layers/08-retro-authentic.css
 */
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {SOURCES,build} from '../../scripts/build_css_bundle.mjs';

export const LAYER=Object.freeze({
 styles:'01-base','stadium-edition':'02-stadium-edition',cartridge:'03-cartridge','heritage-dynasty':'04-heritage-dynasty',
 'retro-06':'05-retro-06','console-era':'06-console-era',teamUniformStage:'07-team-uniform-stage',retroAuthentic:'08-retro-authentic'
});
const path=name=>{assert.ok(LAYER[name],`unknown legacy stylesheet ${name}`);return `layers/${LAYER[name]}.css`;};
/** Authored CSS of a former stylesheet (same rules; remote @import removed, url() paths rebased). */
export function legacyCss(name){return readFileSync(new URL(`../../src/design/${path(name)}`,import.meta.url),'utf8');}
/** Cascade position of a former stylesheet inside the single bundle (must exist). */
export function cascadeIndex(name){const i=SOURCES.indexOf(path(name));assert.ok(i>=0,`${name} is not part of the bundle`);return i;}
let checked=false;
/** Stronger replacement for "index.html links src/<name>.css": the page links exactly one
 * stylesheet, the bundle; the layer is in it; and the committed bundle is its exact build. */
export function assertShippedInBundle(html,name){
 const links=[...html.matchAll(/<link\b[^>]*rel="stylesheet"[^>]*>/g)].map(m=>m[0]);
 assert.deepEqual(links.map(l=>l.match(/href="([^"]+)"/)[1]),['./src/design/bundle.css'],'exactly one stylesheet: the bundle');
 cascadeIndex(name);
 if(!checked){assert.equal(readFileSync(new URL('../../src/design/bundle.css',import.meta.url),'utf8'),build().css,'bundle.css must equal a fresh build of its sources');checked=true;}
}
