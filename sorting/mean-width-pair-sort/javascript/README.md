# Mean-Width Pair Sort in JavaScript

[![CC0 1.0 Universal for original work](../../exact-slot-sort/python/paper/badges/cc0-1.0.svg)](../../../README.md#reuse) [![Research implementation](../../exact-slot-sort/python/paper/badges/research-source.svg)](../README.md#version-and-installation) [![Native source tests on six platforms](../../exact-slot-sort/python/paper/badges/native-platforms.svg)](../../exact-slot-sort/python/release/platforms/matrix.md#mean-width-pair-sort)

<!-- performance-verdict -->
> [!IMPORTANT]
> **Research only. This implementation was slower on the public benchmark.** For one million uniform CMU PBBS integer keys on an Apple M1 Pro, Mean-Width Pair Sort took **58.79 ms**. The fastest method tested was counting sort with the known key bound at **9.86 ms**. [Tested implementation](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/src/js_port.mjs) · [NIST counting sort](https://xlinux.nist.gov/dads/HTML/countingsort.html) · [Measured times](../../exact-slot-sort/python/benchmarks/public-workloads/pbbs/results/candidate-summary.csv)
<!-- /performance-verdict -->

When a meter reports once a minute at varying seconds, `sort(keys)` can reconstruct the timestamp order from the batch. The times `[180, 61, 297, 58, 165]` use five fitted 48-second buckets and sort to `[58, 61, 165, 180, 297]`. [How meter times fit into five buckets](../README.md#what-problem-does-this-solve)

You can copy every line of our original implementation, modify it, and use or sell it without attribution or permission. [CC0 reuse terms](../../../README.md#reuse)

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

### Install from GitHub

From an npm project, install the Git commit that has this package at its root. npm records the pinned revision in the project manifest and lockfile.

```sh
npm install --save-exact --ignore-scripts --no-audit --no-fund 'mean-width-pair-sort@git+https://github.com/xdlbx/algorithms.git#886c15524303ebfb2098e10849bb79419c48ded4'
node --input-type=module -e '
import assert from "node:assert/strict";
import { sort } from "mean-width-pair-sort";
const keys = new BigUint64Array([2n**64n-1n, 8n, 0n, 8n]);
const route = sort(keys);
assert.deepEqual([...keys], [0n, 8n, 8n, 2n**64n-1n]);
console.log(route);'
```

The example prints `collision_fallback`. This Git package contains the exact JavaScript directory from catalog revision `7d0fbc0`. [Pinned package tree](https://github.com/xdlbx/algorithms/tree/886c15524303ebfb2098e10849bb79419c48ded4) · [Catalog source](https://github.com/xdlbx/algorithms/tree/7d0fbc028d0c8607f3c45bdff8980532f45ac1fb/sorting/mean-width-pair-sort/javascript)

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

This implementation is available from this repository for source use and local packaging. Across 4 PBBS comparisons, the best median fastest-control/candidate time ratio was 0.173x. The public benchmark missed the 10% saving. [Results and reproduction](../../exact-slot-sort/python/benchmarks/public-workloads/)

## Benchmarks

The [language expansion study](../python/benchmarks/language-expansion/README.md) compares both JavaScript implementations to native sorting, radix, direct counting and fitted-bucket competitors. It includes eight separate million-key correctness cases.
