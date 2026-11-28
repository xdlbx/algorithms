/** Sort a BigUint64Array in place and report its placement route. */
export function meanWidthPairSort(keys) {
  if (!(keys instanceof BigUint64Array)) throw new TypeError('expected a BigUint64Array');
  if (keys.length < 2) return 'trivial';
  let lo = keys[0], hi = lo;
  for (let i = 1; i < keys.length; i++) {
    const x = keys[i];
    if (x < lo) lo = x;
    if (x > hi) hi = x;
  }
  const width = (hi - lo) / BigInt(keys.length) + 1n;
  const bins = Number((hi - lo) / width) + 1;
  const first = new BigUint64Array(bins), second = new BigUint64Array(bins);
  const size = new Uint8Array(bins);
  let paired = false;
  for (let i = 0; i < keys.length; i++) {
    const x = keys[i], b = Number((x - lo) / width);
    if (size[b] === 0) {
      first[b] = x;
      size[b] = 1;
    } else if (size[b] === 1) {
      second[b] = x;
      size[b] = 2;
      paired = true;
    } else {
      keys.sort();
      return 'collision_fallback';
    }
  }
  let i = 0;
  for (let b = 0; b < bins; b++) {
    if (size[b] === 1) {
      keys[i++] = first[b];
    } else if (size[b] === 2) {
      const x = first[b], y = second[b];
      if (x < y) {
        keys[i++] = x;
        keys[i++] = y;
      } else {
        keys[i++] = y;
        keys[i++] = x;
      }
    }
  }
  return paired ? 'pairs' : 'placed';
}
