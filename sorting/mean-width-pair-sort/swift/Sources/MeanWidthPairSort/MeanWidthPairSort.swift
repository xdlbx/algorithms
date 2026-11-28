/// Sorts unsigned keys in place. The return value records the route for the experiment.
public func meanWidthPairSort(_ keys: inout [UInt64]) -> String {
    guard keys.count >= 2 else { return "trivial" }
    var lo = keys[0], hi = lo
    for x in keys { lo = min(lo, x); hi = max(hi, x) }
    let width = (hi - lo) / UInt64(keys.count) + 1
    let bins = Int((hi - lo) / width) + 1
    var first = [UInt64](repeating: 0, count: bins)
    var second = first
    var size = [UInt8](repeating: 0, count: bins)
    var paired = false
    for x in keys {
        let b = Int((x - lo) / width)
        switch size[b] {
        case 0:
            first[b] = x
            size[b] = 1
        case 1:
            second[b] = x
            size[b] = 2
            paired = true
        default:
            keys.sort()
            return "collision_fallback"
        }
    }
    var out = 0
    for b in size.indices {
        if size[b] == 1 {
            keys[out] = first[b]
            out += 1
        } else if size[b] == 2 {
            let x = first[b], y = second[b]
            keys[out] = min(x,y)
            keys[out + 1] = max(x,y)
            out += 2
        }
    }
    return paired ? "pairs" : "placed"
}
