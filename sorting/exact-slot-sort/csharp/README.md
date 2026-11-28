# Exact Slot Sort in C#

[![CC0 1.0 Universal for original work](../python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../python/paper/badges/native-platforms.svg)](../python/release/platforms/matrix.md#exact-slot-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only.** On one million uniform PBBS keys (.NET 10 JIT, discovery worker A), Exact Slot Sort was slower than 11-bit LSD radix sort (**61.51&nbsp;ms** versus **4.39&nbsp;ms**). The three .NET modes won 11 of 12 comparisons on constructed jittered slots and 0 of 72 on public inputs. [Tested implementation](benchmarks/Controls.cs) · [Measured times](benchmarks/results/primary.csv)
<!-- /performance-verdict -->

For a parallel file comparison, `ExactSlotSort.SortWithRoute(keys)` can put the first differing byte of each consecutive aligned block back in file order. The offsets `[27, 3, 17, 12]` occupy four different 8-byte blocks and sort to `[3, 12, 17, 27]` by direct placement. [Why one offset per block helps](../README.md#what-problem-does-this-solve)

[Source example](#source-usage) · [Install from GitHub](#install-from-github) · [Study](../README.md) · [Paper](../Exact-Slot-Sort.pdf) · [Free reuse (CC0)](../../../README.md#reuse)

## Overview and API

Use this research implementation to sort a mutable array of unsigned 64-bit keys. It needs .NET 10 or later and has no runtime package dependencies. Both methods reorder the original array in ascending order, including duplicates. An empty or singleton array takes the trivial path. A null array raises `ArgumentNullException`.

~~~csharp
using Algorithms.Sorting;

ulong[] keys = [19, 0, 10, 25];
ExactSlotRoute route = ExactSlotSort.SortWithRoute(keys);
Console.WriteLine(string.Join(", ", keys));  // 0, 10, 19, 25
Console.WriteLine(route);                    // Placed
~~~

`SortWithRoute` also distinguishes `RangeFallback` and `CollisionFallback`. Both use `Array.Sort` and produce a complete sort. The shorter `ExactSlotSort.Sort(keys)` returns true when slot placement succeeds.

## Source usage

Copy [ExactSlotSort.cs](src/ExactSlotSort.cs) into a .NET 10 project and use the example above.

<details>
<summary>Build a standalone console example</summary>

~~~sh
app=$(mktemp -d)
dotnet new console -f net10.0 -o "$app"
cp src/ExactSlotSort.cs "$app/"
cat > "$app/Program.cs" <<'CS'
using Algorithms.Sorting;
ulong[] keys = [19, 0, 10, 25];
if (!ExactSlotSort.Sort(keys) || !keys.SequenceEqual(new ulong[] { 0, 10, 19, 25 }))
    throw new Exception("Unexpected placement or output.");
Console.WriteLine(string.Join(", ", keys));
CS
dotnet run --project "$app"
~~~

</details>

### Install from GitHub

<details>
<summary>MSBuild targets and consumer example</summary>

To compile the pinned GitHub source into a .NET 10 console app, put this `Directory.Build.targets` beside its `.csproj`. If the app already has this file, add the elements inside its existing `<Project>`. MSBuild downloads the file once per build directory and checks its SHA-256 before compilation.

~~~xml
<Project>
  <PropertyGroup>
    <ExactSlotCommit>7d0fbc028d0c8607f3c45bdff8980532f45ac1fb</ExactSlotCommit>
    <ExactSlotDir>$(IntermediateOutputPath)github/$(ExactSlotCommit)/</ExactSlotDir>
  </PropertyGroup>
  <ItemGroup>
    <Using Include="System" Condition="'$(ImplicitUsings)' != 'enable' and '$(ImplicitUsings)' != 'true'" />
    <Compile Include="$(ExactSlotDir)ExactSlotSort.cs" Link="ExactSlotSort.cs" />
  </ItemGroup>
  <Target Name="FetchPinnedExactSlotSort" BeforeTargets="CoreCompile">
    <DownloadFile Condition="!Exists('$(ExactSlotDir)ExactSlotSort.cs')"
                  SourceUrl="https://raw.githubusercontent.com/xdlbx/algorithms/$(ExactSlotCommit)/sorting/exact-slot-sort/csharp/src/ExactSlotSort.cs"
                  DestinationFolder="$(ExactSlotDir)" DestinationFileName="ExactSlotSort.cs" />
    <VerifyFileHash File="$(ExactSlotDir)ExactSlotSort.cs" Algorithm="SHA256"
                    Hash="3B238EE5F964401F148DF7AE0C07D764EE515D31C5FA16CCF96A3FAB1E1BC541" />
  </Target>
</Project>
~~~

With implicit usings enabled, save this as `Program.cs` and run `dotnet run -c Release`. The first build needs internet access to GitHub. The example prints `CollisionFallback` after checking the full array.

~~~csharp
using Algorithms.Sorting;
ulong[] keys = [ulong.MaxValue, 8, 0, 8];
var route = ExactSlotSort.SortWithRoute(keys);
if (!keys.SequenceEqual(new ulong[] { 0, 8, 8, ulong.MaxValue }))
    throw new Exception("Unexpected sort result.");
Console.WriteLine(route);
~~~

The GitHub dependency uses MSBuild source inclusion. For projects that require a NuGet `PackageReference`, the local-feed procedure below builds the package. [Pinned C# source](https://github.com/xdlbx/algorithms/blob/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/exact-slot-sort/csharp/src/ExactSlotSort.cs)

</details>

## Local package usage

<details>
<summary>Pack and install through a local NuGet feed</summary>

Build the local NuGet package, then install it into the example consumer. The consumer's project file requests exactly `0.1.0-research.1`.

~~~sh
scratch=$(mktemp -d)
dotnet pack src/Algorithms.Sorting.ExactSlotSort.csproj -c Release \
  --artifacts-path "$scratch/build" -o "$scratch/feed"
mkdir "$scratch/app"
cp tests/consumer/Consumer.csproj tests/consumer/Program.cs "$scratch/app/"
NUGET_PACKAGES="$scratch/cache" dotnet restore "$scratch/app/Consumer.csproj" --source "$scratch/feed"
NUGET_PACKAGES="$scratch/cache" dotnet run --no-restore -c Release --project "$scratch/app/Consumer.csproj"
~~~

</details>

## Tests

Run `dotnet test tests/unit/ExactSlotSort.Tests.csproj -c Release`. Both public methods passed 11,052 input-and-route checks apiece. Coverlet counted 26/26 executable lines and 10/10 branch outcomes in the sorting implementation. Separate tests exercised fresh installed consumers, unsigned boundaries, 100-byte records with equal keys, and three million-element routes. [Tests and coverage](tests/VALIDATION.md) · [Full public benchmark and 10-million-key checks](benchmarks/)

## Version and registry

The local research package is `Algorithms.Sorting.ExactSlotSort`, version `0.1.0-research.1`. The public-workload result was 0/4 qualifying .NET 10 JIT comparisons. The repository supplies the source for local use. To reproduce the measured package, use the premeasurement commit in the build guide. [Results, chart and version decision](benchmarks/) · [Build the measured driver](benchmarks/BUILD.md)
