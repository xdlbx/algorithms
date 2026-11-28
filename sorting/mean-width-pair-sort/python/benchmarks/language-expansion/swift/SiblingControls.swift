/// Grid formulas match the corresponding algorithms' C++ reference implementations.
func gridSibling(_ keys: inout [UInt64], _ name: String) -> String {
    guard keys.count > 1 else { return "trivial" }
    var lo = keys[0], hi = lo
    for x in keys { lo = min(lo,x); hi = max(hi,x) }
    let fit = (hi-lo)/UInt64(keys.count)
    let shift = name=="any-spacing" ? 63-(fit+1).leadingZeroBitCount : 64-fit.leadingZeroBitCount
    let origin = lo >> shift
    let bins = Int((hi >> shift)-origin)+1
    if name=="exact-slot" || name=="one-spill" {
        guard bins == keys.count else { keys.sort();return "range_fallback" }
        var values=[UInt64](repeating:0,count:bins), occupied=[Bool](repeating:false,count:bins)
        var spillIndex = -1, spill:UInt64=0
        for x in keys {
            let b=Int((x >> shift)-origin)
            if occupied[b] {
                guard spillIndex == -1 && name=="one-spill" else { keys.sort();return "collision_fallback" }
                spillIndex=b;spill=x
            } else { occupied[b]=true;values[b]=x }
        }
        if spillIndex == -1 { keys=values;return "placed" }
        var out=0
        for b in values.indices where occupied[b] {
            if b==spillIndex { keys[out]=min(values[b],spill);keys[out+1]=max(values[b],spill);out+=2 }
            else { keys[out]=values[b];out+=1 }
        }
        return "repaired"
    }
    var first=[UInt64](repeating:0,count:bins),second=first,size=[UInt8](repeating:0,count:bins)
    var pairs=false
    for x in keys {
        let b=Int((x >> shift)-origin)
        if size[b]==0 {first[b]=x;size[b]=1}
        else if size[b]==1 {second[b]=x;size[b]=2;pairs=true}
        else {keys.sort();return "collision_fallback"}
    }
    var out=0
    for b in size.indices {
        if size[b]==1 {keys[out]=first[b];out+=1}
        else if size[b]==2 {keys[out]=min(first[b],second[b]);keys[out+1]=max(first[b],second[b]);out+=2}
    }
    return pairs ? "pairs" : "placed"
}

/// General endpoint-fitted bucket histogram; order short buckets locally.
func fittedHistogram(_ keys: inout [UInt64]) -> String {
    guard keys.count > 1 else { return "trivial" }
    var lo=keys[0],hi=lo
    for x in keys { lo=min(lo,x);hi=max(hi,x) }
    let w=(hi-lo)/UInt64(keys.count)+1, bins=Int((hi-lo)/w)+1
    var next=[Int](repeating:0,count:bins),buffer=[UInt64](repeating:0,count:keys.count)
    for x in keys { next[Int((x-lo)/w)] += 1 }
    var sum=0
    for b in next.indices {let amount=next[b];next[b]=sum;sum+=amount}
    for x in keys {let b=Int((x-lo)/w);buffer[next[b]]=x;next[b]+=1}
    var start=0
    for end in next {
        if end-start==2 && buffer[start]>buffer[start+1] {buffer.swapAt(start,start+1)}
        else if end-start>2 {buffer[start..<end].sort()}
        start=end
    }
    keys=buffer
    return "histogram"
}

/// Check an arithmetic progression from endpoints + occupancy before synthesizing it.
func verifiedProgression(_ keys: inout [UInt64]) -> String {
    guard keys.count > 1 else { return "trivial" }
    var lo=keys[0],hi=lo
    for x in keys {lo=min(lo,x);hi=max(hi,x)}
    if lo==hi {return "constant"}
    let (step,rem)=(hi-lo).quotientAndRemainder(dividingBy:UInt64(keys.count-1))
    guard rem == 0 else {keys.sort();return "native"}
    var seen=[Bool](repeating:false,count:keys.count)
    for x in keys {
        let (q,r)=(x-lo).quotientAndRemainder(dividingBy:step)
        guard r==0 && !seen[Int(q)] else {keys.sort();return "native"}
        seen[Int(q)]=true
    }
    for i in keys.indices {keys[i]=lo+UInt64(i)*step}
    return "progression"
}
