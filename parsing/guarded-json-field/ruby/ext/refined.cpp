#include "guard.hpp"
#include <arm_neon.h>

namespace guarded {
// The complete line boundary is already known. No second newline search.
bool fixed_line(View line, View query) {
  Pos p = line.data();
  if (line.size() < value_offset ||
      std::memcmp(p, opening.data(), opening.size()) != 0 ||
      !eight_digits(p + opening.size()) || !digit(p[15]) || !digit(p[16]) ||
      !digit(p[17]) || std::memcmp(p + 18, field.data(), field.size()) != 0)
    return lookup(line, query);
  size_t stop = std::min(line.size(), value_offset + value_limit + 1);
  for (size_t i = value_offset; i < stop; ++i) {
    if (p[i] == '"') return line.substr(value_offset,i-value_offset) == query;
    if (p[i] == '\\') break;
  }
  return lookup(line, query);
}

template<class Match> size_t enumerate(View input, Match match) {
  Pos p = input.data(), start = p, end = p + input.size();
  uint8x16_t lf = vdupq_n_u8('\n');
  size_t count = 0;
  auto collect = [&](Pos limit) {
    while (p < limit) {
      Pos next = newline(p,limit);
      if (next == limit) { p = limit; break; }
      count += match(View(start,next-start));
      p = start = next+1;
    }
  };
  while (end - p >= 64) {
    auto bytes = reinterpret_cast<const uint8_t *>(p);
    auto a = vceqq_u8(vld1q_u8(bytes),lf);
    auto b = vceqq_u8(vld1q_u8(bytes+16),lf);
    auto c = vceqq_u8(vld1q_u8(bytes+32),lf);
    auto d = vceqq_u8(vld1q_u8(bytes+48),lf);
    if (vmaxvq_u8(vorrq_u8(vorrq_u8(a,b),vorrq_u8(c,d)))) collect(p+64);
    else p += 64;
  }
  collect(end);
  if (start < end) count += match(View(start,end-start));
  return count;
}

extern "C" int64_t gj_refined(unsigned method, const char *p, size_t n, const char *v, size_t m) noexcept {
  try {
    View input(p,n), query(v,m);
    switch (method) {
      case 0: return enumerate(input,[&](View s){ return fixed_line(s,query); });
      case 1: return enumerate(input,[&](View s){ return plain(s,query); });
      case 2: return enumerate(input,[&](View s){ return lookup(s,query); });
    }
  } catch (const std::exception &) {}
  return -1;
}
}
