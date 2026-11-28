#include "rank_raster_profile.hpp"

#include <array>
#include <cstddef>
#include <cstdint>
#include <iostream>

int main() {
    // Seconds after noon. The first pickup falls just before a five-minute boundary.
    constexpr std::array<std::uint64_t, 3> pickups{299, 300, 301};
    constexpr std::uint64_t bin_seconds = 300;
    constexpr std::size_t alert_threshold = 2;
    std::uint64_t alerting_offsets = 0;

    const auto profile = research::algorithms::intervals::rank_raster_profile(pickups, bin_seconds);
    for (const auto& [peak, offsets] : profile) {
        std::cout << offsets << " alignments have a busiest bin of " << peak << " pickups.\n";
        if (peak > alert_threshold) {
            alerting_offsets += offsets;
        }
    }
    std::cout << "The alert fires for " << alerting_offsets << " of " << bin_seconds
              << " possible clock offsets.\n";
}
