const lowWord = new Uint32Array(new BigUint64Array([1n]).buffer)[0] === 1 ? 0 : 1;

/** Use native-endian uint32 lanes so the LSD loop need not allocate BigInt values. */
export function byteRadix(keys) {
  if (keys.length < 2) return 'radix';
  const original = new Uint32Array(keys.buffer, keys.byteOffset, 2 * keys.length);
  let src = original, dst = new Uint32Array(src.length);
  const changing = [0, 0];
  for (let pos = 2; pos < src.length; pos += 2) {
    changing[0] |= src[pos] ^ src[0];
    changing[1] |= src[pos + 1] ^ src[1];
  }
  for (const lane of [lowWord, 1 - lowWord]) {
    for (let shift = 0; shift < 32; shift += 8) {
      if (((changing[lane] >>> shift) & 255) === 0) continue;
      const next = new Float64Array(256);
      for (let pos = lane; pos < src.length; pos += 2) next[(src[pos] >>> shift) & 255]++;
      let prefix = 0;
      for (let b = 0; b < 256; b++) {
        const count = next[b];
        next[b] = prefix;
        prefix += count;
      }
      for (let pos = 0; pos < src.length; pos += 2) {
        const b = (src[pos + lane] >>> shift) & 255;
        const out = 2 * next[b]++;
        dst[out] = src[pos];
        dst[out + 1] = src[pos + 1];
      }
      [src, dst] = [dst, src];
    }
  }
  if (src !== original) original.set(src);
  return 'radix';
}

export function countOrNative(keys) {
  if (keys.length < 2) return 'trivial';
  let lo = keys[0], hi = lo;
  for (let i = 1; i < keys.length; i++) {
    const x = keys[i];
    if (x < lo) lo = x;
    if (x > hi) hi = x;
  }
  if (hi - lo >= BigInt(keys.length) * 4n) {
    keys.sort();
    return 'native';
  }
  const freq = new Float64Array(Number(hi - lo) + 1);
  for (let i = 0; i < keys.length; i++) freq[Number(keys[i] - lo)]++;
  let i = 0;
  for (let b = 0; b < freq.length; b++) {
    if (freq[b]) {
      keys.fill(lo + BigInt(b), i, i + freq[b]);
      i += freq[b];
    }
  }
  return 'count';
}
