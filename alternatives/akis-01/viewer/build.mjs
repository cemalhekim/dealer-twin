// node build.mjs  ->  ../dist/AKIS-01.html (single file, works offline)
import { build } from 'esbuild'; import fs from 'node:fs';
const J = p => JSON.parse(fs.readFileSync(p)), o = '../out/';
const rec = Object.fromEntries(['round', 'split', 'full', 'shoe'].map(k => [k, J(o + `rec_${k}.json`)])), results = J(o + 'results.json'), geo = J(o + 'geo.json');
const b = await build({ entryPoints: ['src/main.js'], bundle: true, minify: true, format: 'iife', write: false, target: 'es2022', legalComments: 'none' });
const safe = s => s.replace(/<\/(script)/gi, '<\\/$1').replace(/<!--/g, '<\\!--');
let h = fs.readFileSync('src/index.html', 'utf8');
h = h.replace('/*DATA*/', () => JSON.stringify({ rec, results, geo }).replace(/</g, '\\u003c')).replace('/*APP*/', () => safe(b.outputFiles[0].text));
fs.mkdirSync('../dist', { recursive: true }); fs.writeFileSync('../dist/AKIS-01.html', h); console.log((h.length / 1e6).toFixed(2), 'MB');
