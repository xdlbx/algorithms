// Diagnostic ABI over the published vector-based C++ API. Wrapped functions never throw across the ABI.
#include "../../../cpp/sort.hpp"
#include <cstring>
#include <new>
#include <stdexcept>

extern "C" int bench_sort_u64(void* buffer, std::size_t n, int kernel) noexcept {
    using namespace sorting_research;
    if ((kernel != 0 && kernel != 1) || (!buffer && n != 0)) return -1;
    try {
        Keys values;
        if (n > values.max_size()) return -1;
        if (n == 0) return 0;
        values.resize(n);
        std::memcpy(values.data(), buffer, n * sizeof(Key));
        int result = 4;
        if (kernel == 1) {
            std::sort(values.begin(), values.end());
        } else {
            switch (mean_width_pair_sort(values)) {
                case Route::trivial: result = 0; break;
                case Route::placed: result = 1; break;
                case Route::pairs: result = 2; break;
                case Route::collision_fallback: result = 3; break;
                default: return -3;
            }
        }
        std::memcpy(buffer, values.data(), n * sizeof(Key));
        return result;
    } catch (const std::bad_alloc&) {
        return -2;
    } catch (...) {
        return -3;
    }
}
