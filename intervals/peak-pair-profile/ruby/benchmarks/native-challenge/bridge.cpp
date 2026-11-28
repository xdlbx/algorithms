#include "../../../python/benchmarks/native/peak.hpp"
#include <cstring>
// Diagnostic bridge uses identical pre-existing C++ kernels, including the cost
// of adapting a packed native-word buffer to their std::vector input.
extern "C" std::size_t peak_challenge(const void *data, std::size_t n, U w, unsigned method, U *out) {
    if (!data || !out || !w || method > 2) return 0;
    V xs(n);
    std::memcpy(xs.data(), data, n * sizeof(U));
    auto fn = (method == 0 ? window_filter : method == 1 ? static_hist : aligned<true>);
    const auto result = fn(xs,w);
    std::size_t i=0;
    for(auto item:result){out[i++]=item.first;out[i++]=item.second;}
    return result.size();
}
