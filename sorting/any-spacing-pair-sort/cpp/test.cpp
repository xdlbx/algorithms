#include "sort.hpp"
#include <limits>
#include <random>
#include <stdexcept>

int main() {
    using namespace sorting_research;
    std::mt19937_64 rng(8451);
    auto check = [](Keys input) {
        auto expected = input;
        std::sort(expected.begin(), expected.end());
        any_spacing_pair_sort(input);
        if (input != expected) throw std::runtime_error("sort mismatch");
    };
    check({});
    check({std::numeric_limits<Key>::max(), 0, 0, Key{1} << 63});
    check({15,24,8,10});
    check({34,17,42,1,10,22});
    for (std::size_t n = 0; n < 256; ++n) {
        Keys a(n), b(n), d(n);
        for (std::size_t i = 0; i < n; ++i) {
            a[i] = rng();
            b[i] = rng() % 8;
            d[i] = 24 + i*5 + rng()%5;
        }
        std::shuffle(d.begin(), d.end(), rng);
        check(a); check(b); check(d);
    }
}
