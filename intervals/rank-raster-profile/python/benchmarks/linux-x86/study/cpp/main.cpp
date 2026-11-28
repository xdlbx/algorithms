#include <bit>
#include "unrolled.hpp"
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#if defined(__SSE2__)
#include <emmintrin.h>
#endif

using namespace research::algorithms::intervals;
using SortProfile = RasterProfile (*)(const V &, U);
using Clock = std::chrono::steady_clock;

// Independent eight-stream frequency counter, with narrow counters or full words.
// Its x86 path uses an inclusive packed prefix sum; the shipped candidate is unchanged.
template <typename T> RasterProfile histogram_sse2(const V &keys, U width) {
    if (keys.empty() || !width || keys.size() > std::numeric_limits<T>::max() ||
        keys.back() - keys.front() < width ||
        !raster_detail::dense_ok(keys.size(), keys.back() - keys.front(), width))
        return rank_raster_profile(keys, width);
    const std::size_t n = keys.size(), span = keys.back() - keys.front();
    const U base = keys.front();
    const std::size_t rows = (span + width) / width + 1;
    std::vector<T> rank((rows + 1) * width);
    auto *f = rank.data() + width;
    const auto stream = n / 8;
    for (std::size_t i = 0; i < stream; ++i) {
        ++f[keys[i] - base + 1];
        ++f[keys[i + stream] - base + 1];
        ++f[keys[i + 2 * stream] - base + 1];
        ++f[keys[i + 3 * stream] - base + 1];
        ++f[keys[i + 4 * stream] - base + 1];
        ++f[keys[i + 5 * stream] - base + 1];
        ++f[keys[i + 6 * stream] - base + 1];
        ++f[keys[i + 7 * stream] - base + 1];
    }
    for (auto i = stream * 8; i < n; ++i) ++f[keys[i] - base + 1];
    std::size_t i = 1;
#if defined(__SSE2__)
    for (; i + 16 / sizeof(T) <= span + 2; i += 16 / sizeof(T)) {
        auto v = _mm_loadu_si128(reinterpret_cast<const __m128i *>(f+i));
        if constexpr (sizeof(T) == 2) {
            v = _mm_add_epi16(v, _mm_slli_si128(v, 2));
            v = _mm_add_epi16(v, _mm_slli_si128(v, 4));
            v = _mm_add_epi16(v, _mm_slli_si128(v, 8));
            v = _mm_add_epi16(v, _mm_set1_epi16(f[i-1]));
        } else {
            v = _mm_add_epi32(v, _mm_slli_si128(v, 4));
            v = _mm_add_epi32(v, _mm_slli_si128(v, 8));
            v = _mm_add_epi32(v, _mm_set1_epi32(f[i-1]));
        }
        _mm_storeu_si128(reinterpret_cast<__m128i *>(f+i), v);
    }
#endif
    for (; i < span + 2; ++i) f[i] += f[i-1];
    std::fill(f+span+1, rank.data()+rank.size(), static_cast<T>(n));
    std::vector<T> peaks(width);
    for (std::size_t row=0; row<rows; ++row) {
        auto *lo=rank.data()+row*width;
        for (std::size_t phase=0; phase<width; ++phase)
            peaks[phase]=std::max(peaks[phase],static_cast<T>(lo[width+phase]-lo[phase]));
    }
    return raster_detail::frequencies(peaks);
}

const std::map<std::string, SortProfile> panel = {
    {"package-rank", [](const V& v, U w){return rank_raster_profile(v,w);}},
    {"hist-prefix", rank_bench::model<1,0>},
    {"stream8-u16",rank_bench::refined<uint16_t,8,false,0>},
    {"stream8-u32",rank_bench::refined<unsigned,8,false,0>},
    {"explicit4-u16",unrolled::explicit4_u16},{"explicit4-u32",unrolled::explicit4_u32},
    {"explicit8-u16",unrolled::explicit8_u16},{"explicit8-u32",unrolled::explicit8_u32},
    {"explicit16-u16",unrolled::explicit16_u16},{"explicit16-u32",unrolled::explicit16_u32},
    {"explicit8-u16-sse2",histogram_sse2<uint16_t>},{"explicit8-u32-sse2",histogram_sse2<uint32_t>}
};

int main(int argc,char**argv) {
    if(argc!=5) return 2;
    const auto width=std::stoull(argv[2]);
    std::ifstream file(argv[1], std::ios::binary | std::ios::ate);
    if(!file) return 3;
    const auto bytes=file.tellg();
    if (bytes<0 || bytes%8) return 4;
    V keys(static_cast<std::size_t>(bytes)/8);
    file.seekg(0);
    if(!file.read(reinterpret_cast<char*>(keys.data()),bytes)) return 5;
    if constexpr(std::endian::native!=std::endian::little) for(auto& v:keys) v=__builtin_bswap64(v);
    if(!std::is_sorted(keys.begin(),keys.end())) return 6;
    RasterProfile expected; std::istringstream tokens(argv[3]); std::string part;
    while(std::getline(tokens,part,'|')) {
        const auto pos=part.find(':');
        expected.emplace_back(std::stoull(part.substr(0,pos)),std::stoull(part.substr(pos+1)));
    }
    auto method=panel.at(argv[4]);
    if(method(keys,width)!=expected) return 7;
    uint64_t calls=0, elapsed=0;
    while(calls<8 || elapsed<5000000) {
        asm volatile("" ::: "memory");
        auto start=Clock::now();
        auto result=method(keys,width);
        elapsed+=std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now()-start).count();
        if(result!=expected) return 8;
        ++calls;
    }
    std::cout<< elapsed << ','<<calls<<'\n';
}
