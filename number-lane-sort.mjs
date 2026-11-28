/**
 * Same fitted bins; local differences below 2^52 fit exact binary64 floor division.
 * Compare and write uint32 lanes directly. Wide spans use BigInt addresses.
 */
const low = new Uint32Array(new BigUint64Array([1n]).buffer)[0] === 1 ? 0 : 1;
const high = 1 - low, BASE = 4294967296;
export function numberLaneSort(keys) {
  if (!(keys instanceof BigUint64Array)) throw new TypeError('expected a BigUint64Array');
  const n = keys.length;
  if (n < 2) return 'trivial';
  const words = new Uint32Array(keys.buffer, keys.byteOffset, 2 * n);
  let loH = words[high], loL = words[low], hiH = loH, hiL = loL;
  for (let p = 2; p < words.length; p += 2) {
    const h = words[p + high], l = words[p + low];
    if (h < loH || (h === loH && l < loL)) {
      loH = h;
      loL = l;
    }
    if (h > hiH || (h === hiH && l > hiL)) {
      hiH = h;
      hiL = l;
    }
  }
  const minimum = (BigInt(loH) << 32n) + BigInt(loL);
  const span = (BigInt(hiH) << 32n) + BigInt(hiL) - minimum;
  const width = span / BigInt(n) + 1n, bins = Number(span / width) + 1;
  const fits = span < (1n << 52n), smallWidth = Number(width);
  const packed = new Uint32Array(4 * bins), size = new Uint8Array(bins);
  let paired = false;
  for (let p = 0; p < words.length; p += 2) {
    const h = words[p + high], l = words[p + low];
    const b = fits ? Math.floor(((h - loH) * BASE + (l - loL)) / smallWidth) :
                     Number((keys[p / 2] - minimum) / width);
    const k = 4 * b;
    if (size[b] === 0) {
      packed[k] = l;
      packed[k + 1] = h;
      size[b] = 1;
    } else if (size[b] === 1) {
      packed[k + 2] = l;
      packed[k + 3] = h;
      size[b] = 2;
      paired = true;
    } else {
      keys.sort();
      return 'collision_fallback';
    }
  }
  let out = 0;
  for (let b = 0; b < bins; b++) {
    if (!size[b]) continue;
    const k = 4 * b, l = packed[k], h = packed[k + 1];
    if (size[b] === 1) {
      words[out + low] = l;
      words[out + high] = h;
      out += 2;
      continue;
    }
    const l2 = packed[k + 2], h2 = packed[k + 3];
    if (h < h2 || (h === h2 && l <= l2)) {
      words[out + low] = l;
      words[out + high] = h;
      words[out + 2 + low] = l2;
      words[out + 2 + high] = h2;
    } else {
      words[out + low] = l2;
      words[out + high] = h2;
      words[out + 2 + low] = l;
      words[out + 2 + high] = h;
    }
    out += 4;
  }
  return paired ? 'pairs' : 'placed';
}
