# Guarded JSON Field in Ruby

**Research only.** The eleven-digit guard saved time on the March sample and took more time in all four October confirmation workers. The same-scanner general walker was fastest most often in October. This source is available for reproducing those results. [Problem and example](../README.md#what-problem-does-this-solve) · [Performance measurements](../README.md#performance-comparisons)

## Source usage

Building the research adapter requires Ruby with Fiddle and JSON, Python 3, Git and a C++17 compiler. The build downloads pinned simdjson, RapidJSON and Sparser sources into the directory you choose. Run these commands from this directory.

~~~sh
cache="$(mktemp -d)"
python3 ext/build.py "$cache"
export GUARDED_JSON_LIBRARY="$cache/guarded_json.so"
ruby -I . -r guarded_json_field -e '
  events = [%q({"type":"PushEvent"}), %q({"type":"PullRequestEvent"})].join("\n")
  puts GuardedJSONField.count_type(events, "PullRequestEvent")
'
~~~

The example prints 1. Pass valid UTF-8 JSON objects separated by LF, optionally CRLF or an unterminated final object. Each object must have at most one decoded top-level key named `type`. Pass a decoded UTF-8 query string. Build the ARM64 refinement, its NOSJ controls and the two-width diagnostic with the benchmark guide. [Reproduction and tests](benchmarks/README.md)

## Version and registry

No RubyGem or language release has qualified. Pin a repository commit to reproduce the research.
