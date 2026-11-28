// Additional frequency controls for the packed Ruby study. Same call contract
// as cpp/native/rank_raster.h. Build as its own C++17-or-newer translation unit.
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <limits>
#include <new>
#include <stdexcept>
#include <utility>
#include <vector>

#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#elif defined(__SSE2__)
#include <emmintrin.h>
#endif

namespace {
using Size = std::size_t;
using Word = std::uint64_t;
constexpr Word max_sites = 4u << 20;
constexpr Word max_width = 65'536;
struct OutsideSpan {};

class Ticks {
public:
    explicit Ticks(const void *data) : bytes_(static_cast<const unsigned char *>(data)) {}
    Word operator[](Size index) const {
        Word value;
        std::memcpy(&value, bytes_ + index * sizeof(value), sizeof(value));
        return value;
    }
private:
    const unsigned char *bytes_;
};

struct Sites {
    Ticks ticks;
    Word first, span;
    Size operator[](Size i) const {
        const Word delta = ticks[i] - first;
        // Ascending order is an input precondition. As in rr_control, validate
        // every computed write address even when that precondition is violated.
        if (delta > span) throw OutsideSpan{};
        return static_cast<Size>(delta);
    }
};

// Expansion at compile time gives one histogram update per stream, even when
// the compiler would decline to unroll a loop containing the address check.
template<class C, Size... Lane>
inline void add_streams(C *frequency, const Sites &sites, Size per, Size i,
                        std::index_sequence<Lane...>) {
    (++frequency[sites[Lane * per + i]], ...);
}

template<Size Streams, class C>
void scatter(C *frequency, const Sites &sites, Size n) {
    constexpr auto lanes = std::make_index_sequence<Streams>{};
    const Size per = n / Streams;
    for (Size i = 0; i < per; ++i) add_streams(frequency, sites, per, i, lanes);
    for (Size i = per * Streams; i < n; ++i) ++frequency[sites[i]];
}

template<bool SIMD, class C>
void inclusive_sum(C *values, Size length) {
    Size i = 0;
    C carry = 0;
#if defined(__aarch64__) && defined(__ARM_NEON)
    if constexpr (SIMD && sizeof(C) == 2) {
        const auto zero = vdupq_n_u16(0);
        for (; i + 8 <= length; i += 8) {
            auto v = vld1q_u16(values + i);
            v = vaddq_u16(v, vextq_u16(zero, v, 7));
            v = vaddq_u16(v, vextq_u16(zero, v, 6));
            v = vaddq_u16(v, vextq_u16(zero, v, 4));
            v = vaddq_u16(v, vdupq_n_u16(carry));
            vst1q_u16(values + i, v);
            carry = vgetq_lane_u16(v, 7);
        }
    } else if constexpr (SIMD) {
        const auto zero = vdupq_n_u32(0);
        for (; i + 4 <= length; i += 4) {
            auto v = vld1q_u32(values + i);
            v = vaddq_u32(v, vextq_u32(zero, v, 3));
            v = vaddq_u32(v, vextq_u32(zero, v, 2));
            v = vaddq_u32(v, vdupq_n_u32(carry));
            vst1q_u32(values + i, v);
            carry = vgetq_lane_u32(v, 3);
        }
    }
#elif defined(__SSE2__)
    if constexpr (SIMD) {
        constexpr Size lanes = 16 / sizeof(C);
        for (; i + lanes <= length; i += lanes) {
            auto v = _mm_loadu_si128(reinterpret_cast<const __m128i *>(values + i));
            if constexpr (sizeof(C) == 2) {
                v = _mm_add_epi16(v, _mm_slli_si128(v, 2));
                v = _mm_add_epi16(v, _mm_slli_si128(v, 4));
                v = _mm_add_epi16(v, _mm_slli_si128(v, 8));
                v = _mm_add_epi16(v, _mm_set1_epi16(static_cast<short>(carry)));
            } else {
                v = _mm_add_epi32(v, _mm_slli_si128(v, 4));
                v = _mm_add_epi32(v, _mm_slli_si128(v, 8));
                v = _mm_add_epi32(v, _mm_set1_epi32(static_cast<int>(carry)));
            }
            _mm_storeu_si128(reinterpret_cast<__m128i *>(values + i), v);
            carry = values[i + lanes - 1];
        }
    }
#endif
    for (; i < length; ++i) {
        carry += values[i];
        values[i] = carry;
    }
}

template<class C>
void emit(const std::vector<C> &peaks, Word *out, Size *used) {
    const Size highest = *std::max_element(peaks.begin(), peaks.end());
    std::vector<std::uint32_t> mass(highest + 1);
    for (C peak : peaks) ++mass[peak];
    for (Size h = 0; h <= highest; ++h) {
        if (mass[h] == 0) continue;
        out[2 * *used] = h;
        out[2 * *used + 1] = mass[h];
        ++*used;
    }
}

template<unsigned Mode, class C>
void calculate(const Sites &sites, Size n, Size w, Word *out, Size *used) {
    // A relative tick i contributes to [i-w+1, i+1) in rolling order.
    // The extra row retains windows that intersect the trailing edge.
    const Size rows = static_cast<Size>(sites.span) / w + 2;
    const Size pad = Mode == 5 ? 0 : w;
    std::vector<C> arena(rows * w + pad);
    C *frequency = arena.data() + pad;
    constexpr Size streams = Mode == 1 ? 4 : Mode == 3 ? 16 :
                             (Mode == 4 || Mode == 5 ? 1 : 8);
    scatter<streams>(frequency, sites, n);
    std::vector<C> peaks(w);
    if constexpr (Mode == 4) {
        // rolling_frequency in pypy-900/controls.py, with the unit-shift
        // recurrence and phase indexing of pypy-900/RollingWindow.lean.
        C load = 0;
        for (Size start = 0; start < rows * w; start += w) {
            const C *outgoing = arena.data() + start;
            const C *incoming = outgoing + w;
            for (Size p = 0; p < w; ++p) {
                load = static_cast<C>(load - outgoing[p] + incoming[p]);
                peaks[p] = std::max(peaks[p], load);
            }
        }
    } else if constexpr (Mode == 5) {
        C total = 0;
        std::vector<C> previous(w);
        for (Size start = 0; start < rows * w; start += w) {
            for (Size p = 0; p < w; ++p) {
                total += frequency[start + p];
                peaks[p] = std::max(peaks[p], static_cast<C>(total - previous[p]));
                previous[p] = total;
            }
        }
    } else {
        const Size sites_used = static_cast<Size>(sites.span) + 1;
        inclusive_sum<Mode != 7>(frequency, sites_used);
        std::fill(frequency + sites_used, arena.data() + arena.size(), static_cast<C>(n));
        for (Size start = 0; start < rows * w; start += w) {
            const C *left = arena.data() + start;
            for (Size p = 0; p < w; ++p)
                peaks[p] = std::max(peaks[p], static_cast<C>(left[p + w] - left[p]));
        }
    }
    emit(peaks, out, used);
}

template<unsigned Mode>
void dispatch(const Sites &sites, Size n, Size w, Word *out, Size *used) {
    if constexpr (Mode != 6) {
        if (n <= std::numeric_limits<std::uint16_t>::max()) {
            calculate<Mode, std::uint16_t>(sites, n, w, out, used);
            return;
        }
    }
    calculate<Mode, std::uint32_t>(sites, n, w, out, used);
}
} // namespace

extern "C" int rr_challenge(unsigned mode, const void *data, Size n, Word w,
                            Word *out, Size capacity, Size *used) {
    if (mode < 1 || mode > 7 || !w || !out || !used || (n && !data)) return 2;
    if (n > std::numeric_limits<std::uint32_t>::max() ||
        n > std::numeric_limits<Size>::max() / sizeof(Word)) return 1;
    if (capacity < std::min<Word>(w, Word(n) + 1)) return 2;
    *used = 0;
    const Ticks ticks(data);
    if (n < 2 || ticks[0] == ticks[n - 1]) {
        out[0] = n;
        out[1] = w;
        *used = 1;
        return 0;
    }
    const Sites sites{ticks, ticks[0], ticks[n - 1] - ticks[0]};
    if (w > max_width || sites.span >= max_sites || sites.span > 16 * Word(n)) return 1;
    try {
        switch (mode) {
            case 1: dispatch<1>(sites, n, w, out, used); break;
            case 2: dispatch<2>(sites, n, w, out, used); break;
            case 3: dispatch<3>(sites, n, w, out, used); break;
            case 4: dispatch<4>(sites, n, w, out, used); break;
            case 5: dispatch<5>(sites, n, w, out, used); break;
            case 6: dispatch<6>(sites, n, w, out, used); break;
            case 7: dispatch<7>(sites, n, w, out, used); break;
        }
        return 0;
    } catch (const OutsideSpan &) {
        return 2;
    } catch (const std::bad_alloc &) {
        return 3;
    } catch (const std::length_error &) {
        return 3;
    }
}
