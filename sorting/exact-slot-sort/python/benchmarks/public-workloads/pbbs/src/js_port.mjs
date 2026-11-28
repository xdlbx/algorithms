import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { endianness } from 'node:os';

const [source, oracle, family, count, rounds] = process.argv.slice(2);
const n = Number(count);
const directory = resolve(process.env.ALGORITHMS_ROOT, 'sorting/mean-width-pair-sort');
const {sort, sortBigIntReference} = await import(pathToFileURL(resolve(directory,'javascript/index.mjs')));
const {byteRadix, countOrNative} = await import(pathToFileURL(resolve(directory,'python/benchmarks/language-expansion/javascript/controls.mjs')));
if (endianness() !== 'LE') throw new Error('fixture reader expects a little-endian machine');
const inputBytes = readFileSync(source);
const expected = readFileSync(oracle);
if (inputBytes.length !== 8*n || expected.length !== 8*n) throw new Error('wrong input size');
const input = new BigUint64Array(inputBytes.buffer, inputBytes.byteOffset, n);

// The official generator publishes that all keys lie in [0,n).
function boundedCount(keys) {
  const frequencies = new Uint32Array(n);
  const words = new Uint32Array(keys.buffer, keys.byteOffset, n*2);
  for (let i = 0; i < words.length; i += 2) frequencies[words[i]]++;
  let dest = 0;
  for (let b = 0; b < n; b++) {
    let remaining = frequencies[b];
    while (remaining-- > 0) {
      words[dest] = b;
      words[dest+1] = 0;
      dest += 2;
    }
  }
  return 'public-domain-bound';
}
const methods = [
  ['mean-width-pair-sort',sort],
  ['mean-width-bigint-reference',sortBigIntReference],
  ['biguint64array-sort',xs=>{ xs.sort(); return 'builtin'; }],
  ['typed-byte-radix',byteRadix],
  ['count-or-native',countOrNative],
  ['pbbs-bounded-count',boundedCount]
];
let state = 20261128;
function shuffle() {
  for (let i = methods.length-1; i>0; i--) {
    state = (Math.imul(state,1664525) + 1013904223) >>> 0;
    const j = Math.floor(state / 4294967296 * (i+1));
    [methods[i],methods[j]] = [methods[j],methods[i]];
  }
}
for (let rep = 0; rep <= Number(rounds); rep++) {
  shuffle();
  for (const [i,[name,run]] of methods.entries()) {
    const keys = input.slice();
    const start = process.hrtime.bigint();
    const route = run(keys);
    const elapsed = process.hrtime.bigint() - start;
    if (!Buffer.from(keys.buffer,keys.byteOffset,keys.byteLength).equals(expected)) throw new Error(name+' produced a different result');
    console.log(['javascript',family,n,rep,i,name,route,elapsed,'yes'].join(','));
  }
}
