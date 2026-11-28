#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <span>

#if defined(__aarch64__)
#include <arm_neon.h>
#elif defined(__SSE2__)
#include <emmintrin.h>
#else
#error "vector4 requires AArch64 NEON or SSE2"
#endif

using Key = std::uint32_t;
using Count = std::uint64_t;
using View = std::span<const Key>;

static Count merge(View a, View b) {
    std::size_t i = 0, j = 0;
    Count count = 0;
    while (i < a.size() && j < b.size()) {
        if (a[i] < b[j]) ++i;
        else if (b[j] < a[i]) ++j;
        else { ++i; ++j; ++count; }
    }
    return count;
}

static Count branchless(View a, View b) {
    std::size_t i = 0, j = 0;
    Count count = 0;
    while (i < a.size() && j < b.size()) {
        const auto x = a[i], y = b[j];
        i += x <= y;
        j += x >= y;
        count += x == y;
    }
    return count;
}

// Monotone exponential search brackets the next key in the remaining suffix.
static std::size_t advance(View ys, Key x) {
    if (ys.empty() || ys.front() >= x) return 0;
    std::size_t low = 1, high = 1;
    while (high < ys.size() && ys[high] < x) {
        low = high + 1;
        high = high > (ys.size() - 1) / 2 ? ys.size() : 2 * high;
    }
    const auto finish = high == ys.size() ? high : high + 1;
    return std::lower_bound(ys.begin() + low, ys.begin() + finish, x) - ys.begin();
}

static Count gallop(View a, View b) {
    if (a.size() > b.size()) std::swap(a,b);
    Count count = 0;
    for (Key x : a) {
        b = b.subspan(advance(b,x));
        if (b.empty()) break;
        if (b.front() == x) { ++count; b = b.subspan(1); }
    }
    return count;
}

static Count dispatch(View a, View b) {
    const auto [small,large] = std::minmax({a.size(),b.size()});
    return small <= large / 8 ? gallop(a,b) : merge(a,b);
}

static View clip(View values, Key lo, Key hi) {
    if (lo > hi || values.empty()) return {};
    auto first = values.begin(), last = values.end();
    if (values.front() < lo) first = std::lower_bound(first,last,lo);
    if (values.back() > hi) last = std::upper_bound(first,last,hi);
    return View(first,last);
}

static bool dense(View v) {
    return Count(v.back()) - v.front() + 1 == v.size();
}

enum Route : unsigned { empty, disjoint, clipped_empty, dense_left, dense_right, fallback };
template<bool Clip, bool InspectDensity>
static Count bracket(View a, View b, Route& route) {
    if (a.empty() || b.empty()) { route = empty; return 0; }
    if constexpr (Clip) {
        const Key lo = std::max(a.front(),b.front()), hi = std::min(a.back(),b.back());
        if (lo > hi) { route = disjoint; return 0; }
        a = clip(a,lo,hi);
        b = clip(b,lo,hi);
        if (a.empty() || b.empty()) { route = clipped_empty; return 0; }
    }
    if constexpr (InspectDensity) {
        if (dense(a)) { route = dense_left; return clip(b,a.front(),a.back()).size(); }
        if (dense(b)) { route = dense_right; return clip(a,b.front(),b.back()).size(); }
    }
    route = fallback;
    return dispatch(a,b);
}

static Count vector4(View a, View b) {
    std::size_t i = 0, j = 0;
    Count answer = 0;
    while (a.size() - i >= 4 && b.size() - j >= 4) {
        const Key amax = a[i+3], bmax = b[j+3];
        if (amax < b[j]) { i += 4; continue; }
        if (bmax < a[i]) { j += 4; continue; }
#if defined(__aarch64__)
        const auto x = vld1q_u32(a.data()+i), y = vld1q_u32(b.data()+j);
        auto match = vorrq_u32(vceqq_u32(x,y),vceqq_u32(x,vextq_u32(y,y,1)));
        match = vorrq_u32(match,vceqq_u32(x,vextq_u32(y,y,2)));
        match = vorrq_u32(match,vceqq_u32(x,vextq_u32(y,y,3)));
        answer += vaddvq_u32(vshrq_n_u32(match,31));
#else
        const auto x = _mm_loadu_si128(reinterpret_cast<const __m128i*>(a.data()+i));
        const auto y = _mm_loadu_si128(reinterpret_cast<const __m128i*>(b.data()+j));
        auto match = _mm_or_si128(_mm_cmpeq_epi32(x,y),_mm_cmpeq_epi32(x,_mm_shuffle_epi32(y,0x39)));
        match = _mm_or_si128(match,_mm_cmpeq_epi32(x,_mm_shuffle_epi32(y,0x4e)));
        match = _mm_or_si128(match,_mm_cmpeq_epi32(x,_mm_shuffle_epi32(y,0x93)));
        answer += __builtin_popcount(_mm_movemask_ps(_mm_castsi128_ps(match)));
#endif
        if (amax <= bmax) i += 4;
        if (bmax <= amax) j += 4;
    }
    return answer + merge(a.subspan(i),b.subspan(j));
}

// The Python caller supplies valid array('I') memory and holds both owners live.
extern "C" Count count_u32(unsigned method, const Key* ap, std::size_t an,
                           const Key* bp, std::size_t bn) {
    const View a(ap,an), b(bp,bn);
    Route route;
    switch (method) {
        case 0: return bracket<true,true>(a,b,route);
        case 1: return merge(a,b);
        case 2: return branchless(a,b);
        case 3: return gallop(a,b);
        case 4: return dispatch(a,b);
        case 5: return bracket<true,false>(a,b,route);
        case 6: return bracket<false,true>(a,b,route);
        case 7: return vector4(a,b);
        default: return UINT64_MAX;
    }
}

extern "C" unsigned bracket_route(const Key* ap, std::size_t an, const Key* bp, std::size_t bn) {
    Route route;
    bracket<true,true>({ap,an},{bp,bn},route);
    return route;
}
