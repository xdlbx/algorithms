#include "../native.cpp"

#include <limits>
#include <memory>
#if defined(__aarch64__)
#include <arm_neon.h>
#endif

extern "C" {
#include "hist.h"
}

namespace {

constexpr Count block_size = 32 * 1024;
constexpr Value cap = 255;
using Byte = std::uint8_t;

Count pack(const Value *values, Count size, Byte *bytes) {
    Count i = 0;
    Count spills = 0;
#if defined(__aarch64__)
    auto acc0 = vdupq_n_u32(0), acc1 = acc0, acc2 = acc0, acc3 = acc0;
    const auto bound = vdupq_n_u32(cap);
    for (; size - i >= 16; i += 16) {
        const auto a = vld1q_u32(values + i);
        const auto b = vld1q_u32(values + i + 4);
        const auto c = vld1q_u32(values + i + 8);
        const auto d = vld1q_u32(values + i + 12);
        acc0 = vsubq_u32(acc0, vcgtq_u32(a, bound));
        acc1 = vsubq_u32(acc1, vcgtq_u32(b, bound));
        acc2 = vsubq_u32(acc2, vcgtq_u32(c, bound));
        acc3 = vsubq_u32(acc3, vcgtq_u32(d, bound));
        auto low = vqmovn_u32(a);
        auto high = vqmovn_u32(c);
        const auto ab = vqmovn_u16(vcombine_u16(low, vqmovn_u32(b)));
        const auto cd = vqmovn_u16(vcombine_u16(high, vqmovn_u32(d)));
        vst1q_u8(bytes + i, vcombine_u8(ab, cd));
    }
    // Each pack call is bounded by UINT_MAX rows, so the combined sum fits uint32.
    spills = vaddvq_u32(vaddq_u32(vaddq_u32(acc0, acc1), vaddq_u32(acc2, acc3)));
#endif
    for (; i < size; ++i) {
        spills += values[i] > cap;
        bytes[i] = static_cast<Byte>(std::min(values[i], cap));
    }
    return spills;
}

void resolve(const Histogram &counts, const Value *values, Count size,
             const Count *ranks, Value *out) {
    const Count first_tail = size - counts[spill];
    bool need_tail = false;
    std::array<Count, ranks_per_call> adjusted{};
    for (Count r = 0; r < ranks_per_call; ++r) {
        if (ranks[r] >= first_tail) {
            need_tail = true;
            adjusted[r] = ranks[r] - first_tail;
        }
    }
    if (need_tail) {
        std::vector<Value> tail;
        tail.reserve(counts[spill]);
        for (Count i = 0; i < size; ++i) if (values[i] > cap) tail.push_back(values[i]);
        select_with_nth(tail, adjusted.data(), out);
    }
    for (Count r = 0; r < ranks_per_call; ++r) {
        if (ranks[r] >= first_tail) continue;
        Count remaining = ranks[r];
        for (Value bin = 0; bin <= cap; ++bin) {
            if (remaining < counts[bin]) {
                out[r] = bin;
                break;
            }
            remaining -= counts[bin];
        }
    }
}

int adapted(const Value *values, Count size, const Count *ranks, Value *out, Count chunk) noexcept {
    try {
        Histogram counts{};
        std::array<unsigned, HIST_WKSP_SIZE_U32> workspace;
        // Default initialization leaves storage untouched until pack writes it.
        std::unique_ptr<Byte[]> bytes(new Byte[std::min(chunk, size)]);
        for (Count offset = 0; offset < size;) {
            const Count length = std::min(chunk, size - offset);
            const auto overflow = pack(values + offset, length, bytes.get());
            std::array<unsigned, cap + 1> bins;
            unsigned max_symbol = cap;
            auto status = HIST_countFast_wksp(bins.data(), &max_symbol, bytes.get(), length,
                                             workspace.data(), sizeof(workspace));
            if (HIST_isError(status) || bins[cap] < overflow) return -1;
            bins[cap] -= static_cast<unsigned>(overflow);
            for (Count bin = 0; bin <= cap; ++bin) counts[bin] += bins[bin];
            counts[spill] += overflow;
            offset += length;
        }
        resolve(counts, values, size, ranks, out);
        return 0;
    } catch (...) {
        return -1;
    }
}

} // namespace

extern "C" int quantile_zstd_full(const Value *values, Count size, const Count *ranks, Value *out) noexcept {
    const Count chunk = size <= std::numeric_limits<unsigned>::max() ? size : block_size;
    return adapted(values, size, ranks, out, chunk);
}

extern "C" int quantile_zstd_block(const Value *values, Count size, const Count *ranks, Value *out) noexcept {
    return adapted(values, size, ranks, out, block_size);
}
