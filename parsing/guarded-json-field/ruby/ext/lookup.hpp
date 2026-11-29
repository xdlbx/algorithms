#pragma once
#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>
#include <string_view>

namespace guarded {
using View = std::string_view;
using Pos = const char *;

inline Pos newline(Pos begin, Pos end) {
  Pos p = static_cast<Pos>(std::memchr(begin, '\n', end - begin));
  return p ? p : end;
}

// This walker needs already valid JSON. It skips arbitrarily deep values iteratively
// and never converts numbers to a machine type.
inline bool white(char c) { return c == ' ' || c == '\t' || c == '\r' || c == '\n'; }
inline void space(Pos &p, Pos end) { while (p < end && white(*p)) ++p; }

inline unsigned hex4(Pos p) {
  unsigned n = 0;
  for (int i = 0; i < 4; ++i) {
    unsigned char c = static_cast<unsigned char>(p[i]);
    n = (n << 4) | (c <= '9' ? c - '0' : (c | 32) - 'a' + 10);
  }
  return n;
}

inline void emit(std::string &s, unsigned cp) {
  if (cp < 0x80) { s += static_cast<char>(cp); return; }
  unsigned shift = cp < 0x800 ? 6 : cp < 0x10000 ? 12 : 18;
  s += static_cast<char>((shift == 6 ? 0xc0 : shift == 12 ? 0xe0 : 0xf0) | (cp >> shift));
  while (shift) {
    shift -= 6;
    s += static_cast<char>(0x80 | ((cp >> shift) & 63));
  }
}

// Decode only strings that can affect the result. A lone surrogate has no
// Unicode scalar encoding and therefore cannot equal a valid UTF-8 query.
inline bool string_is(Pos &p, Pos end, View query) {
  Pos begin = ++p;
  while (p < end && *p != '"' && *p != '\\') ++p;
  if (p == end) throw std::runtime_error("incomplete string");
  if (*p == '"') return View(begin, (p++) - begin) == query;
  std::string decoded(begin, p);
  while (p < end && *p != '"') {
    char c = *p++;
    if (c != '\\') { decoded += c; continue; }
    if (p == end) throw std::runtime_error("incomplete escape");
    c = *p++;
    switch (c) {
      case 'b': decoded += '\b'; break;
      case 'f': decoded += '\f'; break;
      case 'n': decoded += '\n'; break;
      case 'r': decoded += '\r'; break;
      case 't': decoded += '\t'; break;
      case 'u': {
        if (end - p < 4) throw std::runtime_error("short Unicode escape");
        unsigned cp = hex4(p); p += 4;
        if (cp >= 0xd800 && cp <= 0xdbff && end - p >= 6 && p[0] == '\\' && p[1] == 'u') {
          unsigned low = hex4(p + 2);
          if (low >= 0xdc00 && low <= 0xdfff) {
            cp = 0x10000 + ((cp - 0xd800) << 10) + (low - 0xdc00);
            p += 6;
          }
        }
        emit(decoded, cp); break;
      }
      default: decoded += c;
    }
  }
  if (p == end) throw std::runtime_error("incomplete string");
  ++p;
  return decoded == query;
}

inline void skip_value(Pos &p, Pos end) {
  size_t level = 0;
  while (p < end) {
    char c = *p;
    if (level == 0 && (c == ',' || c == '}')) return;
    ++p;
    if (c == '"') {
      while (p < end && *p != '"') {
        if (*p++ == '\\' && p < end) ++p;
      }
      if (p < end) ++p;
    } else if (c == '{' || c == '[') ++level;
    else if (c == '}' || c == ']') --level;
  }
}

inline bool lookup(View line, View query) {
  Pos p = line.data(), end = p + line.size();
  space(p, end);
  if (p == end || *p++ != '{') throw std::runtime_error("expected object");
  for (;;) {
    space(p, end);
    if (p == end || *p == '}') return false;
    if (*p != '"') throw std::runtime_error("expected key");
    bool target = string_is(p, end, "type");
    space(p, end);
    if (p == end || *p++ != ':') throw std::runtime_error("expected colon");
    space(p, end);
    if (target) return p < end && *p == '"' && string_is(p, end, query);
    skip_value(p, end);
    if (p == end || *p == '}') return false;
    ++p;
  }
}

template<class Lookup> size_t lines(View input, Lookup test) {
  size_t count = 0;
  Pos p = input.data(), end = p + input.size();
  while (p < end) {
    Pos lf = newline(p, end);
    count += test(View(p, lf - p));
    p = lf == end ? end : lf + 1;
  }
  return count;
}
}
