# Mean-Width Pair Sort in JavaScript

[Algorithm guide](../README.md) · [Research paper](../Mean-Width-Pair-Sort.pdf)

## Overview and API

`sort(keys)` sorts a `BigUint64Array` in place and returns `trivial`, `placed`, `pairs`, or `collision_fallback`. Use BigInt literals for exact 64-bit keys. The implementation works on subarrays, including views with a nonzero byte offset. A second source export, `sortBigIntReference`, provides an independent implementation of the same mapping. This research port missed the held-out qualification rule at both real timestamp sizes.

## Source usage

From the JavaScript directory, run the following example. It uses the exact unsigned maximum and retains both copies of 8.

```sh
node --input-type=module -e '
import {sort} from "./index.mjs";
import assert from "node:assert/strict";
const keys = new BigUint64Array([2n**64n-1n, 8n, 0n, 8n]);
sort(keys);
assert.deepEqual([...keys], [0n, 8n, 8n, 2n**64n-1n]);'
```

## Local package usage

From a consumer project, install the local package directory.

```sh
npm install --offline --no-audit --no-fund /absolute/path/to/algorithms/sorting/mean-width-pair-sort/javascript
node --input-type=module -e 'import {sort} from "mean-width-pair-sort"; const a=new BigUint64Array([8n,0n]); sort(a); if (a[0] !== 0n) throw Error("sort failed");'
```

## Tests

Run the built-in Node test runner from this directory. The tests verify 9,331 arrays and 1,764 address-cutover cases, including unsigned endpoints and subarray bounds.

```sh
node --test test/sort.test.mjs
```

The Node test runner measured 122/122 production lines, 61/62 branch sites and 2/2 functions across the entry point and both implementations. The opposite-endian lane choice was unexecuted on the measured machine. [Coverage data and reproduction](../python/benchmarks/language-expansion/README.md#test-coverage)

## Version and registry

This implementation is available from this repository for source use and local packaging. Its private language release is withheld under the public-workload rule. Across 4 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.173x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [language expansion study](../python/benchmarks/language-expansion/README.md) compares both JavaScript implementations to native sorting, radix, direct counting and fitted-bucket competitors. It includes eight separate million-key correctness cases.
