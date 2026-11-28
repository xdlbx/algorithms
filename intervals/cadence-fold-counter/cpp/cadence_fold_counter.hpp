#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <span>
#include <stdexcept>
#include <utility>
#include <vector>

namespace research::algorithms::intervals {
namespace cadence_detail {
using Word = std::uint64_t;

// Build the union of excluded cyclic arcs inside the still viable interval.
class Exclusions {
public:
  explicit Exclusions(Word width) : width_(width), right_(width - 1) {}
  bool add(Word anchor, Word deficit) {
    if (!multiple_ && first_size_ == 0) {
      first_anchor_ = anchor;
      first_size_ = deficit;
      return true;
    }
    if (!multiple_) {
      multiple_ = true;
      split(first_anchor_, first_size_);
    }
    split(anchor, deficit);
    return !empty_;
  }
  Word remaining() {
    if (!multiple_)
      return width_ - first_size_;
    if (empty_)
      return 0;
    std::sort(interior_.begin(), interior_.end());
    Word next = left_, valid = 0;
    for (auto [begin, end] : interior_) {
      if (end < next)
        continue;
      if (begin > right_)
        break;
      if (begin > next)
        valid += begin - next;
      if (end >= right_)
        return valid;
      next = end + 1;
    }
    return valid + (right_ - next + 1);
  }

private:
  void split(Word anchor, Word deficit) {
    Word end = anchor % width_, after = end + 1;
    if (deficit <= after)
      remove(after - deficit, end);
    else {
      remove(0, end);
      if (!empty_)
        remove(width_ - (deficit - after), width_ - 1);
    }
  }
  void remove(Word begin, Word end) {
    if (empty_ || end < left_ || right_ < begin)
      return;
    if (begin <= left_) {
      if (end >= right_)
        empty_ = true;
      else
        left_ = end + 1;
    } else if (end >= right_)
      right_ = begin - 1;
    else
      interior_.emplace_back(begin, end);
  }
  Word width_, left_ = 0, right_, first_anchor_ = 0, first_size_ = 0;
  bool multiple_ = false, empty_ = false;
  std::vector<std::pair<Word, Word>> interior_;
};
} // namespace cadence_detail

// Count phases for which each width-wide bin contains at most capacity keys.
// Input is nondecreasing. Subtracting neighboring uint64 coordinates is exact.
inline std::uint64_t cadence_fold_count(std::span<const std::uint64_t> keys,
                                        std::uint64_t width,
                                        std::size_t capacity) {
  if (!width || !capacity)
    throw std::invalid_argument("positive width and capacity required");
  if (keys.size() <= capacity)
    return width;
  cadence_detail::Exclusions forbidden(width);
  const auto limit = keys.size() - capacity;
  for (std::size_t chain = 0; chain < std::min(capacity, limit); ++chain) {
    auto anchor = keys[chain];
    std::uint64_t deficit = 0;
    for (auto index = chain; index < limit; index += capacity) {
      auto next = keys[index + capacity], gap = next - keys[index];
      if (gap <= width) {
        // deficit + width - gap reaches the full circle iff deficit >= gap.
        if (gap <= deficit)
          return 0;
        deficit += width - gap;
      } else {
        if (deficit && !forbidden.add(anchor, deficit))
          return 0;
        anchor = next;
        deficit = 0;
      }
    }
    if (deficit && !forbidden.add(anchor, deficit))
      return 0;
  }
  return forbidden.remaining();
}
} // namespace research::algorithms::intervals
