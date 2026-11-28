# Does the PyPy 900-second result replicate?

The earlier ordinary-list screen found that Rank Raster took 0.841 and 0.832 times the original Python frequency histogram's time on two yellow-taxi dates. More than one method, width and runtime was examined in that screen. This follow-up fixes the original public Python function, ordinary lists and 900-second windows before timing two further months. [Earlier result and method inventory](../bindings/)

## Population and input

Use the first 32,768 sorted yellow-taxi pickup seconds at or after 07:00 on March and September 2019 dates 02, 05, 08, 11, 14, 17, 20 and 23. March is discovery and September is confirmation. Keep ties. The input and full output use the [original corpus contract](../corpus/PLAN.md). Record short or unavailable dates without replacing them. Only eight complete dates in each month can qualify. Pin the source files and samples, and check every full profile with the three established occupancy oracles. These are independent public trip records used for a study-defined question. [NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page)

## Comparisons

Compare the unchanged pure Python Rank Raster API to four predeclared sets of contenders, always starting with the same ordinary list and returning a new list of integer pairs.

* **Original histogram** repeats the exact two-day comparison.
* **Python source** selects the fastest applicable independent Python implementation on each date. It includes the original frequency histogram, sparse and folded sweeps, previous Peak Pair, a sliding frequency window, fused frequency/cumulative counts, sorted-boundary searches and two methods that prune bin pairs. Standard-library routines may be implemented in the runtime.
* **Independent implementations** also admits the existing same-wrapper native frequency, banked, interleaved, sorted-merge and chronological competitors, with applicable NumPy methods. Same-mechanism rank-overwrite variants are excluded from this column.
* **All implementations** also admits the native Rank Raster sibling and NumPy run-end rank overwrite when available. Every native contender pays its input and output conversion costs. No API receives an index or prepacked copy of the list.

## Measurements and interpretation

Run PyPy 8.0.1 with its JIT enabled, the identical executable with `--jit off`, and CPython 3.12.13 with NumPy. PyPy's installed environment has no NumPy. The PyPI file index listed no macOS arm64 PyPy 3.12 wheel at registration. Numeric array and prepacked-input contracts are outside this follow-up. Record exact runtime, compiler, initial process startup, module loading and warmup separately.

Use two fresh processes per runtime and month on the same Apple M1 Pro. The worker identities A and B identify two repetitions on each of the eight dates. Run workers serially. Warm every method on separate synthetic lists, with duplicates and the target width. In each worker use three independently shuffled rounds over dates and contenders. Measure elapsed time inside the public call loop with output allocation, ordinary-list conversion, and an independent full-result comparison after each timed invocation. Require at least three calls and 3 milliseconds of aggregate call time per method/date/round, capped at 100 calls. Separate timer reads exclude output checking. Record the full canonical profile, elapsed nanoseconds, calls, input identity and schedule position.

For each method and date, use the median of its three batch means. Divide the candidate time by that date's fastest competitor in each set. Summarize medians over eight distinct dates per month and worker. Display the original one-contender comparison separately. A release requires every paired date to favor the candidate and a median ratio at most 0.90 in each of the four independent-implementation arms for the claimed runtime. Report the all-implementation sensitivity, JIT-off and CPython results even when they reverse a conclusion. A win against a single comparator cannot establish a release. Check the native baseline applicability and packaging before any promotion. Report uncertainty as dispersion across dates and repeated workers, and identify the host, hardware, runtime and list limits.
