#include <stdint.h>
#include <stddef.h>
#if defined(__aarch64__) || defined(_M_ARM64)
#include <arm_neon.h>
#define SMALL_TABLE_NEON 1
#endif

static int present(const uint8_t *valid, size_t bit) {
    return !valid || ((valid[bit / 8] >> (bit % 8)) & 1u);
}

/* Arrow's invalid slots can hold arbitrary bytes. Load a code only after
   testing validity, except in a run known to consist of valid slots. */
static uint64_t scalar_table(const int32_t *codes, size_t n, const uint8_t *lut, size_t slots) {
    uint64_t total = 0;
    for (size_t i = 0; i < n; i++) {
        uint32_t id = (uint32_t)codes[i];
        if (id < slots) total += lut[id];
    }
    return total;
}

static uint64_t vector_table(const int32_t *codes, size_t n,
                             const uint8_t *lut, size_t slots) {
    uint64_t total = 0;
#if SMALL_TABLE_NEON
    if (slots <= 16) {
        /* The caller always supplies at least 16 padded table bytes. */
        const uint8x16_t table = vld1q_u8(lut);
        while (n >= 16) {
            uint16x8_t lo = vcombine_u16(vmovn_u32(vreinterpretq_u32_s32(vld1q_s32(codes))),
                                        vmovn_u32(vreinterpretq_u32_s32(vld1q_s32(codes + 4))));
            uint16x8_t hi = vcombine_u16(vmovn_u32(vreinterpretq_u32_s32(vld1q_s32(codes + 8))),
                                        vmovn_u32(vreinterpretq_u32_s32(vld1q_s32(codes + 12))));
            uint8x16_t ids = vcombine_u8(vmovn_u16(lo), vmovn_u16(hi));
            total += vaddlvq_u8(vqtbl1q_u8(table, ids));
            n -= 16;
            codes += 16;
        }
    }
#else
    (void)slots;
#endif
    return total + scalar_table(codes, n, lut, slots);
}

enum { SCALAR, VECTOR, POSITIVE, ADAPTIVE };
enum { LOOKUP, EQUAL, EXCLUDE, NONE, ALL };

static uint64_t clean_run(const int32_t *codes, size_t n, const uint8_t *lut,
                          size_t slots, unsigned mode, unsigned path, int32_t key) {
    if (path == NONE) return 0;
    if (path == ALL) return n;
    if (path == LOOKUP)
        return mode == SCALAR ? scalar_table(codes, n, lut, slots) : vector_table(codes, n, lut, slots);
    uint64_t matches = 0;
    for (size_t i = 0; i < n; i++) matches += codes[i] == key;
    return path == EXCLUDE ? n - matches : matches;
}

/* The public Python boundary requires a valid Arrow array. Every present
   index is in [0,slots) as stipulated by the Arrow dictionary contract. */
uint64_t count_dictionary(const int32_t *codes, const uint8_t *valid,
                          size_t offset, size_t length, const uint8_t *lut,
                          size_t slots, unsigned mode) {
    if (!length) return 0;
    unsigned path = LOOKUP;
    int32_t key = 0;
    if (slots <= INT32_MAX && (mode == POSITIVE || mode == ADAPTIVE)) {
        size_t accepts = 0;
        int32_t last_yes = 0, last_no = 0;
        for (size_t k = 0; k < slots; k++) {
            if (lut[k]) { accepts++; last_yes = (int32_t)k; }
            else last_no = (int32_t)k;
        }
        if (mode == ADAPTIVE && accepts == 0) path = NONE;
        else if (mode == ADAPTIVE && accepts == slots) path = ALL;
        else if (accepts == 1) { path = EQUAL; key = last_yes; }
        else if (mode == ADAPTIVE && slots - accepts == 1) { path = EXCLUDE; key = last_no; }
    }
    if (path == NONE) return 0;
    if (!valid) return clean_run(codes + offset, length, lut, slots, mode, path, key);
    uint64_t total = 0;
    size_t i = offset, end = offset + length;
    while (i < end) {
        if (i % 8 == 0 && end - i >= 8) {
            size_t start = i;
            while (end - i >= 8 && valid[i / 8] == 255) i += 8;
            if (i != start) {
                total += clean_run(codes + start, i - start, lut, slots, mode, path, key);
                continue;
            }
            if (valid[i / 8] == 0) { i += 8; continue; }
        }
        if (present(valid, i) && (uint32_t)codes[i] < slots)
            total += lut[(uint32_t)codes[i]];
        i++;
    }
    return total;
}

/* A direct raw control avoids dictionary construction. Unsigned subtraction
   makes span and range checks defined even across both signed int64 limits. */
uint64_t count_raw(const int64_t *values, const uint8_t *valid, size_t offset,
                   size_t length, const int64_t *wanted, size_t count) {
    if (!count || !length) return 0;
    int64_t lo = wanted[0], hi = wanted[0];
    for (size_t j = 1; j < count; j++) {
        if (wanted[j] < lo) lo = wanted[j];
        if (wanted[j] > hi) hi = wanted[j];
    }
    uint64_t total = 0, span = (uint64_t)hi - (uint64_t)lo, mask = 0;
    if (span < 64) {
        for (size_t j = 0; j < count; j++)
            mask |= UINT64_C(1) << ((uint64_t)wanted[j] - (uint64_t)lo);
    }
    for (size_t j = 0; j < length; j++) {
        size_t i = offset + j;
        if (!present(valid, i)) continue;
        int64_t x = values[i];
        if (count == 1) total += x == lo;
        else if (span < 64) {
            uint64_t diff = (uint64_t)x - (uint64_t)lo;
            total += diff <= span && ((mask >> (diff & 63)) & 1u);
        } else {
            for (size_t k = 0; k < count; k++)
                if (x == wanted[k]) { total++; break; }
        }
    }
    return total;
}
