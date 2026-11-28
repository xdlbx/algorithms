# C# package validation

The public type is `Algorithms.Sorting.ExactSlotSort` in the package `Algorithms.Sorting.ExactSlotSort`, version `0.1.0-research.1` for `net10.0`. The library has zero runtime package dependencies. Both entries sort a mutable `ulong[]` in ascending unsigned order and retain every duplicate. `SortWithRoute` reports `Trivial`, `Placed`, `RangeFallback` or `CollisionFallback`. `Sort` delegates to that method and returns true precisely for `Placed`. Empty and singleton arrays report `Trivial`. A null reference raises `ArgumentNullException`. An ordinary consumer can call either method directly.

```csharp
using Algorithms.Sorting;

ulong[] keys = [ulong.MaxValue, 0];
ExactSlotRoute route = ExactSlotSort.SortWithRoute(keys);
// keys contains 0 and UInt64.MaxValue. route == ExactSlotRoute.Placed.
```

## Source and coverage results

The eight xUnit test cases passed on .NET SDK 10.0.404 and runtime 10.0.15 on macOS arm64. Across the cases, both entries sorted 11,052 input arrays each, including 10,922 exhaustive low- and high-word sequences and three 1,048,576-element checks. Each entry also rejected a null reference. For the ordinary differential cases, a sorted dictionary provided the complete expected key sequence and an independent arbitrary-precision calculation predicted the route. This covers duplicate keys, absolute dyadic alignment, a 63-bit shift, signed-bit transitions, reversed and skewed data, binary decoding in either byte order and power-of-two length boundaries. Every element in each million-key case was checked against its closed-form expected value. [Source tests](unit/SortTests.cs)

Coverlet 6.0.4 measured **26/26 executable source lines** and **10/10 instrumented branch outcomes** in the Release library. These counts describe the two sort methods. The compiler emits the Boolean route comparison without a conditional branch, so the tests also check its true and false values directly. [Line and branch counts](coverage.cobertura.xml)

The XML retains the collector's counts and uses a checkout-relative path for the source. The managed consumer ran with a fresh package cache and the local feed as its only restore source. A second consumer compiled to an `osx-arm64` Native AOT executable and passed the same five examples using the same package. The native publish downloaded Microsoft's runtime and compiler packs separately. The local JIT and AOT caches both contained the tested ZIP with SHA-256 `0545163797d6fe166034f9b9c7992ff25042f1459d0be158ef0b43e4008d7751`. The tested [production source](../src/ExactSlotSort.cs) had SHA-256 `3b238ee5f964401f148df7ae0c07d764ee515d31c5fa16ccf96a3fab1e1bc541`. The local prerelease was built in a working tree, so the NuGet repository revision records its base commit. [Installed consumer](consumer/Program.cs)

## Package licensing metadata

The measured `0.1.0-research.1` archive predates the repository’s CC0 dedication. Its digest above identifies the exact archive used in the tests and study. The dedication covers the original code in that archive. A fresh local build now writes `CC0-1.0` into the NuGet license-expression field. Its package metadata and archive digest will therefore differ. [Repository license](../../../../LICENSE)

## Reproduce

From `sorting/exact-slot-sort/csharp`, with a .NET 10 SDK on PATH, run the tests and pack a local feed. The first source/test restore downloads validation tooling from NuGet. Set `out` to a new scratch directory.

```sh
out=$(mktemp -d)
export DOTNET_CLI_HOME="$out/cli" NUGET_PACKAGES="$out/build-packages"
dotnet test tests/unit/ExactSlotSort.Tests.csproj -c Release \
  --artifacts-path "$out/artifacts" --collect:"XPlat Code Coverage" \
  --results-directory "$out/coverage"
dotnet pack src/Algorithms.Sorting.ExactSlotSort.csproj -c Release \
  --artifacts-path "$out/artifacts" -o "$out/feed"
```

Copy the consumer away from the source tree and install the exact version into a new cache. The consumer's project references the local package by its ID and version.

```sh
mkdir -p "$out/consumer"
cp tests/consumer/*.cs tests/consumer/*.csproj "$out/consumer/"
export NUGET_PACKAGES="$out/installed-packages"
dotnet restore "$out/consumer/Consumer.csproj" --source "$out/feed"
dotnet run --project "$out/consumer/Consumer.csproj" -c Release --no-restore
```

To exercise the same package in a native executable on an Apple Silicon Mac with command-line build tools, run the following commands. Use an appropriate supported runtime identifier and toolchain to investigate another platform.

```sh
dotnet publish "$out/consumer/Consumer.csproj" -c Release -r osx-arm64 \
  -p:PublishAot=true --source "$out/feed" --source https://api.nuget.org/v3/index.json \
  -o "$out/native"
"$out/native/Consumer"
```
