# Reproduce the Exact Slot Sort .NET benchmark

These commands replay the recorded Apple Silicon configuration from a checkout of this repository. Use a POSIX shell, Python 3.12+, Git, curl, make, zlib, Xcode Command Line Tools and OpenMP. The fixture builder can use an existing Homebrew libomp installation or a prefix supplied via `LIBOMP_PREFIX`. Allow several gigabytes for the SDK, packages, compiler and fixtures. The release decision comes from the measured comparisons in the [study plan](PLAN.md).

## Install the pinned SDK and runtime in scratch

Start at the repository root. Keep the same shell for all commands. The .NET 10 SDK includes runtime 10.0.15. A separate .NET 11 runtime runs the same managed assembly. The SHA-512 values below identify the two macOS arm64 archives in Microsoft's release metadata. [SDK 10.0.404 metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/10.0/releases.json) · [Runtime 11.0.0 metadata](https://builds.dotnet.microsoft.com/dotnet/release-metadata/11.0/releases.json)

```sh
set -eu
repo=$(git rev-parse --show-toplevel)
b="$repo/sorting/exact-slot-sort/csharp/benchmarks"
s=$(mktemp -d)
cd "$s"
mkdir sdk10 runtime11 feed
base=https://builds.dotnet.microsoft.com/dotnet
curl -fL --retry 3 "$base/Sdk/10.0.404/dotnet-sdk-10.0.404-osx-arm64.tar.gz" -o sdk.tgz
curl -fL --retry 3 "$base/Runtime/11.0.0/dotnet-runtime-11.0.0-osx-arm64.tar.gz" -o runtime.tgz
shasum -a 512 -c - <<'DIGESTS'
1c9a13f625d0c08f08ef5a53597bababe3d2473527e98db2199210940c69dd5fc599a39a4d7c30ebf297ca2334a81b2f64b9bf05ff99585de9af4a5d85215e96  sdk.tgz
1e09943c0fc580e4781726a9b7264b35e5052c78129619b102b295952f6a87e1805dce85864eda0dd913ab38da47649ba96a8043a638dc0be979685ea6fcc72d  runtime.tgz
DIGESTS
tar -xzf sdk.tgz -C sdk10
tar -xzf runtime.tgz -C runtime11
export DOTNET_ROOT="$s/sdk10" DOTNET_CLI_HOME="$s/cli" NUGET_PACKAGES="$s/packages"
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 PYTHONDONTWRITEBYTECODE=1
dotnet="$DOTNET_ROOT/dotnet"
"$dotnet" --version
"$dotnet" --list-runtimes
"$s/runtime11/dotnet" --list-runtimes
```

## Build and restore the research package

Use the scratch feed for the exact research package ID. Microsoft’s native compiler and linker tasks restore from NuGet.org. The empty package cache and source mapping ensure that both drivers consume this build. The archive contains build and packaging metadata, so independent rebuilds can have different archive hashes. [Package source mapping](https://learn.microsoft.com/en-us/nuget/consume-packages/package-source-mapping) · [Native AOT prerequisites](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/)

```sh
cat > "$s/NuGet.Config" <<'XML'
<configuration>
  <packageSources>
    <clear/>
    <add key="research" value="./feed"/>
    <add key="nuget.org" value="https://api.nuget.org/v3/index.json"/>
  </packageSources>
  <packageSourceMapping>
    <packageSource key="research"><package pattern="Algorithms.Sorting.ExactSlotSort"/></packageSource>
    <packageSource key="nuget.org"><package pattern="Microsoft.*"/><package pattern="runtime.*"/></packageSource>
  </packageSourceMapping>
</configuration>
XML
cfg="-p:RestoreConfigFile=$s/NuGet.Config"
"$dotnet" pack "$b/../src/Algorithms.Sorting.ExactSlotSort.csproj" -c Release \
  --artifacts-path "$s/pack-artifacts" -o "$s/feed" "$cfg"
pkg="$s/feed/Algorithms.Sorting.ExactSlotSort.0.1.0-research.1.nupkg"
"$dotnet" publish "$b/SortingStudy.csproj" -c Release --no-self-contained \
  -p:UseAppHost=false --artifacts-path "$s/jit-artifacts" -o "$s/driver-jit" "$cfg"
"$dotnet" publish "$b/SortingStudy.csproj" -c Release -r osx-arm64 --self-contained true \
  -p:PublishAot=true -p:RuntimeFrameworkVersion=10.0.15 \
  --artifacts-path "$s/aot-artifacts" -o "$s/driver-aot" "$cfg"
```

Check the selected archive against both restores and check the JIT driver’s copy of the package IL. The AOT driver embeds compiled code. Its restore record identifies its package input.

```sh
python3 - "$pkg" "$s" <<'PY'
import base64, hashlib, json, sys, zipfile
from pathlib import Path

pkg, root = map(Path, sys.argv[1:])
name = "Algorithms.Sorting.ExactSlotSort"
key = name + "/0.1.0-research.1"
data = pkg.read_bytes()
digest = base64.b64encode(hashlib.sha512(data).digest()).decode()
with zipfile.ZipFile(pkg) as archive:
    il = archive.read("lib/net10.0/" + name + ".dll")
for mode in ("jit", "aot"):
    assets, = (root / (mode + "-artifacts")).rglob("project.assets.json")
    restored = json.loads(assets.read_text())["libraries"][key]["sha512"]
    if restored != digest:
        raise SystemExit(mode + " restore used a different package")
if (root / "driver-jit" / (name + ".dll")).read_bytes() != il:
    raise SystemExit("JIT output differs from the packaged IL")
print("Package SHA-256", hashlib.sha256(data).hexdigest())
print("Installed IL SHA-256", hashlib.sha256(il).hexdigest())
PY
```

## Build native comparators and regenerate the fixtures

The fixture command builds the pinned CMU PBBS checkout and its ParlayLib submodule, runs NASA NPB IS, and builds Ordinal’s gensort and valsort. Reuse that PBBS checkout for the native controls. The bundled Highway 1.4.0 source archive supplies VQSort. The native build selects host CPU instructions. [Fixture sources and cached-source options](fixtures/README.md) · [Native control build](build_native.sh) · [Highway 1.4.0](https://github.com/google/highway/tree/1.4.0)

```sh
python3 "$b/fixtures/prepare.py" --build "$s/fixture-build" --output "$s/fixtures"
python3 "$b/record_routes.py" "$s/fixtures" --verify
hwy="$repo/sorting/exact-slot-sort/cpp/benchmarks/vq/highway-1.4.0.tar.gz"
printf '%s  %s\n' 36f672ab48ddb3c8555e9e89e16fe400cd7d16c6eb455a1a3d0c146a63ababdc "$hwy" | shasum -a 256 -c -
tar -xzf "$hwy" -C "$s"
sh "$b/build_native.sh" "$s/highway-1.4.0" "$s/fixture-build/pbbs/upstream" "$s/native"
```

## Run and analyze

The runner requires a new output directory. It sets `DOTNET_TieredCompilation=1`, `DOTNET_TieredPGO=1`, `PARLAY_NUM_THREADS=1` and `CSHARP_SORT_NATIVE` for every worker. It locks the timing lane and verifies the loaded runtime version and package IL. Each of the three modes runs one correctness process and two fresh timing processes. It verifies sorted outputs, independently runs valsort on full records and writes the observed build hashes to `raw/build.json`. The analyzer consumes the raw receipts and schedules. [Runner](run.py) · [Schedule](design.py) · [Analysis](analyze.py)

```sh
python3 "$b/run.py" --fixtures "$s/fixtures" \
  --dotnet10 "$s/sdk10/dotnet" --dotnet11 "$s/runtime11/dotnet" \
  --assembly "$s/driver-jit/SortingStudy.dll" --aot "$s/driver-aot/SortingStudy" \
  --library "$s/native/libcsharp_sort_controls.dylib" --package "$pkg" \
  --valsort "$s/fixture-build/gensort/gensort-1.5/valsort" --out "$s/raw"
python3 "$b/analyze.py" --raw "$s/raw" --out "$s/results" --local-rebuild
```

A new build can have different package metadata or binary identities. The local-rebuild flag labels its measurements as a separate replication and retains the same input, worker and comparison checks. To verify the exact published binaries and analyze the archived workers, use `python3 "$b/analyze.py" --raw "$b/raw" --out "$s/archived-results"`. The repository keeps its published summaries in `benchmarks/results/`.
