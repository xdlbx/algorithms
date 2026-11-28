#include <cstddef>
#include <cstdint>
extern "C" int bench_sort_u64(void*,std::size_t,int) noexcept;
// Adapter lets the shipping loaders use their normal, identical input/output conversions
// while dispatching to the original study's copied-vector std::sort control.
extern "C" std::uint32_t mwps_abi_version() { return 1; }
extern "C" int mwps_sort_u64_v1(void* p, std::size_t n) {
    const int status = bench_sort_u64(p, n, 1);
    return status == 4 ? 1 : status;
}
