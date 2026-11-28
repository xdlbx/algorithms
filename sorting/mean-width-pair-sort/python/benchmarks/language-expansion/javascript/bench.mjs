import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

import {byteRadix, countOrNative} from './controls.mjs';
import {meanWidthPairSort} from '../../../../javascript/mean-width-pair-sort.mjs';
import {numberLaneSort} from '../../../../javascript/number-lane-sort.mjs';
import {histogram, progression, sibling} from './siblings.mjs';

const methods = {
  'mean-width-pair-sort': meanWidthPairSort,
  'native': a => {
    a.sort();
    return 'native';
  },
  'number-lane-mean-width': numberLaneSort,
  'byte-radix': byteRadix,
  'count-or-native': countOrNative
};

for (const name of ['exact-slot', 'one-spill', 'twin-bucket', 'any-spacing'])
  methods[name] = a => sibling(a, name);
methods['fitted-histogram'] = histogram;
methods['verified-progression'] = progression;
const alphabet = [0n, 1n, 2n ** 63n - 1n, 2n ** 63n, 2n ** 64n - 2n, 2n ** 64n - 1n];
function test(prefix) {
  const expected = BigUint64Array.from(prefix).sort();
  let originalRoute;
  for (const [name, method] of Object.entries(methods)) {
    const backing = new BigUint64Array(prefix.length + 2);
    const input = backing.subarray(1, -1);
    input.set(prefix);
    const route = method(input);
    if (name === 'mean-width-pair-sort') originalRoute = route;
    if (name === 'number-lane-mean-width') assert.equal(route, originalRoute);
    assert.deepEqual(input, expected);
    assert.equal(backing[0], 0n);
    assert.equal(backing[backing.length - 1], 0n);
  }
  if (prefix.length < 5)
    for (const x of alphabet) test([...prefix, x]);
}
test([]);
// Method-specific exact path, boundary and route checks for new representation.
for (const span
         of [2n ** 32n - 1n, 2n ** 32n, 2n ** 52n - 1n, 2n ** 52n, 2n ** 52n + 1n,
             2n ** 64n - 1n]) {
  for (const origin of [0n, (2n ** 64n - 1n) - span]) {
    for (let n = 3; n < 150; n++) {
      const width = span / BigInt(n) + 1n;
      const ks = [origin, origin + span];
      for (let j = 1; j < n - 1; j++) {
        const offset = BigInt(j) * width + BigInt(j % 3) - 1n;
        ks.push(origin + (offset > span ? span : offset));
      }
      const a = BigUint64Array.from(ks), b = a.slice();
      const route = meanWidthPairSort(a);
      assert.equal(numberLaneSort(b), route);
      assert.deepEqual(b, a);
    }
  }
}
assert.equal(meanWidthPairSort(BigUint64Array.from([100n, 2n, 1n, 0n])), 'collision_fallback');
assert.equal(meanWidthPairSort(BigUint64Array.from([11n, 0n, 10n])), 'pairs');
if (process.argv.length === 4) {
  const lines = readFileSync(process.argv[2], 'utf8').trim().split(/\r?\n/).slice(1);
  const root = process.argv[3];
  console.log('language,family,n,rep,method,order,elapsed_ns,route');
  for (const line of lines) {
    const [family, nString, rep, file, , order] = line.split(',');
    const n = Number(nString), raw = readFileSync(join(root, file));
    assert.equal(raw.length, n * 8);
    const original = new BigUint64Array(n);
    for (let i = 0; i < n; i++) original[i] = raw.readBigUInt64LE(i * 8);
    const expected = original.slice().sort();
    for (const [pos, method] of order.split('|').entries()) {
      const keys = original.slice(), f = methods[method];
      const start = process.hrtime.bigint();
      const route = f(keys);
      const elapsed = process.hrtime.bigint() - start;
      assert.deepEqual(keys, expected);
      console.log(['JavaScript', family, n, rep, method, pos, elapsed, route].join(','));
    }
  }
}
