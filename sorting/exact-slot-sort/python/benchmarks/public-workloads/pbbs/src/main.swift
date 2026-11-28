import Foundation

let arguments = CommandLine.arguments
let family = arguments[3], n = Int(arguments[4])!, rounds = Int(arguments[5])!
func loadKeys(_ path: String) throws -> [UInt64] {
    let bytes = try Data(contentsOf: URL(fileURLWithPath: path), options: .mappedIfSafe)
    precondition(bytes.count == n * 8)
    return bytes.withUnsafeBytes { raw in
        (0..<n).map { UInt64(littleEndian: raw.loadUnaligned(fromByteOffset: $0*8, as: UInt64.self)) }
    }
}
func boundedCount(_ keys: inout [UInt64]) -> String {
    var frequency = [UInt32](repeating: 0, count: n)
    for x in keys { frequency[Int(x)] += 1 }
    var position = 0
    for (value, count) in frequency.enumerated() {
        for _ in 0..<count {
            keys[position] = UInt64(value)
            position += 1
        }
    }
    return "public-domain-bound"
}
typealias Run = (inout [UInt64]) -> String
var methods: [(String, Run)] = [
    ("mean-width-pair-sort", meanWidthPairSort),
    ("swift-array-sort", { a in a.sort(); return "builtin" }),
    ("adaptive-byte-radix", byteRadix),
    ("count-or-native", countOrNative),
    ("pbbs-bounded-count", boundedCount)
]
let input = try loadKeys(arguments[1]), expected = try loadKeys(arguments[2])
var state: UInt64 = 20261128
for rep in 0...rounds {
    for i in stride(from: methods.count-1, through: 1, by: -1) {
        state = state &* 6364136223846793005 &+ 1442695040888963407
        methods.swapAt(i, Int((state >> 32) % UInt64(i+1)))
    }
    for (i, method) in methods.enumerated() {
        var keys = input.withUnsafeBufferPointer { Array($0) }
        // Materialize unique backing storage before timing any competing method.
        keys.withUnsafeMutableBufferPointer { _ in }
        let start = DispatchTime.now().uptimeNanoseconds
        let route = method.1(&keys)
        let elapsed = DispatchTime.now().uptimeNanoseconds - start
        precondition(keys == expected, "full output differs for " + method.0)
        print("swift,\(family),\(n),\(rep),\(i),\(method.0),\(route),\(elapsed),yes")
    }
}
