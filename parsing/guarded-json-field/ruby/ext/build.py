"""Build the research library outside the repository from pinned source trees."""
import argparse
import pathlib
import subprocess
import sys

PINS = {
    "simdjson": ("https://github.com/simdjson/simdjson", "980f2ad3afb12729157b44ed33d2bac41b67b54b"),
    "rapidjson": ("https://github.com/Tencent/rapidjson", "297637bc0a0f00dc504dbc1a47ebdaa577f8ae19"),
    "sparser": ("https://github.com/stanford-futuredata/sparser", "2be82e3d59a4c0e1d39eaf21b116ab2439f4ce7d"),
}

def run(args):
    subprocess.run(args, check=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=pathlib.Path)
    parser.add_argument("--cxx", default="c++")
    args = parser.parse_args()
    cache = args.cache.resolve()
    cache.mkdir(parents=True, exist_ok=True)
    for name, (url, commit) in PINS.items():
        dest = cache / name
        if not dest.exists():
            run(["git", "init", "-q", str(dest)])
            run(["git", "-C", str(dest), "fetch", "-q", "--depth", "1", url, commit])
            run(["git", "-C", str(dest), "checkout", "-q", "--detach", "FETCH_HEAD"])
        head = subprocess.check_output(["git", "-C", str(dest), "rev-parse", "HEAD"], text=True).strip()
        if head != commit or subprocess.check_output(["git", "-C", str(dest), "status", "--porcelain", "--untracked-files=no"]):
            sys.exit(f"Expected a clean {name} checkout at {commit}")

    # Compile the unmodified released search function, types and limits.
    # The unused upstream optimizer includes x86-only timer and popcount headers.
    header = (cache / "sparser/sparser/sparser.h").read_text()
    types = header[header.index("const int SPARSER_MAX_QUERY_LENGTH"):header.index("typedef struct search_data")]
    search = header[header.index("sparser_stats_t *sparser_search("):header.index("static char *sparser_format_stats")]
    (cache / "sparser_search.hpp").write_text("#define SPARSER_DBG(...) ((void)0)\n" + types + search)
    simd = cache / "simdjson/singleheader"
    src = pathlib.Path(__file__).resolve().parent
    run([args.cxx, "-O3", "-DNDEBUG", "-std=c++17", "-fPIC", "-shared", "-pthread",
         "-o", str(cache / "guarded_json.so"), "-I", str(cache), "-I", str(simd),
         "-I", str(cache / "rapidjson/include"), str(src / "controls.cpp"), str(simd / "simdjson.cpp")])

if __name__ == "__main__":
    main()
