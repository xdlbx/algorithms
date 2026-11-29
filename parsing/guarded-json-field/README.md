# Guarded JSON Field

## What problem does this solve?

A dashboard needs the number of pull-request events in a buffer of JSON logs. A record with top-level `"type":"PullRequestEvent"` counts once. An issue whose comment mentions the same text counts zero. Building a Ruby object for every actor, comment and payload can cost more than reading the one field the dashboard needs.

## Performance comparisons

**Research only. The Ruby implementation failed independent confirmation.** On Apple M1 Pro, the eleven-digit guard saved time on a March GH Archive hour and cost time on an October hour. The event keys stayed in the same order. The IDs changed from eleven digits to ten, so every October row took the fallback. The same-scanner general field walker won 220 of the 288 October rounds. [General walker](ruby/ext/lookup.hpp) · [ARM64 line scanner](ruby/ext/refined.cpp) · [Measured ID widths](ruby/benchmarks/replication/opening-widths.json)

| CRuby 4.0.6 mode | March discovery, eleven-digit IDs | October confirmation, ten-digit IDs |
|---|---:|---:|
| Interpreter | 9.7–10.0% less time | 4.8–5.5% more time |
| YJIT | 10.0–10.7% less time | 4.5–5.7% more time |

Each range spans two fresh processes. Each process measured 72 paired rounds across eight groups of 4,096 records. The comparator was the fastest of twelve complete controls in each round, including two native NOSJ JSON Pointer implementations, simdjson On-Demand, RapidJSON SAX, Sparser, Ruby JSON and same-scanner walkers. Every March group passed the clock-resolution-adjusted speed gate. Every October group failed it. The eight groups within each hour describe variation within that sample. [Frozen protocol](ruby/benchmarks/REPLICATION.md) · [March results](ruby/benchmarks/replication/march-summary.json) · [October results](ruby/benchmarks/replication/october-summary.json)

![The eleven-digit guard saved about 10 percent in all four March workers and used about 5 percent more time in all four October workers](ruby/benchmarks/replication/comparison.svg)

## How it works

The counter recognizes an opening with an eleven-digit ASCII `id` followed immediately by an unescaped `type` string of at most 64 bytes. Other layouts use an exact decoded-field lookup. Each input object must be valid and contain at most one decoded top-level `type`. The ARM64 implementation checks 64 bytes at a time for newlines, then enumerates every LF in positive blocks. For a fixed query, time is linear in buffer size. Fallback scratch space grows with the longest key or candidate value decoded.

Lean proves the eight-byte packed digit test for every 64-bit word, the decoded-field count, all line boundaries produced by the four-vector scanner model, and the final unterminated record span. Differential tests connect these models to native code and exercise CRLF, each of the 64 LF positions, escapes, Unicode, deep nesting and unsupported ID widths. [Lean proof](GuardedJSONField.lean) · [Minitest](ruby/test/guarded_json_test.rb) · [RSpec](ruby/spec/event_dashboard_spec.rb)

## Release decision and follow-up

The first February guard used 4.7–6.0% less time and its ARM64 refinement used 7.9–9.5% less. Both missed their preregistered 10% threshold. The later March–October study gave the unchanged ARM64 guard a fresh test under the strict-improvement rule. October closed that version. The previously reserved August hour remains untimed. [February comparison](ruby/benchmarks/comparison.svg) · [Original results](ruby/benchmarks/discovery-summary.json) · [February refinement](ruby/benchmarks/refinement-summary.json)

A prototype accepting either ID width saved 12.0–12.4% on the observed October rows against four same-scanner alternatives. It cost 0.6–1.3% in March, where the original fixed-width guard was usually fastest. The combined claim failed its diagnostic gate. A future design would have to avoid that eleven-digit overhead and establish its results on unseen inputs. [Diagnostic plan](ruby/benchmarks/DUAL_WIDTH.md) · [March diagnostic](ruby/benchmarks/dual-width/march-summary.json) · [October diagnostic](ruby/benchmarks/dual-width/october-summary.json) · [Refinement log](ruby/benchmarks/REFINEMENT_LOG.md)

[Ruby source and usage](ruby/) · [Paper](Guarded-JSON-Field.pdf) · [Reproduction](ruby/benchmarks/) · [CC0 reuse](../../README.md#reuse)
