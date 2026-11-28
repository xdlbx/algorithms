#include "mean_width_pair_sort.h"
#include "../sort.hpp"
#include <climits>
#include <cstring>
#include <new>

static_assert(CHAR_BIT == 8 && sizeof(sorting_research::Key) == 8);

extern "C" uint32_t mwps_abi_version(void) { return 1; }

extern "C" int mwps_sort_u64_v1(void* buffer, size_t n) {
    using namespace sorting_research;
    if (buffer == nullptr && n != 0) return MWPS_INVALID_ARGUMENT;
    if (n < 2) return MWPS_TRIVIAL;
    try {
        Keys keys;
        if (n > keys.max_size()) return MWPS_INVALID_ARGUMENT;
        keys.resize(n);
        std::memcpy(keys.data(), buffer, n * sizeof(Key));
        int result;
        switch (mean_width_pair_sort(keys)) {
            case Route::trivial: result = MWPS_TRIVIAL; break;
            case Route::placed: result = MWPS_PLACED; break;
            case Route::pairs: result = MWPS_PAIRS; break;
            case Route::collision_fallback: result = MWPS_COLLISION_FALLBACK; break;
            default: return MWPS_INTERNAL_ERROR;
        }
        std::memcpy(buffer, keys.data(), n * sizeof(Key));
        return result;
    } catch (const std::bad_alloc&) {
        return MWPS_ALLOCATION_FAILED;
    } catch (...) {
        return MWPS_INTERNAL_ERROR;
    }
}
