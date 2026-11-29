# Guarded JSON Field · Ruby discovery protocol

An event dashboard needs one count from an already decompressed JSON-lines buffer. Can a checked shortcut for a common record opening reduce the total cost of finding line boundaries and comparing a decoded field?

## Contract

One call takes a Ruby string of valid UTF-8 JSON objects separated by LF and a decoded Unicode scalar string. CRLF and a final record without LF are accepted. An empty buffer contains zero objects. At most one decoded top-level key per object may equal `type`. Count objects where its value is a string equal to the query. Count repeated records separately. An absent key, null, number, array, boolean or object contributes zero. Ignore nested occurrences. Escaped spellings of a scalar compare by decoded value, without Unicode normalization. Valid objects and key uniqueness are caller preconditions. Duplicates have no promised result.

## Mechanism and controls

The candidate recognizes the exact opening `{"id":"`, eleven ASCII digits, and `","type":"`. It compares a bounded unescaped value or defers to the exact field walker. A verified value makes the remaining object irrelevant under the uniqueness precondition. The optimization tests the fixed-width fields together and may skip the prefix when locating the line end. A plain control independently walks the same layout byte by byte, discovers the full line and uses the same fallback. Both must reject an escaped or incomplete guard. Unrecognized layouts always reach the decoder.

| Timed Ruby entry | Work included |
|---|---|
| Guarded and plain prefix | Line discovery, exact fallback, query access and scalar return in one native call |
| Ruby JSON | Each line parsed into Ruby objects with the standard JSON extension |
| simdjson On-Demand | Owned padding charged inside the call, batched document stream, decoded key iteration and decoded string comparison |
| RapidJSON SAX | Any key order, decoded key and string callbacks, early termination after resolving the top-level field |
| Sparser search | Pinned upstream raw-search kernel and exact field verification. The union of raw query hits and escape-containing records prevents false negatives. Count the intersection once. Also time the single-pass union filter as an ablation. |

Sparser's released search executes conjunctive filters. Use the fixed one-predicate search for each branch without sampled calibration. Disclose any portability changes and the fixed schedule. The single-pass union gives the same raw-filter idea a direct implementation. Library limits must be handled explicitly before calling any adapter interchangeable. Keep every source dependency outside the repository and pin exact upstream commits.

## Frozen comparison

| Phase | Public hour, UTC | Compressed SHA-256 | Oracle counts by group |
|---|---|---|---|
| Discovery | 2025-02-03 00:00 | `e986bc5d4cedadba20f6d64f8e8fb3b3ff5c17fbaecb5d2a67b7c649bd8a8dbe` | 200, 227, 260, 327, 309, 249, 248, 331 |
| Confirmation | 2025-08-04 00:00 | `87f1c17a56a04f4b6bd8b2f41a342474d71a3a8b94e9db596575da33dc1f249d` | 274, 273, 284, 337, 307, 326, 355, 349 |

Use the first 32,768 records in eight consecutive groups of 4,096, in archive order. Search for `PullRequestEvent`. Independently decode every record and verify decoded-key uniqueness before timing. Record decompression of the sampled prefix separately, with cache state disclosed. Publish aggregate metadata and timing rows only. Loading a group from disk is outside a timed call. No arm receives cached line offsets, a padded buffer, pre-extracted fields, or a parsed query plan.

Run two fresh CRuby processes per mode, with seeds 71821 and 71822, one warm-up per method and group, then nine paired rounds per group. Shuffle group order and method order within round using the worker seed. Time wall-clock nanoseconds around a single returned count. Verify every return. Primary mode is CRuby with JIT off. YJIT is a separate comparison. In each paired round divide candidate time by the fastest applicable control time in that same round. Each worker must independently achieve a median of at most 0.90 over its 72 ratios and a median strictly below 1.00 on every group. Both workers must pass each phase and mode claimed. Report per-group and per-worker ratios. The eight groups partition one hour and measure within-hour variation; they are not independent replications of a population. Confirmation uses the unchanged implementation only after discovery passes in that mode. Abstain from a release if a required control lacks a faithful same-contract run. Short inputs, reordered layouts, escaped keys and values, nested decoys, nonstrings, Unicode, unusual numbers and long records receive untimed correctness checks.

A first loss against the simple prefix control calls for checking guard coverage and cost of scanning to LF. Pursue an alternate scanner only when measurements isolate a plausible source of the missing margin. Keep follow-up comparisons distinct from this frozen discovery.

## Prior work and data

Selective parsing and raw filtering predate this experiment. The research question concerns this Ruby API and its fully checked opening layout. [Mison](https://www.microsoft.com/en-us/research/publication/mison-fast-json-parser-data-analytics/) · [Sparser](https://github.com/stanford-futuredata/sparser/tree/2be82e3d59a4c0e1d39eaf21b116ab2439f4ce7d) · [simdjson streaming](https://github.com/simdjson/simdjson/blob/980f2ad3afb12729157b44ed33d2bac41b67b54b/doc/iterate_many.md) · [RapidJSON SAX](https://github.com/Tencent/rapidjson/blob/297637bc0a0f00dc504dbc1a47ebdaa577f8ae19/doc/sax.md) · [JSON grammar](https://www.rfc-editor.org/rfc/rfc8259) · [GH Archive](https://www.gharchive.org/)
