#include "rank_raster.h"
#include <algorithm>
#include <cstring>
#include <limits>
#include <new>
#include <type_traits>
#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#endif
#include <vector>

namespace {
using Size = std::size_t;
using Word = std::uint64_t;

class Ticks {
public:
    explicit Ticks(const void *data) : bytes_(static_cast<const unsigned char *>(data)) {}
    Word operator[](Size i) const {
        Word value;
        std::memcpy(&value, bytes_ + i * sizeof(value), sizeof(value));
        return value;
    }
private:
    const unsigned char *bytes_;
};

struct OutOfRange {};

constexpr Size max_sites = 4u << 20;
constexpr Size max_width = 65'536;

// A populated site already contains its final rank. Only blocks with a hole
// need the inclusive prefix maximum. Frequency controls need a prefix sum
// on every block and use the matching vector scan.
template<bool Rank, class P>
void complete_prefix(P *field, Size end) {
    Size t = 1;
#if defined(__aarch64__) && defined(__ARM_NEON)
    if constexpr (sizeof(P) == 2) {
        const auto zero = vdupq_n_u16(0);
        for (; t + 7 <= end; t += 8) {
            auto v = vld1q_u16(field + t);
            if constexpr (Rank) {
                if (vminvq_u16(v) != 0) continue;
                v = vmaxq_u16(v, vextq_u16(zero, v, 7));
                v = vmaxq_u16(v, vextq_u16(zero, v, 6));
                v = vmaxq_u16(v, vextq_u16(zero, v, 4));
                v = vmaxq_u16(v, vdupq_n_u16(field[t-1]));
            } else {
                v = vaddq_u16(v, vextq_u16(zero, v, 7));
                v = vaddq_u16(v, vextq_u16(zero, v, 6));
                v = vaddq_u16(v, vextq_u16(zero, v, 4));
                v = vaddq_u16(v, vdupq_n_u16(field[t-1]));
            }
            vst1q_u16(field + t, v);
        }
    } else {
        const auto zero = vdupq_n_u32(0);
        for (; t + 3 <= end; t += 4) {
            auto v = vld1q_u32(field + t);
            if constexpr (Rank) {
                if (vminvq_u32(v) != 0) continue;
                v = vmaxq_u32(v, vextq_u32(zero, v, 3));
                v = vmaxq_u32(v, vextq_u32(zero, v, 2));
                v = vmaxq_u32(v, vdupq_n_u32(field[t-1]));
            } else {
                v = vaddq_u32(v, vextq_u32(zero, v, 3));
                v = vaddq_u32(v, vextq_u32(zero, v, 2));
                v = vaddq_u32(v, vdupq_n_u32(field[t-1]));
            }
            vst1q_u32(field + t, v);
        }
    }
#endif
    for (; t <= end; ++t) {
        if constexpr (Rank) field[t] = std::max(field[t], field[t-1]);
        else field[t] += field[t-1];
    }
}

template<unsigned Mode, class P>
int calculate(const void *data, Size n, Word width, Word *out, Size capacity, Size *used) {
    if (width == 0 || used == nullptr || out == nullptr || (n && data == nullptr))
        return 2;
    if (n > std::numeric_limits<unsigned>::max() || n > std::numeric_limits<Size>::max()/sizeof(Word))
        return 1;
    if (capacity < std::min<Word>(width, Word(n) + 1)) return 2;
    *used = 0;
    Ticks ticks(data);
    if (n < 2 || ticks[0] == ticks[n - 1]) {
        out[0] = n;
        out[1] = width;
        *used = 1;
        return 0;
    }
    const Word first = ticks[0];
    const Word span = ticks[n - 1] - first;
    if (width > max_width || span >= max_sites || span > 16 * Word(n)) return 1;
    const Size w = static_cast<Size>(width);
    const Size end = static_cast<Size>(span) + 1;
    const Size rows = (end + w - 1) / w + 1;
    try {
        // Sorted input is an API precondition. Check every direct address so
        // an out-of-order key can never write outside the allocated field.
        auto site = [&](Size i) {
            Word delta = ticks[i] - first;
            if (delta > span) throw OutOfRange{};
            return static_cast<Size>(delta);
        };
        std::vector<P> rows_of_ranks((rows + 1) * w);
        auto *prefix = rows_of_ranks.data() + w;
        if constexpr (Mode == 0) {
            // Last writer at each occupied tick is its exact inclusive rank.
            for (Size i = 0; i < n; ++i)
                prefix[site(i) + 1] = static_cast<P>(i + 1);
            complete_prefix<true>(prefix, end);
        } else if constexpr (Mode >= 6) {
            // Interleave independent regions of the sorted input into a single
            // histogram, avoiding the long read-modify-write chain at ties.
            constexpr unsigned streams = Mode == 6 ? 4 : (Mode == 7 ? 8 : 16);
            const Size block = n / streams;
            for (Size i = 0; i < block; ++i) {
                for (unsigned j = 0; j < streams; ++j)
                    ++prefix[site(block * j + i) + 1];
            }
            for (Size i = block * streams; i < n; ++i)
                ++prefix[site(i) + 1];
            complete_prefix<false>(prefix, end);
        } else if constexpr (Mode == 2 || Mode == 3) {
            constexpr Size banks = Mode == 2 ? 4 : 8;
            std::vector<P> counts(banks * (end + 1));
            for (Size i = 0; i < n; ++i)
                ++counts[(i % banks) * (end + 1) + (site(i) + 1)];
            unsigned carry = 0;
            for (Size t = 1; t <= end; ++t) {
                for (Size bank = 0; bank < banks; ++bank)
                    carry += counts[bank * (end + 1) + t];
                prefix[t] = carry;
            }
        } else if constexpr (Mode == 4) {
            Size next = 1;
            for (Size i = 0; i < n; ++i) {
                const Size location = site(i);
                while (next <= location) prefix[next++] = static_cast<unsigned>(i);
            }
            prefix[end] = static_cast<unsigned>(n);
        } else {
            for (Size i = 0; i < n; ++i) ++prefix[site(i) + 1];
            complete_prefix<false>(prefix, end);
        }
        std::fill(prefix + end, rows_of_ranks.data() + rows_of_ranks.size(), static_cast<P>(n));
        std::vector<P> peaks(w);
        if constexpr (Mode == 5) {
            Size p = 0;
            for (Size t = 0; t < rows * w; ++t) {
                peaks[p] = std::max(peaks[p], P(rows_of_ranks[t + w] - rows_of_ranks[t]));
                if (++p == w) p = 0;
            }
        } else {
            // Contiguous rows allow the compiler to vectorize the maxima.
            for (Size row = 0; row < rows; ++row) {
                const auto *left = rows_of_ranks.data() + row * w;
                for (Size p = 0; p < w; ++p)
                    peaks[p] = std::max(peaks[p], P(left[p + w] - left[p]));
            }
        }
        std::vector<unsigned> histogram(*std::max_element(peaks.begin(), peaks.end()) + Size(1));
        for (auto peak : peaks) ++histogram[peak];
        for (Size h = 0; h < histogram.size(); ++h) {
            if (histogram[h] != 0) {
                out[2 * *used] = h;
                out[2 * *used + 1] = histogram[h];
                ++*used;
            }
        }
        return 0;
    } catch (const OutOfRange&) {
        return 2;
    } catch (const std::bad_alloc&) {
        return 3;
    }
}
template<unsigned Mode>
int dispatch(const void *x, Size n, Word w, Word *out, Size capacity, Size *used) {
    if (n <= std::numeric_limits<std::uint16_t>::max())
        return calculate<Mode, std::uint16_t>(x,n,w,out,capacity,used);
    return calculate<Mode, std::uint32_t>(x,n,w,out,capacity,used);
}
} // namespace

extern "C" int rr_profile(const void *x, Size n, Word w, Word *out, Size capacity, Size *used) {
    return dispatch<0>(x,n,w,out,capacity,used);
}
#ifdef RR_BENCHMARK
// Compiled only in the study library. All controls pay the same API costs.
extern "C" int rr_control(unsigned mode,const void *x,Size n,Word w,Word *out,Size cap,Size *used) {
    switch (mode) {
        case 1: return dispatch<1>(x,n,w,out,cap,used);
        case 2: return dispatch<2>(x,n,w,out,cap,used);
        case 3: return dispatch<3>(x,n,w,out,cap,used);
        case 4: return dispatch<4>(x,n,w,out,cap,used);
        case 5: return dispatch<5>(x,n,w,out,cap,used);
        case 6: return dispatch<6>(x,n,w,out,cap,used);
        case 7: return dispatch<7>(x,n,w,out,cap,used);
        case 8: return dispatch<8>(x,n,w,out,cap,used);
        default: return 2;
    }
}
#endif
