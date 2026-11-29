# Guarded JSON Field in Ruby

**Research only.** Use this prototype to reproduce a comparison of Ruby-callable JSON counters. [Problem and example](../README.md#what-problem-does-this-solve) · [Performance measurements](../README.md#performance-comparisons)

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

The example prints 1. Pass valid UTF-8 JSON objects separated by LF, optionally CRLF or an unterminated final object. Each object must have at most one decoded top-level key named `type`. Pass a decoded UTF-8 query string. See the [benchmark guide](benchmarks/README.md) for the ARM64 refinement and test commands.

## Version and registry

No RubyGem or language release has qualified. Pin a repository commit to reproduce the research.
