# Python phase counter

`counter.count(keys, w, c)` accepts a sorted ascending sequence of unsigned 64-bit keys, a positive uint64 width, and a positive capacity. The function returns an exact Python integer and leaves the input untouched. Keys and endpoints use integer arithmetic, including when translated phases would place a key in a negative-numbered bin. The first scan intersects the nonwrapping allowed intervals. The second stores only clipped forbidden intervals from wrapping windows, then sorts and merges those intervals.

From the repository root, using CPython 3.12.

```sh
python3.12 intervals/phase-window-counter/python/test_counter.py
python3 intervals/phase-window-counter/python/benchmarks/fixtures/generate.py
python3 sorting/exact-slot-sort/python/benchmarks/with_timing_lock.py python3.12 intervals/phase-window-counter/python/benchmark.py
```

The test suite checks four methods against direct per-phase binning on 22,876 cases, followed by seven exact large-width cases and three rejected parameter cases. The recorded harness uses CPython 3.12.13 without third-party packages. It verifies fixture hashes, array lengths, sortedness, and equality with a separately computed event-sweep count. One warm-up and four measured repetitions use the shared fixtures. Family order within a repetition and method order within an input are randomized. The timed operation includes method-internal allocation and computation. Input loading and checking the return value are excluded.

The full event sweep builds and sorts signed endpoints for all forbidden intervals. Dense difference accumulates coverage in an array indexed by the phase, up to width 262,144. The integer bitset masks forbidden phases using Python integer operations and popcount. It runs when width ≤262,144 and width × max(1,n−c) ≤2³¹. The direct comparator assigns each key to its translated floor-division bin for each phase and can stop at the first overloaded bin. It runs when width ≤16,384 and width × max(1,n) ≤4,000,000. Both the candidate and full event sweep run on every input. Counts with wide phase domains can exceed 32 bits.

## Recorded result

The candidate had the lowest median of the eligible methods in 8 of 24 family-size cells and beat the full event sweep in 8 of 24. At 32,768 keys with a shared admissible interval, its median was 6.29 ms versus 10.25 ms for the best baseline, the dense difference array. In the dense-exclusion family, the difference array was faster. Cell counts compare four-trial medians and include narrow differences.
