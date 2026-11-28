#ifndef RESEARCH_RANK_RASTER_H
#define RESEARCH_RANK_RASTER_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Ascending native-endian uint64 ticks, possibly unaligned. result receives
   (peak, phase count) word pairs. Provide min(width,n+1) pairs. Return 0 on
   success, 1 when the caller should use a sparse solver, 2 for an invalid
   argument, or 3 for allocation failure. Input and output must be disjoint. */
int rr_profile(const void *ticks, size_t n, uint64_t width,
               uint64_t *result, size_t capacity, size_t *used);
#ifdef __cplusplus
}
#endif
#endif
