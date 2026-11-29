#pragma once

#include "refined.hpp"
#include "packaged-reattest/order.hpp"

namespace checked_repair {
using namespace research::algorithms::intervals;
using raster_detail::Keys;
using raster_detail::Word;

// The same one-lane overwrite and repair as refined<uint16_t,1,true,2>,
// specialized for a borrowed span. Other widths and sizes keep the
// shipped dispatcher and its own full validation.
inline RasterProfile profile(Keys keys, Word width) {
    if (width == 0 || keys.empty() || keys.size() > UINT16_MAX)
        return rank_raster_profile(keys, width);
    const Word span = keys.back() - keys.front();
    if (span < width || !raster_detail::dense_ok(keys.size(), span, width))
        return rank_raster_profile(keys, width);
    if (!check_sorted::reduction(keys))
        throw std::invalid_argument("timestamps must be in nondecreasing unsigned order");

    const unsigned n = static_cast<unsigned>(keys.size());
    const unsigned w = static_cast<unsigned>(width);
    const unsigned last = static_cast<unsigned>(span);
    const unsigned rows = (last + w) / w + 1;
    std::vector<std::uint16_t> arena(std::size_t(rows + 1) * w);
    auto *prefix = arena.data() + w;
    const Word origin = keys.front();
    for (unsigned i = 0; i < n; ++i)
        prefix[keys[i] - origin + 1] = static_cast<std::uint16_t>(i + 1);
    rank_bench::scan_blocks<std::uint16_t, false>(prefix, last + 2);
    std::fill(prefix + last + 1, arena.data() + arena.size(), static_cast<std::uint16_t>(n));
    std::vector<std::uint16_t> peaks(w);
    for (unsigned row = 0; row < rows; ++row) {
        const auto *lo = arena.data() + std::size_t(row) * w;
        for (unsigned p = 0; p < w; ++p)
            peaks[p] = std::max(peaks[p], static_cast<std::uint16_t>(lo[w + p] - lo[p]));
    }
    return raster_detail::frequencies(peaks);
}
} // namespace checked_repair
