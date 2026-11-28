// swift-tools-version: 5.7
import PackageDescription

let package = Package(
    name: "MeanWidthPairSort",
    products: [.library(name: "MeanWidthPairSort", targets: ["MeanWidthPairSort"])],
    targets: [
        .target(name: "MeanWidthPairSort"),
        .executableTarget(name: "MeanWidthPairSortChecks", dependencies: ["MeanWidthPairSort"], path: "Tests/MeanWidthPairSortTests")
    ]
)
