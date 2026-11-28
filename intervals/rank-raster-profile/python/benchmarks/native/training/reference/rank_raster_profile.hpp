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
inline RasterProfile dense(Keys keys,unsigned width,unsigned span){
  const unsigned n=static_cast<unsigned>(keys.size());
  const unsigned rows=(span+width)/width+1;
  std::vector<Rank> arena(std::size_t(rows+1)*width);
  Rank* prefix=arena.data()+width;
  Word origin=keys.front();
  for(std::size_t i=0;i<keys.size();++i)prefix[keys[i]-origin+1]=static_cast<Rank>(i+1);
  Rank last=0;
  for(unsigned t=1;t<=span+1;++t){last=std::max(last,prefix[t]);prefix[t]=last;}
  std::fill(prefix+span+1,arena.data()+arena.size(),n);
  std::vector<Rank> peaks(width);
  for(unsigned row=0;row<rows;++row){
    const Rank* lo=arena.data()+std::size_t(row)*width;
    const Rank* hi=lo+width;
    for(unsigned p=0;p<width;++p)peaks[p]=std::max(peaks[p],hi[p]-lo[p]);
  }
  return frequencies(peaks);
}
} // namespace raster_detail
// Return (maximum bucket occupancy, number of phases) sorted by occupancy.
inline RasterProfile rank_raster_profile(std::span<const std::uint64_t> keys,
                                         std::uint64_t width) {
  if (!width)
    throw std::invalid_argument("positive width required");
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
