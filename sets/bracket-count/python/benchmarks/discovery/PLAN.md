# Bracket Count discovery preregistration

## Question

Can a native range certificate reduce **one-shot exact intersection cardinality** for two ordinary, already sorted and distinct packed 32-bit unsigned integer arrays on one CPython host? Bracket Count returns a scalar and preserves both inputs. This pilot investigates a combination of established operations. It does not establish priority, universal sorting speed, or performance on indexed inputs.

## Algorithm frozen before timing

Reject empty operands and disjoint endpoint ranges. Clip each sorted input to the common closed key envelope with lower and upper bound searches, omitting searches at already aligned endpoints. Empty clipped ranges contribute zero. For a nonempty clipped operand of length m with first key f and last key l, distinctness proves that m = 1 + l − f precisely when every integer in [f,l] is present. Then the answer is the other operand's count in [f,l], obtained by bounds if needed. Try the left operand first, then the right. Otherwise use two-pointer merge or exponential/galloping search when the larger remaining length is at least eight times the smaller. Use widened arithmetic for the certificate and the unsigned maximum. Inputs are valid native-endian contiguous uint32 arrays, ascending without duplicates. Validation of inputs is outside the query timing.

## Data frozen before timing

Only the upstream census-income.zip at commit `929d8088817840f43ffaa8592b49373b5a2d43b2` is open. Its 15,625,527 bytes have SHA-256 `dee51384493553b393d0fb50d0d6db9d41c7292dbc54b6a34fd3cfd5413a2326`. Use all 200 text members, ordered by the integer k in census-income.csv{k}.txt. For i=0 to 198, use the overlapping adjacent pair (i,i+1), left and right in that order. Group pairs by 1+floor(8i/199), giving eight consecutive groups. Do not substitute or cull pairs. Publish member sizes/digests, complete oracle counts and group membership without publishing the source coordinates. This is discovery on a single corpus. Earlier access for this plan was limited to source metadata, member names/sizes and the initial 60 bytes of the first member. Weather confirmation remains unopened and unused. [Upstream archive and provenance](https://github.com/RoaringBitmap/real-roaring-datasets/tree/929d8088817840f43ffaa8592b49373b5a2d43b2)

## Required controls

All first-panel methods start from the same two unindexed Python array('I') objects. Native methods call a common C ABI through ctypes; obtaining the two addresses and lengths, conversion at the boundary, and the native count are timed on every call. No materialized intersection is required by the output contract.

| Method ID | Work included |
| --- | --- |
| bracket | Clipping, density certificate, dispatched fallback, as specified above |
| merge | Unconditional conventional scalar two-pointer merge |
| branchless | Scalar merge advancing pointers by comparison results |
| gallop | Matched exponential search over the larger sorted array |
| dispatch | Plain merge/gallop length dispatch at the same threshold |
| clip-dispatch | Same range clipping and dispatch, with the density test removed |
| dense-dispatch | Unclipped density certificate and dispatch, with no clipping before the certificate |
| vector4 | Four-lane native packed equality intersections, advancing sorted blocks by their maxima, scalar tail; label the actual instruction family |
| pyroaring-build | Construct both PyRoaring BitMaps, call intersection_cardinality, and discard the indexes |
| numpy | Construct zero-copy uint32 views, call intersect1d with assume_unique=True, return size and discard the temporary output |
| python-set | Construct two Python sets, take their intersection and return its size |
| pyroaring-prepared | Separate panel using two prebuilt BitMaps; construction is outside this timer and this panel is excluded from the one-shot gate |

The numerical benchmarks compare these specific implementations. A four-lane control is not a search across available SIMD algorithms. [PyRoaring cardinality API](https://pyroaringbitmap.readthedocs.io/en/stable/) · [NumPy intersect1d](https://numpy.org/doc/stable/reference/generated/numpy.intersect1d.html) · [SIMD sorted intersections](https://arxiv.org/abs/1401.6399)

## Measurements and stopping rule

One Apple M1 Pro host, native ARM64 CPython 3.12.13, NumPy 2.5.5, PyRoaring 1.2.0 and Apple clang 17.0.0. Build C++20 at -O3 -DNDEBUG with native CPU targeting. Record exact command. Run exhaustive pairs of the 64 subsets of a six-element unsigned alphabet and additional max-key, empty, dense/disjoint and skewed cases against an independent Python-set oracle before any public timing. Abort on any wrong cardinality. Both workers must additionally check every timed call against the full independently computed scalar reference. Preserve failures.

Use two fresh, serial worker processes and three rounds per worker. Shuffle the 199 fixture indices each round and shuffle all 12 method IDs within each fixture, using separate deterministic worker streams (582013, 582014). Time a single invocation between perf_counter_ns calls, then verify the result outside the timer. Retain each cumulative elapsed total and call count after at least three calls and 0.5 ms of measured calls, capped at 8192 calls. Record batch resolution; an unresolved required method prevents a pass. Array parsing, oracle computation, generating the order, and the separately labeled prepared bitmap setup are outside all timers. Hardware caches are not flushed; repeated calls use the same ordinary inputs. Release the global performance lock only after both workers finish. Record CPU, runtime, clocks, machine settings observable from user space, and the exact kernel/worker sources. Store raw data and a reproducible analyzer. No tuning or additional selection after viewing timings.

For each worker and fixture, take each method's median ns/call across the three rounds. The fastest measured alternative at that fixture is the minimum of all ten one-shot controls, including both ablations. The reported ratio is candidate time divided by that minimum. Comparison groups and the full corpus use medians of the per-fixture ratios. The candidate passes this discovery screen only with complete correct resolved data, an overall ratio at most 0.90 in each worker, and ratios strictly less than 1 in every group in both workers. Report individual wins, losses and ties, the fastest controls and certificate-route counts. Prepared bitmap times are shown separately. A failure closes this pilot and leaves confirmation sealed. A pass permits proposing a separately frozen confirmation; it does not qualify a release.
