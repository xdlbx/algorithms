// All five entries operate on one pinned uint64 buffer. Only upstream APIs
// requiring separate storage incur an explicit allocation/copy in this shim.
#include <algorithm>
#include <bit>
#include <cstddef>
#include <cstdint>
#include <new>
#include "hwy/contrib/sort/vqsort.h"
#include "../../../one-spill-sort/cpp/sort.hpp"

// Both official benchmark entry points use the same global C++ name.
#define int_sort pbbs_serial_sort
#include "benchmarks/integerSort/serialRadixSort/isort.h"
#undef int_sort
#define int_sort pbbs_parallel_sort
#include "benchmarks/integerSort/parallelRadixSort/isort.h"
#undef int_sort

extern "C" int csharp_sort_native(unsigned mode, std::uint64_t* keys, std::size_t n) noexcept {
    if (mode < 1 || mode > 5 || (n && !keys)) return 1;
    if (n < 2) return 0;
    try {
        switch (mode) {
        case 1:
            std::sort(keys, keys + n);
            break;
        case 2:
            hwy::VQSort(keys, n, hwy::SortAscending());
            break;
        case 3:
        case 4: {
            const std::uint64_t top = *std::max_element(keys, keys + n);
            if (top == 0) break;
            // PBBS takes a key-bit count. This also handles exact powers of two
            // and UINT64_MAX without computing max_key + 1 in uint64.
            const auto bits = std::bit_width(top);
            auto input = parlay::make_slice(keys, keys + n);
            if (mode == 3) {
                // The pinned serial wrapper selects Parlay's inplace_tag=true:
                // its postcondition puts the sorted sequence in input. The
                // sequence it returns is scratch and must not be read.
                (void)pbbs_serial_sort(input, bits);
            } else {
                auto output = pbbs_parallel_sort(input, bits);
                std::copy(output.begin(), output.end(), keys);
            }
            break;
        }
        case 5: {
            sorting_research::Keys input(keys, keys + n);
            sorting_research::grid_one_spill(input);
            std::copy(input.begin(), input.end(), keys);
            break;
        }
        }
        return 0;
    } catch (const std::bad_alloc&) {
        return 2;
    } catch (...) {
        return 3;
    }
}
