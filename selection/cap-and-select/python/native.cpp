#include <algorithm>
#include <array>
#include <cstddef>
#include <cstdint>
#include <vector>

namespace {

using Value = std::uint32_t;
using Count = std::size_t;
constexpr Count ranks_per_call = 4;
constexpr std::size_t spill = 256;
using Histogram = std::array<Count, spill + 1>;

void select_with_nth(std::vector<Value> &data, const Count *ranks, Value *out) {
    std::array<Count, ranks_per_call> order{0, 1, 2, 3};
    std::sort(order.begin(), order.end(), [&](Count a, Count b) { return ranks[a] < ranks[b]; });
    Count begin = 0;
    for (auto i : order) {
        auto at = data.begin() + ranks[i];
        std::nth_element(data.begin() + begin, at, data.end());
        out[i] = *at;
        begin = ranks[i];
    }
}

template <Count lanes>
void capped(const Value *values, Count size, const Count *ranks, Value *out) {
    std::array<Histogram, lanes> counts{};
    Count i = 0;
    for (; size - i >= lanes; i += lanes) {
        for (Count lane = 0; lane < lanes; ++lane) {
            ++counts[lane][std::min<Value>(values[i + lane], spill)];
        }
    }
    for (; i < size; ++i) ++counts[0][std::min<Value>(values[i], spill)];

    for (Count lane = 1; lane < lanes; ++lane) {
        for (Count bucket = 0; bucket <= spill; ++bucket) {
            counts[0][bucket] += counts[lane][bucket];
        }
    }
    const Count first_tail = size - counts[0][spill];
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
        tail.reserve(counts[0][spill]);
        for (Count at = 0; at < size; ++at) {
            if (values[at] >= spill) tail.push_back(values[at]);
        }
        select_with_nth(tail, adjusted.data(), out);
    }
    for (Count r = 0; r < ranks_per_call; ++r) {
        if (ranks[r] >= first_tail) continue;
        Count remaining = ranks[r];
        for (Value bucket = 0; bucket < spill; ++bucket) {
            if (remaining < counts[0][bucket]) {
                out[r] = bucket;
                break;
            }
            remaining -= counts[0][bucket];
        }
    }
}

} // namespace

extern "C" {

int quantile_striped(const Value *values, Count size, const Count *ranks, Value *out) noexcept {
    try {
        capped<4>(values, size, ranks, out);
        return 0;
    } catch (...) {
        return -1;
    }
}

int quantile_scalar(const Value *values, Count size, const Count *ranks, Value *out) noexcept {
    try {
        capped<1>(values, size, ranks, out);
        return 0;
    } catch (...) {
        return -1;
    }
}

int quantile_nth(const Value *values, Count size, const Count *ranks, Value *out) noexcept {
    try {
        std::vector<Value> copy(values, values + size);
        select_with_nth(copy, ranks, out);
        return 0;
    } catch (...) {
        return -1;
    }
}

int quantile_radix(const Value *values, Count size, const Count *ranks, Value *out) noexcept {
    // Four byte levels. Ranks with the same prefix share its histogram.
    std::array<Value, ranks_per_call> prefixes{};
    std::array<Count, ranks_per_call> remaining{};
    std::copy_n(ranks, ranks_per_call, remaining.begin());
    Value mask = 0;
    for (int shift = 24; shift >= 0; shift -= 8) {
        std::array<Value, ranks_per_call> next = prefixes;
        std::array<bool, ranks_per_call> done{};
        for (Count r = 0; r < ranks_per_call; ++r) {
            if (done[r]) continue;
            std::array<Count, 256> histogram{};
            for (Count i = 0; i < size; ++i) {
                if ((values[i] & mask) == prefixes[r]) ++histogram[(values[i] >> shift) & 255];
            }
            for (Count j = r; j < ranks_per_call; ++j) {
                if (prefixes[r] != prefixes[j]) continue;
                Value bucket = 0;
                while (remaining[j] >= histogram[bucket]) remaining[j] -= histogram[bucket++];
                next[j] |= bucket << shift;
                done[j] = true;
            }
        }
        prefixes = next;
        mask |= Value{255} << shift;
    }
    std::copy(prefixes.begin(), prefixes.end(), out);
    return 0;
}

} // extern "C"
