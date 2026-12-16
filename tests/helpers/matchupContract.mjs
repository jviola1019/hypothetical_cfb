/** Shared contract for the Play now matchup inputs (Team Select, Phase 4a).
 * Replaces three slices of the removed matchupPicker() with a stronger check:
 * exactly three game-config inputs (school A, school B, venue), filters that
 * can never change the game, and no extra knobs such as pace or spread. */
import assert from 'node:assert/strict';

export function assertMatchupInputs(app){
 const start=app.indexOf('/* ---------- Team Select'),end=app.indexOf('function gamePage(){');
 assert.ok(start>0&&end>start,'Team Select builder present before gamePage');
 const builder=app.slice(start,end);
 // School selects come from one template applied to exactly sides a and b.
 assert.deepEqual([...builder.matchAll(/\sdata-field="([^"]+)"/g)].map(m=>m[1]).sort(),['${side}','conf-${side}','search-${side}']);
 assert.equal((builder.match(/<select id="\$\{side\}" data-field="\$\{side\}">/g)||[]).length,1,'one school select template');
 assert.match(builder,/\$\{teamCard\('a'\)\}\$\{teamCard\('b'\)\}/,'cards rendered for A and B only');
 assert.equal((builder.match(/teamCard\('/g)||[]).length,2);
 assert.deepEqual([...builder.matchAll(/ctl\('(\w+)'/g)].map(m=>m[1]),['venue'],'venue is the only other game input');
 assert.doesNotMatch(builder,/data-field="(pace|spread|total|seed|injury|shift)"/);
 assert.doesNotMatch(builder,/ctl\('(pace|spread|total|seed|injury|shift)'/);
 // Filters return before any game-config change.
 const change=app.slice(app.indexOf('function changeField('),app.indexOf('function changeField(')+700);
 assert.match(change,/if\(\/\^search-\[ab\]\$\/\.test\(field\)\)\{filterTeamOptions\(field\.slice\(7\),value\);return;\}/);
 assert.match(change,/if\(\/\^conf-\[ab\]\$\/\.test\(field\)\)\{const side=field\.slice\(5\);state\.teamFilter\[side\]\.conference=[^;]+;render\(\);return;\}/);
 assert.ok(change.indexOf('search-[ab]')<change.indexOf('state.config'),'search filter returns before state.config');
 assert.ok(change.indexOf('conf-[ab]')<change.indexOf('state.config'),'conference filter returns before state.config');
}
