// Exercise raw status paths before Ruby's inexpensive argument and span checks.
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <limits>
#include <new>
#include <stdexcept>
#include <vector>

#include "../../../../cpp/native/rank_raster.h"

using Size = std::size_t;
using Word = std::uint64_t;
extern "C" int rr_control(unsigned, const void *, Size, Word, Word *, Size, Size *);
extern "C" int rr_challenge(unsigned, const void *, Size, Word, Word *, Size, Size *);

namespace {
thread_local bool fail_next_allocation = false;
}

// This executable alone links the kernels with a one-shot allocator fault.
// The injected failure checks recovery without relying on a real shortage.
void *operator new(Size bytes) {
    if (fail_next_allocation) {
        fail_next_allocation = false;
        throw std::bad_alloc();
    }
    if (void *allocation = std::malloc(bytes ? bytes : 1)) return allocation;
    throw std::bad_alloc();
}
void operator delete(void *allocation) noexcept { std::free(allocation); }
void operator delete(void *allocation, Size) noexcept { std::free(allocation); }

int main() {
    const Word valid[] = {0, 1, 3}, repeated[] = {9, 9, 9}, escaped[] = {0, 8, 3};
    const Word capped[] = {0, 1, 4u << 20}, sparse[] = {0, 1, 80};
    // More than 65,535 events selects 32-bit counts. Alternating empty sites
    // force a prefix fill in every vector block of this otherwise dense field.
    std::vector<Word> spaced(65'537);
    for (Size i = 0; i < spaced.size(); ++i) spaced[i] = 2 * i;
    for (unsigned id = 0; id < 16; ++id) {
        auto call = [id](const void *p, Size n, Word w, Word *out, Size cap, Size *used) {
            if (id == 0) return rr_profile(p, n, w, out, cap, used);
            if (id <= 8) return rr_control(id, p, n, w, out, cap, used);
            return rr_challenge(id - 8, p, n, w, out, cap, used);
        };
        Word result[8] = {};
        Size used = 0;
        auto check = [](bool expected) {
            if (!expected) throw std::runtime_error("unexpected native status or output");
        };
        check(call(nullptr, 0, 60, result, 1, &used) == 0 && used == 1 && result[0] == 0 && result[1] == 60);
        check(call(repeated, 3, 2, result, 2, &used) == 0 && used == 1 && result[0] == 3 && result[1] == 2);
        check(call(valid, 3, 0, result, 3, &used) == 2);
        check(call(valid, 3, 3, nullptr, 3, &used) == 2);
        check(call(valid, 3, 3, result, 3, nullptr) == 2);
        check(call(nullptr, 3, 3, result, 3, &used) == 2);
        check(call(valid, 3, 3, result, 2, &used) == 2);
        check(call(escaped, 3, 3, result, 3, &used) == 2);
        check(call(valid, 3, 65'537, result, 4, &used) == 1);
        check(call(capped, 3, 3, result, 3, &used) == 1);
        check(call(sparse, 3, 3, result, 3, &used) == 1);
        check(call(valid, std::numeric_limits<Size>::max(), 3, result, 3, &used) == 1);
        check(call(spaced.data(), spaced.size(), 3, result, 3, &used) == 0 &&
              used == 1 && result[0] == 2 && result[1] == 3);
        fail_next_allocation = true;
        check(call(valid, 3, 3, result, 3, &used) == 3 && !fail_next_allocation);
        check(call(valid, 3, 3, result, 3, &used) == 0 && used == 1 && result[0] == 2 && result[1] == 3);
    }
    Word out[4]; Size used = 0;
    return rr_control(9, valid, 3, 2, out, 2, &used) == 2 ? 0 : 1;
}
