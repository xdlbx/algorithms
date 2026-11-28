#ifndef MEAN_WIDTH_PAIR_SORT_ABI_H
#define MEAN_WIDTH_PAIR_SORT_ABI_H
#include <stddef.h>
#include <stdint.h>

#if defined(_WIN32)
#  if defined(MWPS_BUILDING)
#    define MWPS_API __declspec(dllexport)
#  else
#    define MWPS_API __declspec(dllimport)
#  endif
#else
#  define MWPS_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

enum mwps_status {
    MWPS_TRIVIAL = 0, MWPS_PLACED = 1, MWPS_PAIRS = 2, MWPS_COLLISION_FALLBACK = 3,
    MWPS_INVALID_ARGUMENT = -1, MWPS_ALLOCATION_FAILED = -2, MWPS_INTERNAL_ERROR = -3
};

/* Returns the major ABI version. */
MWPS_API uint32_t mwps_abi_version(void);

/* Sort n native-endian uint64 words in writable storage. Unaligned bytes are supported.
   The buffer must have at least 8*n bytes. NULL is valid only when n == 0.
   The caller owns the storage and is responsible for exclusive access during the call.
   Returns an mwps_status. On a negative status the input remains unchanged. */
MWPS_API int mwps_sort_u64_v1(void *buffer, size_t n);

#ifdef __cplusplus
}
#endif
#endif
