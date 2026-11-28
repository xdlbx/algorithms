import test from 'node:test';
import assert from 'node:assert/strict';
import {sort, sortBigIntReference} from '../index.mjs';

test('full uint64 order, duplicates, and a nonzero byte offset', () => {
  const alphabet = [0n, 1n, 2n ** 63n - 1n, 2n ** 63n, 2n ** 64n - 2n, 2n ** 64n - 1n];
  function visit(words) {
    const expected = BigUint64Array.from(words).sort();
    const storage = new BigUint64Array(words.length + 2);
    const input = storage.subarray(1, -1);
    input.set(words);
    const reference = input.slice();
    assert.equal(sort(input), sortBigIntReference(reference));
    assert.deepEqual(input, expected);
    assert.deepEqual(reference, expected);
    assert.equal(storage[0], 0n);
    assert.equal(storage[storage.length - 1], 0n);
    if (words.length < 5) for (const key of alphabet) visit([...words, key]);
  }
  visit([]);
});

test('address cutover, word boundaries and extrema', () => {
  const max = 2n**64n - 1n;
  for (const span of [2n**32n - 1n, 2n**32n, 2n**52n - 1n, 2n**52n, 2n**52n + 1n, max]) {
    for (const origin of [0n, max-span]) {
      for (let n=3; n<150; n++) {
        const w=span/BigInt(n)+1n, words=[origin,origin+span];
        for (let j=1; j<n-1; j++) {
          const off=BigInt(j)*w+BigInt(j%3)-1n;
          words.push(origin+(off>span?span:off));
        }
        const a=BigUint64Array.from(words), b=a.slice(), expected=a.slice().sort();
        assert.equal(sort(a),sortBigIntReference(b));
        assert.deepEqual(a,expected);
      }
    }
  }
});

test('both public sorts reject an array with the wrong element representation', () => {
  for (const method of [sort, sortBigIntReference]) {
    assert.throws(() => method(new Uint32Array(4)), TypeError);
    assert.throws(() => method([1n, 2n]), TypeError);
  }
});
