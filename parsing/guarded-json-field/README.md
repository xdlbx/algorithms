# Guarded JSON Field

## What problem does this solve?

A dashboard needs the number of pull-request events among millions of JSON log records. A record with top-level `"type":"PullRequestEvent"` counts once, even when another event concerns the same pull request. An issue whose comment mentions `PullRequestEvent` counts zero. Building a Ruby object for every actor, comment and payload can do far more work than this one count requires.

## Performance comparisons

**Research only.** On one February GH Archive hour, the refined Ruby-callable ARM64 counter took **7.9–9.5% less time** than the fastest measured control in paired trials. All four workers missed the **10%** threshold frozen before timing. No August confirmation was run. The fastest alternative in 262 of 288 refined rounds was the plain prefix recognizer using exactly the same ARM64 newline scanner. [Plain recognizer](ruby/ext/guard.hpp) · [Shared newline scanner](ruby/ext/refined.cpp)

![Percentage time saved by the two guarded implementations against the best control in each paired round, for four independent Ruby workers](ruby/benchmarks/comparison.svg)

| Runtime | Original, workers 1 / 2 | ARM64 refinement, workers 1 / 2 |
|---|---:|---:|
| CRuby 4.0.6, YJIT off | 4.7% / 5.7% | 7.9% / 9.4% |
| CRuby 4.0.6, YJIT on | 4.7% / 6.0% | 8.4% / 9.5% |

The sample contained 2,151 matching events in 32,768 records (101.2 MB). Every record had this specific opening layout. Generalization to logs with different field orders, length distributions or escape rates remains unmeasured. Eight consecutive groups describe one hour. The comparisons include Ruby JSON, simdjson On-Demand, RapidJSON SAX, the Sparser raw search with exact verification, a fused raw filter, and independent prefix and general field walkers. [First trial](ruby/benchmarks/discovery-summary.json) · [Refinement](ruby/benchmarks/refinement-summary.json) · [Source and workload](ruby/benchmarks/README.md)

## How it works

When the record begins with `id` containing exactly eleven ASCII digits, immediately followed by an unescaped `type` string of at most 64 bytes, the kernel checks that field and skips the rest of the line. Each object must be valid and contain at most one decoded top-level `type`. Other layouts use a full field lookup. The refinement compares 64 bytes at once to find newline positions and leaves scalar tails to libc. A separate newline-only experiment motivated this change. [Diagnostic and hypotheses](ruby/benchmarks/REFINEMENT.md)

The candidate uses linear time in the buffer size for a fixed query. Its fallback skips nested values without recursion and uses temporary space proportional to the longest key or candidate value it decodes. The Lean proof checks the eight-byte digit test for every possible 64-bit word, proves that the recognized pair of decoded members determines the first top-level field, and lifts this result to counts. The connection from UTF-8 bytes and native parser callbacks to those decoded members is checked by executable tests. Both Ruby modes passed 1,078 differential assertions per mode, and three RSpec dashboard examples passed. [Lean source](GuardedJSONField.lean) · [Minitest](ruby/test/guarded_json_test.rb) · [RSpec](ruby/spec/event_dashboard_spec.rb)

## Release decision and follow-up

Both implementations had worker and group medians below parity in the historical discovery, meeting the later strict-improvement rule retrospectively. The public asset decision requires prospective evidence. Before another timed run, freeze the refined implementation, controls, hashes, grouping and workers for fresh GH Archive hours with different time and traffic profiles. March 8, 2025 at 12:00 UTC and October 15, 2025 at 18:00 UTC are two publicly available candidates. Preserve the previously sealed August hour as an additional independent check. Include same-scanner controls and investigate an exact native Ruby JSON Pointer batch adapter if it can implement decoded keys, escaped strings and the same end-to-end API. Publish all selected hours, including losses. [March archive](https://data.gharchive.org/2025-03-08-12.json.gz) · [October archive](https://data.gharchive.org/2025-10-15-18.json.gz) · [NOSJ Ruby](https://github.com/yaroslav/nosj-ruby)

[Ruby source and usage](ruby/) · [Paper](Guarded-JSON-Field.pdf) · [Reproduction](ruby/benchmarks/) · [CC0 reuse](../../README.md#reuse)
