#pragma once
#include "lookup.hpp"
#include <algorithm>

namespace guarded {
inline constexpr View opening = "{\"id\":\"";
inline constexpr View field = "\",\"type\":\"";
inline constexpr size_t value_offset = opening.size() + 11 + field.size();
inline constexpr size_t value_limit = 64;

inline bool digit(char c) { return c >= '0' && c <= '9'; }

// For eight ASCII bytes, every high nibble must be 3 and adding six to
// the low nibbles must not carry into bit 4. Each lane adds at most 21.
inline bool eight_digits(Pos p) {
  uint64_t word;
  std::memcpy(&word, p, sizeof word);
  constexpr uint64_t high = 0xf0f0f0f0f0f0f0f0ULL;
  constexpr uint64_t low = 0x0f0f0f0f0f0f0f0fULL;
  return (word & high) == 0x3030303030303030ULL &&
         (((word & low) + 0x0606060606060606ULL) & 0x1010101010101010ULL) == 0;
}

inline size_t guarded_count(View input, View query) {
  size_t count = 0;
  Pos p = input.data(), end = p + input.size();
  while (p < end) {
    Pos search = p;
    bool hit = false;
    bool resolved = false;
    if (static_cast<size_t>(end - p) >= value_offset &&
        std::memcmp(p, opening.data(), opening.size()) == 0 &&
        eight_digits(p + opening.size()) && digit(p[15]) && digit(p[16]) && digit(p[17]) &&
        std::memcmp(p + 18, field.data(), field.size()) == 0) {
      Pos value = p + value_offset;
      Pos stop = value + std::min<size_t>(end - value, value_limit + 1);
      for (Pos q = value; q < stop; ++q) {
        if (*q == '\\' || static_cast<unsigned char>(*q) < 0x20) break;
        if (*q == '"') {
          hit = View(value, q - value) == query;
          search = q + 1;
          resolved = true;
          break;
        }
      }
    }
    Pos lf = newline(search, end);
    count += resolved ? hit : lookup(View(p, lf - p), query);
    p = lf == end ? end : lf + 1;
  }
  return count;
}

inline bool plain(View line, View query) {
  size_t pos = 0;
  auto consume = [&](View literal) {
    for (char c : literal) if (pos == line.size() || line[pos++] != c) return false;
    return true;
  };
  if (!consume(opening)) return lookup(line, query);
  for (int i = 0; i < 11; ++i)
    if (pos == line.size() || !digit(line[pos++])) return lookup(line, query);
  if (!consume(field)) return lookup(line, query);
  const size_t start = pos;
  while (pos < line.size() && pos - start <= value_limit) {
    if (line[pos] == '"') return line.substr(start, pos - start) == query;
    if (line[pos++] == '\\') break;
  }
  return lookup(line, query);
}
}
