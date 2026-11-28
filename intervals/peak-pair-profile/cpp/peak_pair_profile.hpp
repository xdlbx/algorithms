#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <limits>
#include <span>
#include <stdexcept>
#include <utility>
#include <vector>

namespace research::algorithms::intervals {
using PeakProfile = std::vector<std::pair<std::size_t, std::uint64_t>>;
namespace peak_detail {
using Word = std::uint64_t;
using Keys = std::span<const Word>;
using Index = std::size_t;
constexpr auto maximum_word = std::numeric_limits<Word>::max();
struct Bucket {
  Index first = 0, last = 0;
  Word origin = 0;
  Index size() const { return last - first; }
};
struct Pair {
  Bucket left, right;
  Index size() const { return left.size() + right.size(); }
};
inline Word saturating_add(Word value, Word offset) {
  return value > maximum_word - offset ? maximum_word : value + offset;
}
inline Index lower(Keys keys, Word key) {
  return std::lower_bound(keys.begin(), keys.end(), key) - keys.begin();
}
inline Index upper(Keys keys, Word key) {
  return std::upper_bound(keys.begin(), keys.end(), key) - keys.begin();
}
inline Bucket lookup(Keys keys, Word origin, Word width) {
  return {lower(keys, origin), upper(keys, saturating_add(origin, width - 1)),
          origin};
}
inline Index half_up(Index population) {
  return population / 2 + population % 2;
}
inline Index phase_floor(Keys keys, Word width) {
  Index floor = 1, samples = std::min<Index>(keys.size(), 33),
        divisor = std::max<Index>(1, samples - 1);
  for (Index sample = 0; sample < samples; sample++) {
    Index extent = keys.size() - 1, index = extent / divisor * sample +
                                            extent % divisor * sample / divisor;
    Word x = keys[index], base = x - x % width;
    Index lo = lower(keys, x), same = upper(keys, x) - lo;
    Index window = upper(keys, saturating_add(x, width - 1)) - lo;
    floor = std::max({floor, same, half_up(window),
                      half_up(lookup(keys, base, width).size())});
  }
  return floor;
}
inline std::vector<Pair> candidates(Keys keys, Word width, Index floor) {
  std::vector<Pair> pairs;
  bool seen = false;
  Word previous = 0;
  auto keep = [&](Bucket a, Bucket b) {
    if (a.size() + b.size() > floor)
      pairs.push_back({a, b});
  };
  // Any group of floor+1 consecutive keys hits one of these zero-based ranks.
  for (Index i = floor; i < keys.size(); i += floor + 1) {
    Word base = keys[i] - keys[i] % width;
    if (seen && previous == base)
      continue;
    Bucket here = lookup(keys, base, width);
    if (!seen || base - previous != width)
      keep(base >= width ? lookup(keys, base - width, width) : Bucket{}, here);
    keep(here, base <= maximum_word - width ? lookup(keys, base + width, width)
                                            : Bucket{});
    seen = true;
    previous = base;
  }
  return pairs;
}
// Report changes in the local maximum's contribution at phase residue+1.
template <class Emit>
inline void changes(Keys keys, Word width, Pair pair, Index floor, Emit emit) {
  Bucket left = pair.left, right = pair.right;
  Index i = left.first, j = right.first, load = left.size();
  Index old = std::max(load, floor);
  emit(Word(0), old);
  while (i < left.last || j < right.last) {
    Word a = i == left.last ? width : keys[i] - left.origin,
         b = j == right.last ? width : keys[j] - right.origin,
         point = std::min(a, b);
    if (point == width - 1)
      break;
    if (a == point)
      do {
        --load;
        ++i;
      } while (i < left.last && keys[i] - left.origin == point);
    if (b == point)
      do {
        ++load;
        ++j;
      } while (j < right.last && keys[j] - right.origin == point);
    Index next = std::max(floor, load);
    if (next != old) {
      emit(point + 1, next);
      old = next;
    }
  }
}
inline PeakProfile pack(const std::vector<Word> &counts) {
  PeakProfile result;
  for (Index h = 0; h < counts.size(); ++h)
    if (counts[h])
      result.emplace_back(h, counts[h]);
  return result;
}
inline PeakProfile accumulate(Keys keys, Word width, Index floor,
                              const std::vector<Pair> &pairs) {
  if (pairs.empty())
    return {{floor, width}};
  Index bound = floor;
  for (auto pair : pairs)
    bound = std::max(bound, pair.size());
  std::vector<Word> counts(bound + 1);
  if (width <= 2048 &&
      (width <= 64 || pairs.size() * width <= 8 * (keys.size() + width))) {
    std::vector<Index> peak(width, floor);
    for (auto pair : pairs) {
      Index begin = 0, height = floor;
      auto paint = [&](Word end, Index next) {
        if (height > floor)
          for (auto p = begin; p < end; ++p)
            peak[p] = std::max(peak[p], height);
        begin = end;
        height = next;
      };
      changes(keys, width, pair, floor, paint);
      paint(width, floor);
    }
    for (auto level : peak)
      ++counts[level];
    return pack(counts);
  }
  struct Event {
    Word phase;
    Index pair, height;
  };
  std::vector<Event> events;
  std::vector<Index> live(pairs.size()), frequency(bound + 1);
  Index top = floor;
  for (Index id = 0; id < pairs.size(); ++id) {
    changes(keys, width, pairs[id], floor, [&](Word phase, Index h) {
      if (phase == 0)
        live[id] = h;
      else
        events.push_back({phase, id, h});
    });
    ++frequency[live[id]];
    top = std::max(top, live[id]);
  }
  std::sort(events.begin(), events.end(),
            [](const auto &a, const auto &b) { return a.phase < b.phase; });
  Word last = 0;
  for (Index i = 0; i < events.size();) {
    Word phase = events[i].phase;
    counts[top] += phase - last;
    do {
      auto event = events[i++];
      --frequency[live[event.pair]];
      ++frequency[event.height];
      live[event.pair] = event.height;
      top = std::max(top, event.height);
    } while (i < events.size() && events[i].phase == phase);
    while (top > floor && !frequency[top])
      --top;
    last = phase;
  }
  counts[top] += width - last;
  return pack(counts);
}
} // namespace peak_detail

// Sorted (peak occupancy, number of phases) pairs for ascending uint64 keys.
inline PeakProfile peak_pair_profile(std::span<const std::uint64_t> keys,
                                     std::uint64_t width) {
  if (!width)
    throw std::invalid_argument("positive width required");
  if (keys.empty())
    return {{0, width}};
  auto floor = peak_detail::phase_floor(keys, width);
  return peak_detail::accumulate(keys, width, floor,
                                 peak_detail::candidates(keys, width, floor));
}
} // namespace research::algorithms::intervals
