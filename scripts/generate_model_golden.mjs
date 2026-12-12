#!/usr/bin/env node
/** Writes tests/fixtures/model-golden-<sha>.json. Run ONLY on an approved
 * baseline commit; regenerating to make a failing golden test pass defeats it.
 *   node scripts/generate_model_golden.mjs
 */
import {writeFileSync} from 'node:fs';
import {computeGolden,publicDataHashes,PINNED_SHA} from '../tests/golden/modelGolden.mjs';
const golden=computeGolden();
golden.publicDataSha256=publicDataHashes();
const out=new URL(`../tests/fixtures/model-golden-${PINNED_SHA}.json`,import.meta.url);
writeFileSync(out,JSON.stringify(golden,null,1)+'\n');
console.log(`Wrote ${out.pathname}: ${golden.contexts['code-only'].games.length} games, ${golden.contexts['code-only'].tournaments.length} tournament formats per context, ${Object.keys(golden.publicDataSha256).length} data hashes`);
