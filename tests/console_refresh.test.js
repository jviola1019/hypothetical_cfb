import test from 'node:test';
import assert from 'node:assert/strict';
import {assertMatchupInputs} from './helpers/matchupContract.mjs';
import {legacyCss,cascadeIndex,assertShippedInBundle} from './helpers/designCss.mjs';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
test('Saturday Night CSS is loaded after structural CSS with an independent stadium asset',()=>{
 const html=read('index.html'),css=legacyCss('stadium-edition'),app=read('src/app.js');
 assertShippedInBundle(html,'stadium-edition');assert.ok(cascadeIndex('stadium-edition')>cascadeIndex('styles'));
 for(const s of ['.fixture-score{','.play-console,','.page-intro{','@media(max-width:480px)','prefers-reduced-motion:reduce'])
  assert.ok(css.includes(s),s);
 assert.match(app,/NOT NCAA-AFFILIATED/);
 assert.match(css,/\.game-tape \.position-sheet \.viz-head h3\{color:#1e2730\}/);
 assert.match(css,/\.game-tape \.drive-ledger h3\{color:#fff\}/);
 assertMatchupInputs(app);
});
