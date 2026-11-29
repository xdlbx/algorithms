// Mechanism diagnostic for ARM64. Return a sum of positions so a compiler
// cannot replace enumeration with a count of newline bytes.
#include <arm_neon.h>
#include <cstddef>
#include <cstdint>
#include <cstring>

extern "C" uint64_t newline_positions(const char *b, size_t n, unsigned method) {
  const char *p = b, *end = b+n;
  uint64_t sum = 0;
  auto collect = [&](const char *limit) {
    while (p < limit) {
      const char *next = static_cast<const char *>(memchr(p, '\n', limit-p));
      if (!next) { p = limit; break; }
      sum += static_cast<uint64_t>(next-b) + 1;
      p = next+1;
    }
  };
  if (method == 1) {
    auto lf = vdupq_n_u8('\n');
    while (end-p >= 64) {
      auto bytes = reinterpret_cast<const uint8_t *>(p);
      auto a = vceqq_u8(vld1q_u8(bytes),lf);
      auto b1 = vceqq_u8(vld1q_u8(bytes+16),lf);
      auto c = vceqq_u8(vld1q_u8(bytes+32),lf);
      auto d = vceqq_u8(vld1q_u8(bytes+48),lf);
      if (vmaxvq_u8(vorrq_u8(vorrq_u8(a,b1),vorrq_u8(c,d)))) collect(p+64);
      else p += 64;
    }
  }
  collect(end);
  return sum;
}
