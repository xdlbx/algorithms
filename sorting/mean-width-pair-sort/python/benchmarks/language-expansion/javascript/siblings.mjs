const low = new Uint32Array(new BigUint64Array([1n]).buffer)[0] === 1 ? 0 : 1;
const high = 1 - low, BASE = 4294967296;
function inspect(keys) {
  const words = new Uint32Array(keys.buffer, keys.byteOffset, 2 * keys.length);
  let lh = words[high], ll = words[low], hh = lh, hl = ll;
  for (let p = 2; p < words.length; p += 2) {
    const h = words[p + high], l = words[p + low];
    if (h < lh || (h === lh && l < ll)) {
      lh = h;
      ll = l;
    }
    if (h > hh || (h === hh && l > hl)) {
      hh = h;
      hl = l;
    }
  }
  const lo = (BigInt(lh) << 32n) + BigInt(ll);
  const hi = (BigInt(hh) << 32n) + BigInt(hl);
  return {words, lh, ll, hh, hl, lo, hi, span: hi - lo};
}
export function sibling(keys, name) {
  const n = keys.length;
  if (n < 2) return 'trivial';
  const {words, lh, ll, hh, hl, lo, hi, span} = inspect(keys);
  const fit = span / BigInt(n);
  const s = name === 'any-spacing' ? (fit + 1n).toString(2).length - 1 :
                                     (fit === 0n ? 0 : fit.toString(2).length);
  const bins = Number((hi >> BigInt(s)) - (lo >> BigInt(s))) + 1;
  const exact = name === 'exact-slot' || name === 'one-spill';
  if (exact && bins !== n) {
    keys.sort();
    return 'range_fallback';
  }
  const size = new Uint8Array(bins), packed = new Uint32Array((exact ? 2 : 4) * bins);
  const factor = s < 32 ? 2 ** (32 - s) : 0, base = s < 32 ? (ll >>> s) : (lh >>> (s - 32));
  let spill = -1, spillH = 0, spillL = 0, pairs = false;
  for (let p = 0; p < words.length; p += 2) {
    const h = words[p + high], l = words[p + low];
    const b = s < 32 ? (h - lh) * factor + (l >>> s) - base : (h >>> (s - 32)) - base;
    const k = (exact ? 2 : 4) * b;
    if (!size[b]) {
      packed[k] = l;
      packed[k + 1] = h;
      size[b] = 1;
    } else if (exact) {
      if (spill !== -1 || name === 'exact-slot') {
        keys.sort();
        return 'collision_fallback';
      }
      spill = b;
      spillL = l;
      spillH = h;
    } else if (size[b] === 1) {
      packed[k + 2] = l;
      packed[k + 3] = h;
      size[b] = 2;
      pairs = true;
    } else {
      keys.sort();
      return 'collision_fallback';
    }
  }
  if (exact && spill === -1 && low === 0) {
    words.set(packed);
    return 'placed';
  }
  let out = 0;
  for (let b = 0; b < bins; b++) {
    if (!size[b]) continue;
    const k = (exact ? 2 : 4) * b, l = packed[k], h = packed[k + 1];
    if (size[b] === 1 && b !== spill) {
      words[out + low] = l;
      words[out + high] = h;
      out += 2;
      continue;
    }
    const l2 = exact ? spillL : packed[k + 2], h2 = exact ? spillH : packed[k + 3];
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
  return spill !== -1 ? 'repaired' : pairs ? 'pairs' : 'placed';
}
export function histogram(keys) {
  if (keys.length < 2) return 'trivial';
  const {words, lh, ll, lo, span} = inspect(keys), w = span / BigInt(keys.length) + 1n;
  const narrow = span < 1n << 52n, sw = Number(w), bins = Number(span / w) + 1;
  const position = p => narrow ?
      Math.floor(((words[p + high] - lh) * BASE + (words[p + low] - ll)) / sw) :
      Number((keys[p / 2] - lo) / w);
  const end = new Float64Array(bins), buffer = new Uint32Array(words.length);
  for (let p = 0; p < words.length; p += 2) end[position(p)]++;
  let prefix = 0;
  for (let b = 0; b < bins; b++) {
    const c = end[b];
    end[b] = prefix;
    prefix += c;
  }
  for (let p = 0; p < words.length; p += 2) {
    const b = position(p), dst = 2 * end[b]++;
    buffer[dst] = words[p];
    buffer[dst + 1] = words[p + 1];
  }
  const integers = new BigUint64Array(buffer.buffer);
  let start = 0;
  for (let b = 0; b < bins; b++) {
    const finish = end[b];
    if (finish - start === 2) {
      const p = 2 * start, h = buffer[p + high], l = buffer[p + low], h2 = buffer[p + 2 + high],
            l2 = buffer[p + 2 + low];
      if (h > h2 || (h === h2 && l > l2)) {
        buffer[p + high] = h2;
        buffer[p + low] = l2;
        buffer[p + 2 + high] = h;
        buffer[p + 2 + low] = l;
      }
    } else if (finish - start > 2)
      integers.subarray(start, finish).sort();
    start = finish;
  }
  words.set(buffer);
  return 'histogram';
}
export function progression(keys) {
  if (keys.length < 2) return 'trivial';
  const {words, lh, ll, lo, span} = inspect(keys);
  if (!span) return 'constant';
  const n = keys.length, den = BigInt(n - 1);
  if (span % den !== 0n) {
    keys.sort();
    return 'native';
  }
  const step = span / den, small = span < (1n << 52n), sw = Number(step),
        seen = new Uint8Array(n);
  for (let p = 0; p < words.length; p += 2) {
    let q;
    if (small) {
      q = ((words[p + high] - lh) * BASE + (words[p + low] - ll)) / sw;
      if (!Number.isInteger(q)) {
        keys.sort();
        return 'native';
      }
    } else {
      const d = keys[p / 2] - lo;
      if (d % step !== 0n) {
        keys.sort();
        return 'native';
      }
      q = Number(d / step);
    }
    if (seen[q]) {
      keys.sort();
      return 'native';
    }
    seen[q] = 1;
  }
  const stepH = Number(step >> 32n), stepL = Number(step & 0xffffffffn);
  let h = lh, l = ll;
  for (let p = 0; p < words.length; p += 2) {
    words[p + high] = h;
    words[p + low] = l;
    const next = l + stepL;
    l = next >>> 0;
    h = (h + stepH + (next >= BASE ? 1 : 0)) >>> 0;
  }
  return 'progression';
}
