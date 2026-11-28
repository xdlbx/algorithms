/// Stable LSD byte passes, skipping bytes constant across the input.
func byteRadix(_ keys: inout [UInt64]) -> String {
    guard let first = keys.first, keys.count > 1 else { return "radix" }
    var changing: UInt64 = 0
    for x in keys { changing |= x ^ first }
    guard changing != 0 else { return "radix" }
    var buffer = [UInt64](repeating: 0, count: keys.count)
    for shift in stride(from: 0, to: 64, by: 8) where (changing >> shift) & 255 != 0 {
        var ends = [Int](repeating: 0, count: 256)
        for x in keys { ends[Int(x >> shift & 255)] += 1 }
        var prefix = 0
        for d in ends.indices {
            let n = ends[d]
            ends[d] = prefix
            prefix += n
        }
        for x in keys {
            let d = Int(x >> shift & 255)
            buffer[ends[d]] = x
            ends[d] += 1
        }
        swap(&keys,&buffer)
    }
    return "radix"
}

/// Direct-address counting when the span fits within four counters per item.
func countOrNative(_ keys: inout [UInt64]) -> String {
    guard let first = keys.first, keys.count > 1 else { return "trivial" }
    var lo = first, hi = first
    for x in keys { lo = min(lo,x); hi = max(hi,x) }
    let cap = UInt64(keys.count) > UInt64.max / 4 ? UInt64.max : UInt64(keys.count)*4
    guard hi-lo < min(cap, UInt64(Int.max)) else { keys.sort(); return "native" }
    var freq = [Int](repeating: 0, count: Int(hi-lo)+1)
    for x in keys { freq[Int(x-lo)] += 1 }
    var i = 0
    for b in freq.indices {
        for _ in 0..<freq[b] { keys[i] = lo + UInt64(b); i += 1 }
    }
    return "count"
}
