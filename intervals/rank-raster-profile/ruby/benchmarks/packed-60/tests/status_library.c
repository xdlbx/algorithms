/* A controlled test double for statuses that are impractical to trigger by
 * exhausting the host. No benchmark or installed package loads this library. */
#include <stddef.h>
#include <stdint.h>

int rr_profile(const void *input, size_t n, uint64_t width,
               uint64_t *out, size_t capacity, size_t *used) {
    (void)input; (void)n; (void)out;
    if (width == 4) { *used = capacity + 1; return 0; }
    return (int)width;
}
int rr_control(unsigned mode, const void *input, size_t n, uint64_t w,
               uint64_t *out, size_t cap, size_t *used) {
    (void)mode;
    return rr_profile(input, n, w, out, cap, used);
}
#ifndef WITHOUT_CHALLENGE
int rr_challenge(unsigned mode, const void *input, size_t n, uint64_t w,
                 uint64_t *out, size_t cap, size_t *used) {
    return rr_control(mode, input, n, w, out, cap, used);
}
#endif
