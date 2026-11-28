# C++ implementation

Include `sort.hpp` and call `sorting_research::any_spacing_pair_sort(keys)` with a `std::vector<std::uint64_t>`. The function reorders the caller's vector and returns a route. The self-contained headers require C++20. Run the differential tests from this folder with `clang++ -std=c++20 -O2 test.cpp -o /tmp/algorithm-cpp-check && /tmp/algorithm-cpp-check`. The [full benchmark](../../exact-slot-sort/cpp/benchmarks/README.md) also verifies routes against an independent rank-set oracle and checks unsigned boundary values.
