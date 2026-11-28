#include "mean_width_pair_sort.h"
#include <string.h>

int main(void) {
    uint64_t values[] = {UINT64_MAX, 2, 0, 2, 1};
    const uint64_t expected[] = {0, 1, 2, 2, UINT64_MAX};
    unsigned char bytes[sizeof(values) + 1];
    memcpy(bytes+1, values, sizeof(values));
    if (mwps_abi_version() != 1 || mwps_sort_u64_v1(NULL, 0) != MWPS_TRIVIAL ||
        mwps_sort_u64_v1(NULL, 1) != MWPS_INVALID_ARGUMENT) return 1;
    if (mwps_sort_u64_v1(bytes+1, SIZE_MAX) != MWPS_INVALID_ARGUMENT ||
        memcmp(bytes+1, values, sizeof(values))) return 2;
    if (mwps_sort_u64_v1(bytes+1, 5) != MWPS_COLLISION_FALLBACK ||
        memcmp(bytes+1, expected, sizeof(values))) return 3;
    return 0;
}
