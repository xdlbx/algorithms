// Compile with -std=c++20 -O3 and the repository root on the include path.
#include "sorting/exact-slot-sort/cpp/sort.hpp"
#include "sorting/one-spill-sort/cpp/sort.hpp"
#include "sorting/twin-bucket-sort/cpp/sort.hpp"
#include "sorting/any-spacing-pair-sort/cpp/sort.hpp"
#include "sorting/mean-width-pair-sort/cpp/sort.hpp"
#include "pdqsort.h"
#include <chrono>
#include <cstring>
#include <fstream>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>

void external_sort(std::vector<std::uint64_t>&);
using namespace sorting_research;
using Record = std::array<unsigned char, 100>;
using Records = std::vector<Record>;
static bool key_less(const Record& a, const Record& b) {
    return std::memcmp(a.data(), b.data(), 10) < 0;
}

static Route sort_surrogates(Keys& keys, const std::string& method) {
    if (method == "exact-slot-sort") return grid_sort(keys);
    if (method == "one-spill-sort") return grid_one_spill(keys);
    if (method == "twin-bucket-sort") return twin_bucket_sort(keys);
    if (method == "any-spacing-pair-sort") return any_spacing_pair_sort(keys);
    if (method == "mean-width-pair-sort") return mean_width_pair_sort(keys);
    if (method == "highway-prefix") {
        external_sort(keys);
        return Route::trivial;
    }
    if (method != "std-prefix") throw std::invalid_argument(method);
    std::sort(keys.begin(), keys.end());
    return Route::trivial;
}

// Pack a key prefix and a unique source index. Resolve ties against all ten bytes
// before gathering the unmodified records. This also works when all prefixes match.
static Route prefix_sort(Records& records, const std::string& method) {
    if (records.size() < 2) return Route::trivial;
    const unsigned bits = std::bit_width(records.size() - 1);
    if (bits >= 64) throw std::length_error("index will not fit");
    const Key mask = (Key{1} << bits) - 1;
    Keys order(records.size());
    for (std::size_t i = 0; i < records.size(); ++i) {
        Key prefix = 0;
        for (unsigned j = 0; j < 8; ++j) prefix = (prefix << 8) | records[i][j];
        order[i] = (prefix & ~mask) | i;
    }
    const Route route = sort_surrogates(order, method);
    for (std::size_t start = 0; start < order.size();) {
        std::size_t stop = start + 1;
        while (stop < order.size() && (order[stop] >> bits) == (order[start] >> bits)) ++stop;
        if (stop > start + 1) {
            std::sort(order.begin() + start, order.begin() + stop, [&](Key a, Key b) {
                return key_less(records[a & mask], records[b & mask]);
            });
        }
        start = stop;
    }
    Records output(records.size());
    for (std::size_t i = 0; i < records.size(); ++i) output[i] = records[order[i] & mask];
    records.swap(output);
    return route;
}

static void radix_records(Records& records) {
    if (records.size() > UINT32_MAX) throw std::length_error("32-bit record index exhausted");
    std::vector<std::uint32_t> order(records.size()), temp(order.size());
    std::iota(order.begin(), order.end(), std::uint32_t{0});
    for (int byte = 9; byte >= 0; --byte) {
        std::array<std::size_t, 256> ends{};
        for (auto i : order) ++ends[records[i][byte]];
        std::partial_sum(ends.begin(), ends.end(), ends.begin());
        for (auto it = order.rbegin(); it != order.rend(); ++it) temp[--ends[records[*it][byte]]] = *it;
        order.swap(temp);
    }
    Records output(records.size());
    for (std::size_t i = 0; i < records.size(); ++i) output[i] = records[order[i]];
    records.swap(output);
}

static void verify(const Records& expected, Records& actual) {
    if (!std::is_sorted(actual.begin(), actual.end(), key_less)) throw std::runtime_error("unordered key");
    // The benchmark leaves equal-key order unspecified. Canonicalize only those runs
    // for a byte-exact check of every payload against the separately sorted oracle.
    for (auto start = actual.begin(); start != actual.end();) {
        auto end = start + 1;
        while (end != actual.end() && !key_less(*start, *end)) ++end;
        if (end != start + 1) std::sort(start, end);
        start = end;
    }
    if (expected != actual) throw std::runtime_error("record or payload mismatch");
}

static const char* route_name(Route r) {
    switch (r) {
        case Route::trivial: return "trivial";
        case Route::placed: return "placed";
        case Route::range_fallback: return "range-fallback";
        case Route::collision_fallback: return "collision-fallback";
        case Route::repaired: return "repaired";
        case Route::pairs: return "pairs";
    }
    throw std::logic_error("unknown route");
}

int main(int argc, char** argv) try {
    if (argc != 4) throw std::invalid_argument("expected method, input and output");
    const std::string method = argv[1];
    std::ifstream input(argv[2], std::ios::binary | std::ios::ate);
    const auto bytes = input.tellg();
    if (!input || bytes < 0 || bytes % sizeof(Record)) throw std::runtime_error("invalid input size");
    Records records(static_cast<std::size_t>(bytes) / sizeof(Record));
    input.seekg(0);
    if (bytes && !input.read(reinterpret_cast<char*>(records.data()), bytes)) throw std::runtime_error("short input");
    auto expected = records;
    std::sort(expected.begin(), expected.end());
    const char* route = "control";
    auto start = std::chrono::steady_clock::now();
    if (method == "std-records") std::sort(records.begin(), records.end(), key_less);
    else if (method == "pdq-records") pdqsort(records.begin(), records.end(), key_less);
    else if (method == "radix-records") radix_records(records);
    else {
        auto r = prefix_sort(records, method);
        if (!method.ends_with("-prefix")) route = route_name(r);
    }
    auto nanos = std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - start).count();
    // Write the actual algorithm output before canonicalizing any tied keys.
    std::ofstream output(argv[3], std::ios::binary);
    if (bytes) output.write(reinterpret_cast<const char*>(records.data()), bytes);
    output.close();
    if (!output) throw std::runtime_error("incomplete output");
    verify(expected, records);
    std::cout << nanos << "," << route << "\n";
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << "\n";
    return 1;
}
