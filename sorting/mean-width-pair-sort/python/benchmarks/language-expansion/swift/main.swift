import Foundation

func run(_ method: String, _ keys: inout [UInt64]) -> String {
    switch method {
    case "mean-width-pair-sort": return meanWidthPairSort(&keys)
    case "native": keys.sort(); return "native"
    case "byte-radix": return byteRadix(&keys)
    case "count-or-native": return countOrNative(&keys)
    case "exact-slot", "one-spill", "twin-bucket", "any-spacing": return gridSibling(&keys,method)
    case "fitted-histogram": return fittedHistogram(&keys)
    case "verified-progression": return verifiedProgression(&keys)
    default: fatalError("unknown method")
    }
}
func selfTest() {
    let methods = ["mean-width-pair-sort","native","byte-radix","count-or-native","exact-slot","one-spill","twin-bucket","any-spacing","fitted-histogram","verified-progression"]
    let alphabet: [UInt64] = [0,1,UInt64(Int64.max),UInt64(Int64.max)+1,UInt64.max-1,UInt64.max]
    func visit(_ prefix: [UInt64]) {
        let expected = prefix.sorted()
        for method in methods {
            var actual = prefix
            _ = run(method,&actual)
            precondition(actual == expected)
        }
        if prefix.count < 5 {
            for x in alphabet { visit(prefix+[x]) }
        }
    }
    visit([])
    var adversary: [UInt64] = [100,2,1,0]
    precondition(meanWidthPairSort(&adversary) == "collision_fallback" && adversary == [0,1,2,100])
    var pair: [UInt64] = [11,0,10]
    precondition(meanWidthPairSort(&pair) == "pairs" && pair == [0,10,11])
}

selfTest()
if CommandLine.arguments.count == 3 {
    let root = URL(fileURLWithPath: CommandLine.arguments[2], isDirectory:true)
    let schedule = try String(contentsOfFile: CommandLine.arguments[1],encoding:.utf8)
    print("language,family,n,rep,method,order,elapsed_ns,route")
    for line in schedule.split(separator:"\n").dropFirst() {
        let c = line.split(separator:",").map(String.init)
        let n = Int(c[1])!
        let bytes = try Data(contentsOf:root.appendingPathComponent(c[3]))
        precondition(bytes.count == n * 8)
        var original = [UInt64](repeating:0,count:n)
        _ = original.withUnsafeMutableBytes { bytes.copyBytes(to:$0) }
        if UInt64(littleEndian: 1) != 1 {
            for i in original.indices { original[i] = UInt64(littleEndian:original[i]) }
        }
        let expected = original.sorted()
        for (order,sub) in c[5].split(separator:"|").enumerated() {
            var keys = [UInt64](repeating:0,count:n)
            keys.withUnsafeMutableBufferPointer { dst in
                original.withUnsafeBufferPointer { src in
                    dst.baseAddress!.update(from:src.baseAddress!,count:n)
                }
            }
            let method = String(sub)
            let start = DispatchTime.now().uptimeNanoseconds
            let route = run(method,&keys)
            let elapsed = DispatchTime.now().uptimeNanoseconds - start
            precondition(keys == expected)
            print("Swift,\(c[0]),\(n),\(c[2]),\(method),\(order),\(elapsed),\(route)")
        }
    }
}
