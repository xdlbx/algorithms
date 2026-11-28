// Plain downstream API, independent of the package's own test executable.
#include "rank_raster_profile.hpp"
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
#if defined(_M_ARM64) || defined(__aarch64__)
    std::cout << "ARM64\n";
#elif defined(_M_X64) || defined(__x86_64__)
    std::cout << "X64\n";
#else
#error Unsupported consumer architecture
#endif
    std::uint64_t width;
    std::size_t n;
    while (std::cin >> width >> n) {
        std::vector<std::uint64_t> keys(n);
        for (auto& key : keys)
            if (!(std::cin >> key)) return 2;
        auto profile = research::algorithms::intervals::rank_raster_profile(keys, width);
        for (const auto& [peak, count] : profile)
            std::cout << peak << '=' << count << ' ';
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 2;
}
