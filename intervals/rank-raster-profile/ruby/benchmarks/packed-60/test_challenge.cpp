// Compile with challenge.cpp. The independent oracle actually groups events
// into physical bins for every phase; it does not use frequencies or a CDF.
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <limits>
#include <map>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

using Word = std::uint64_t;
using Size = std::size_t;
using Keys = std::vector<Word>;
extern "C" int rr_challenge(unsigned, const void *, Size, Word, Word *, Size, Size *);

namespace {
constexpr Word top = std::numeric_limits<Word>::max();
Size fixtures = 0, checked_modes = 0;

Keys physical(const Keys &keys, Word w) {
    if (keys.empty() || keys.front() == keys.back()) return {keys.size(), w};
    std::map<Word, Word> histogram;
    for (Word phase = 0; phase < w; ++phase) {
        Word previous = 0, run = 0, peak = 0;
        bool previous_negative = false;
        for (Word key : keys) {
            const Word q = key / w;
            const bool before = key % w < phase;
            const bool negative = before && q == 0;
            const Word bin = q - static_cast<Word>(before && !negative);
            if (run && (negative != previous_negative || bin != previous)) run = 0;
            peak = std::max(peak, ++run);
            previous_negative = negative;
            previous = bin;
        }
        ++histogram[peak];
    }
    Keys result;
    for (const auto &[peak, phases] : histogram) {
        result.push_back(peak);
        result.push_back(phases);
    }
    return result;
}

void verify(const Keys &keys, Word w) {
    const Keys expected = physical(keys, w);
    const Size offset = fixtures % 8;
    std::vector<unsigned char> packed(offset + keys.size() * sizeof(Word));
    if (!keys.empty()) std::memcpy(packed.data() + offset, keys.data(), keys.size() * sizeof(Word));
    const void *input = keys.empty() ? nullptr : packed.data() + offset;
    const Size cap = static_cast<Size>(std::min<Word>(w, keys.size() + 1));
    for (unsigned mode = 1; mode <= 7; ++mode) {
        Keys out(2 * cap + 2, top);
        Size used = 0;
        int status = rr_challenge(mode, input, keys.size(), w, out.data() + 1, cap, &used);
        if (status || used != expected.size() / 2 || out.front() != top ||
            !std::equal(expected.begin(), expected.end(), out.begin() + 1) ||
            !std::all_of(out.begin() + 1 + expected.size(), out.end(), [](Word v){ return v == top; }))
            throw std::runtime_error("full profile or output guard failed, fixture " +
                                     std::to_string(fixtures) + " mode " + std::to_string(mode));
        ++checked_modes;
    }
    ++fixtures;
}

void enumerate(Keys &keys, Word start) {
    for (Word w = 1; w <= 8; ++w) verify(keys, w);
    if (keys.size() == 6) return;
    for (Word x = start; x <= 4; ++x) {
        keys.push_back(x);
        enumerate(keys, x);
        keys.pop_back();
    }
}

void check_errors() {
    const Word ascending[] = {1, 2, 3};
    const Word invalid_high[] = {10, 80, 12};
    const Word invalid_low[] = {10, 8, 12};
    const Word sparse[] = {0, 33};
    const Word valid[] = {0, 32};
    for (unsigned mode = 1; mode <= 7; ++mode) {
        auto expect = [mode](int expected, bool resets_used, const Word *input,
                             Size n, Word w, Size cap) {
            Keys output(12, top);
            Size used = 11;
            const int status = rr_challenge(mode, input, n, w, output.data(), cap, &used);
            if (status != expected || used != (resets_used ? 0u : 11u) ||
                !std::all_of(output.begin(), output.end(), [](Word v){ return v == top; }))
                throw std::runtime_error("error-path contract failed, mode " + std::to_string(mode));
        };
        expect(2, false, ascending, 3, 0, 4);
        expect(2, false, ascending, 3, 4, 3);
        expect(2, false, nullptr, 3, 4, 4);
        expect(2, true, invalid_high, 3, 4, 4);
        expect(2, true, invalid_low, 3, 4, 4);
        expect(1, true, sparse, 2, 1, 1);
        expect(1, true, valid, 2, 65'537, 3);
        expect(1, false, ascending, std::numeric_limits<Size>::max(), 4, 4);
        Keys large((1u << 18) + 1);
        large.back() = 4u << 20;
        expect(1, true, large.data(), large.size(), 1, 1);
        Word out[8] = {};
        Size used = 0;
        if (rr_challenge(mode, ascending, 3, 4, nullptr, 4, &used) != 2 ||
            rr_challenge(mode, ascending, 3, 4, out, 4, nullptr) != 2)
            throw std::runtime_error("null output accepted");
    }
    Word out[8] = {};
    Size used = 0;
    for (unsigned invalid : {0u, 8u, 999u})
        if (rr_challenge(invalid, ascending, 3, 4, out, 4, &used) != 2)
            throw std::runtime_error("unknown mode accepted");
}
} // namespace

int main() {
    Keys keys;
    enumerate(keys, 0);
    std::mt19937_64 random(0x60c0ffee);
    for (Size trial = 0; trial < 96; ++trial) {
        Keys sample(2 + random() % 333);
        Word x = 0;
        for (Word &key : sample) {
            x += (random() % 3 == 0 ? random() % 10 : 0);
            key = x;
        }
        if (trial % 2) for (Word &key : sample) key += top - x;
        verify(sample, 1 + random() % 93);
    }
    for (Size n : {65'535, 65'536, 65'537}) {
        Keys ties(n, top - 1);
        ties.back() = top;
        for (Word w : {1, 2, 9}) verify(ties, w);
    }
    verify({}, top);
    verify({top}, top);
    verify({top, top, top}, top);
    verify({0, 32}, 3);  // Exactly the 16*n dense-span limit.
    verify({top - 5, top - 2, top}, 65'536);
    Keys last_dense((1u << 18) + 1);
    last_dense.back() = (4u << 20) - 1;
    verify(last_dense, 1);
    check_errors();
    std::cout << fixtures << " synthetic fixtures, " << checked_modes <<
        " complete profiles, seven modes, unaligned input and ABI guards passed\n";
}
