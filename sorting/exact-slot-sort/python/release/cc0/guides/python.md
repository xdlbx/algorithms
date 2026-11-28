# Python source

**Before adopting a port for speed.** Only Rank Raster Profile in C++ and Rust qualified on the measured Apple M1 Pro taxi workloads. With 32,768 yellow-taxi pickups per date, C++ qualified for 300-second bins and Rust for 60-second bins. All other algorithm–language ports in this archive are experimental. Use the measured alternatives for your workload as the starting point. [Speed results and competing implementations](https://github.com/xdlbx/algorithms/blob/main/sorting/exact-slot-sort/python/release/alternatives.md)

From this directory, install the package in a virtual environment using `python -m pip install .`, or import the module directly from the source directory. The public module name is the underscore-separated algorithm name listed under `py-modules` in pyproject.toml. Sorting modules expose `sort_in_place`. Interval counter modules expose `count`, and profile modules expose `profile`. Read the public function or docstring for its parameter and result types. A wheel can be built with `python -m pip wheel --no-deps .`. Build isolation can download setuptools and wheel tooling.

Mean Width Pair Sort and Rank Raster Profile provide optional native wrappers. The corresponding C ABI source and CMake instructions are in the sibling `cpp/` directory. The pure Python implementation runs without compiling a shared library.
