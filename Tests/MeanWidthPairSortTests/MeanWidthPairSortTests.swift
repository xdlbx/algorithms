import MeanWidthPairSort

@main
struct MeanWidthPairSortChecks {
    static func testFullWordsAndDuplicates() {
        let alphabet: [UInt64] = [0, 1, UInt64(Int64.max), UInt64(Int64.max) + 1, .max - 1, .max]
        func visit(_ words: [UInt64]) {
            var actual = words
            _ = meanWidthPairSort(&actual)
            precondition(actual == words.sorted())
            if words.count < 5 {
                for word in alphabet { visit(words + [word]) }
            }
        }
        visit([])
    }

    static func testRoutes() {
        var empty: [UInt64] = []
        var distinct: [UInt64] = [2, 0, 1]
        var pair: [UInt64] = [11, 0, 10]
        var triple: [UInt64] = [100, 2, 1, 0]
        precondition(meanWidthPairSort(&empty) == "trivial")
        precondition(meanWidthPairSort(&distinct) == "placed")
        precondition(meanWidthPairSort(&pair) == "pairs")
        precondition(meanWidthPairSort(&triple) == "collision_fallback")
        precondition(triple == [0, 1, 2, 100])
    }
    static func main() {
        testFullWordsAndDuplicates()
        testRoutes()
        print("9,331 exhaustive input arrays and explicit routes passed")
    }
}
