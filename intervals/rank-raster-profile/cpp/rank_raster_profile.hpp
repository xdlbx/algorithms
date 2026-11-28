#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>
#include <stdexcept>
#include <utility>
#include <vector>
#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#endif
namespace research::algorithms::intervals {
using RasterProfile = std::vector<std::pair<std::size_t, std::uint64_t>>;
namespace raster_detail {
using Word = std::uint64_t;
using Keys = std::span<const Word>;
using Rank = std::uint32_t;
inline RasterProfile sparse(std::span<const Word> counts) {
  RasterProfile result;
  for (std::size_t height = 0; height < counts.size(); ++height)
    if (counts[height])
      result.emplace_back(height, counts[height]);
  return result;
}
template <class I>
inline RasterProfile frequencies(const std::vector<I> &peaks) {
  std::vector<Word> counts(*std::max_element(peaks.begin(), peaks.end()) +
                           std::size_t(1));
  for (auto height : peaks)
    ++counts[height];
  return sparse(counts);
}
// All timestamps fit in a width-wide interval. Every moving boundary splits it
// once.
inline RasterProfile compact(Keys x, Word width) {
  std::vector<Word> counts(x.size() + 1);
  counts[x.size()] = width - (x.back() - x.front());
  for (std::size_t j = 1; j < x.size(); ++j)
    counts[std::max(j, x.size() - j)] += x[j] - x[j - 1];
  return sparse(counts);
}
inline bool dense_ok(std::size_t n, Word span, Word w) {
  if (n > std::numeric_limits<Rank>::max() || span >= 4194304 || w > 1048576)
    return false;
  return span + 3 * w + 1 <= 8388608 &&
         (span <= 65535 || n >= (span + 16) / 16);
}
// General unsigned-domain fallback. Each timestamp changes its aligned bin at
// residue+1.
inline RasterProfile sweep(Keys x, Word w) {
  struct Event {
    Word phase;
    std::size_t bin;
  };
  std::vector<Event> events;
  events.reserve(x.size());
  std::vector<std::size_t> loads(1);
  Word previous = 0;
  bool seen = false;
  for (Word value : x) {
    Word residue = value % w, base = value - residue;
    if (!seen || previous != base) {
      if (seen && base - previous != w)
        loads.push_back(0);
      loads.push_back(0);
      previous = base;
      seen = true;
    }
    ++loads.back();
    if (residue < w - 1)
      events.push_back({residue + 1, loads.size() - 1});
  }
  std::vector<std::size_t> frequency(x.size() + 1);
  std::size_t top = 0;
  for (auto n : loads) {
    ++frequency[n];
    top = std::max(top, n);
  }
  std::vector<Word> counts(x.size() + 1);
  std::sort(events.begin(), events.end(),
            [](auto a, auto b) { return a.phase < b.phase; });
  Word prev = 0;
  for (std::size_t i = 0; i < events.size();) {
    Word phase = events[i].phase;
    counts[top] += phase - prev;
    do {
      auto id = events[i++].bin;
      --frequency[loads[id]];
      ++frequency[--loads[id]];
      --frequency[loads[id - 1]];
      ++frequency[++loads[id - 1]];
      top = std::max(top, loads[id - 1]);
    } while (i < events.size() && events[i].phase == phase);
    while (!frequency[top])
      --top;
    prev = phase;
  }
  counts[top] += w - prev;
  return sparse(counts);
}
// A block with no empty rank slots is already a strictly positive prefix table.
// For the other blocks, propagate their preceding ranks across missing
// coordinates.
template <class T> inline void repair(T *values, unsigned end) {
  unsigned p = 1;
#if defined(__aarch64__) && defined(__ARM_NEON)
  if constexpr (sizeof(T) == 2) {
    const auto zero = vdupq_n_u16(0);
    for (; p + 8 <= end; p += 8) {
      auto v = vld1q_u16(values + p);
      if (vminvq_u16(v) != 0)
        continue;
      v = vmaxq_u16(v, vextq_u16(zero, v, 7));
      v = vmaxq_u16(v, vextq_u16(zero, v, 6));
      v = vmaxq_u16(v, vextq_u16(zero, v, 4));
      v = vmaxq_u16(v, vdupq_n_u16(values[p - 1]));
      vst1q_u16(values + p, v);
    }
  } else {
    const auto zero = vdupq_n_u32(0);
    for (; p + 4 <= end; p += 4) {
      auto v = vld1q_u32(values + p);
      if (vminvq_u32(v) != 0)
        continue;
      v = vmaxq_u32(v, vextq_u32(zero, v, 3));
      v = vmaxq_u32(v, vextq_u32(zero, v, 2));
      v = vmaxq_u32(v, vdupq_n_u32(values[p - 1]));
      vst1q_u32(values + p, v);
    }
  }
#endif
  for (; p < end; ++p)
    if (values[p] == 0)
      values[p] = values[p - 1];
}
template <class T>
inline RasterProfile dense_typed(Keys keys, unsigned width, unsigned span) {
  const unsigned rows = (span + width) / width + 1;
  std::vector<T> arena(std::size_t(rows + 1) * width);
  T *prefix = arena.data() + width;
  Word origin = keys.front();
  // Ascending input makes the last write the cumulative rank, duplicates
  // included.
  for (std::size_t i = 0; i < keys.size(); ++i)
    prefix[keys[i] - origin + 1] = static_cast<T>(i + 1);
  repair(prefix, span + 2);
  std::fill(prefix + span + 1, arena.data() + arena.size(),
            static_cast<T>(keys.size()));
  std::vector<T> peaks(width);
  for (unsigned row = 0; row < rows; ++row) {
    const T *lo = arena.data() + std::size_t(row) * width;
    for (unsigned p = 0; p < width; ++p)
      peaks[p] = std::max(peaks[p], static_cast<T>(lo[p + width] - lo[p]));
  }
  return frequencies(peaks);
}
inline RasterProfile dense(Keys keys, unsigned width, unsigned span) {
  if (keys.size() <= std::numeric_limits<std::uint16_t>::max())
    return dense_typed<std::uint16_t>(keys, width, span);
  return dense_typed<std::uint32_t>(keys, width, span);
}
} // namespace raster_detail
// Return (maximum bucket occupancy, number of phases) sorted by occupancy.
inline RasterProfile rank_raster_profile(std::span<const std::uint64_t> keys,
                                         std::uint64_t width) {
  if (!width)
    throw std::invalid_argument("positive width required");
  // Validate order before any tick is used as an address. Keeping the reduction
  // separate allows the compiler to compare adjacent unsigned words in
  // parallel.
  bool inversion = false;
  for (std::size_t i = 1; i < keys.size(); ++i)
    inversion |= keys[i] < keys[i - 1];
  if (inversion)
    throw std::invalid_argument(
        "timestamps must be in nondecreasing unsigned order");
  if (keys.empty())
    return {{0, width}};
  auto span = keys.back() - keys.front();
  if (!span)
    return {{keys.size(), width}};
  if (span < width)
    return raster_detail::compact(keys, width);
  if (!raster_detail::dense_ok(keys.size(), span, width))
    return raster_detail::sweep(keys, width);
  return raster_detail::dense(keys, static_cast<unsigned>(width),
                              static_cast<unsigned>(span));
}
} // namespace research::algorithms::intervals
