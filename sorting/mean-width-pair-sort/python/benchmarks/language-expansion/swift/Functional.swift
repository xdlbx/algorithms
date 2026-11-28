import Foundation

@main
struct Functional {
    static func readWords(_ url: URL, _ n: Int) throws -> [UInt64] {
        let raw = try Data(contentsOf: url)
        precondition(raw.count == n * 8)
        var words = [UInt64](repeating: 0, count: n)
        _ = words.withUnsafeMutableBytes { raw.copyBytes(to: $0) }
        if UInt64(littleEndian: 1) != 1 {
            for i in words.indices { words[i] = UInt64(littleEndian: words[i]) }
        }
        return words
    }
    static func main() throws {
        let dir = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory:true)
        let records = try String(contentsOf: dir.appendingPathComponent("manifest.csv"), encoding:.utf8)
        print("language,method,family,n,route,verified_words")
        for row in records.split(separator:"\n").dropFirst() {
            let fields=row.split(separator:",").map(String.init)
            let n=Int(fields[1])!
            var keys = try readWords(dir.appendingPathComponent(fields[2]), n)
            let expected = try readWords(dir.appendingPathComponent(fields[3]), n)
            let route = meanWidthPairSort(&keys)
            precondition(keys == expected)
            print("Swift,mean-width-pair-sort,\(fields[0]),\(n),\(route),\(n)")
        }
    }
}
