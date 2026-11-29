// Compile the same LF enumerator as the frozen API, in a separate diagnostic library.
#include "../ext/refined.cpp"

namespace guarded {
namespace {
constexpr size_t ten_digit_field = opening.size() + 10;

bool bounded_value(View line, size_t start, View query) {
  const size_t end = std::min(line.size(), start + value_limit + 1);
  for (size_t pos = start; pos < end; ++pos) {
    if (line[pos] == '"') return line.substr(start, pos - start) == query;
    if (line[pos] == '\\') break;
  }
  return lookup(line, query);
}

bool dual_packed(View line, View query) {
  const char* p = line.data();
  if (line.size() < ten_digit_field + field.size() ||
      std::memcmp(p, opening.data(), opening.size()) != 0 ||
      !eight_digits(p + opening.size()) || !digit(p[15]) || !digit(p[16]))
    return lookup(line, query);

  size_t field_start = ten_digit_field;
  if (p[field_start] != '"') {
    if (!digit(p[field_start]) || line.size() < value_offset) return lookup(line, query);
    ++field_start;
  }
  if (std::memcmp(p + field_start, field.data(), field.size()) != 0) return lookup(line, query);
  return bounded_value(line, field_start + field.size(), query);
}

bool dual_plain(View line, View query) {
  size_t pos = 0;
  auto consume = [&](View literal) {
    for (char c : literal) if (pos == line.size() || line[pos++] != c) return false;
    return true;
  };
  if (!consume(opening)) return lookup(line, query);
  for (int i = 0; i < 10; ++i)
    if (pos == line.size() || !digit(line[pos++])) return lookup(line, query);
  if (pos < line.size() && digit(line[pos])) ++pos;
  if (!consume(field)) return lookup(line, query);
  return bounded_value(line, pos, query);
}
}  // namespace

extern "C" int64_t gj_dual(unsigned method, const char* p, size_t n, const char* v, size_t m) noexcept {
  try {
    const View input(p, n), query(v, m);
    if (method == 0) return enumerate(input, [&](View line) { return dual_packed(line, query); });
    if (method == 1) return enumerate(input, [&](View line) { return dual_plain(line, query); });
  } catch (const std::exception&) {}
  return -1;
}
}  // namespace guarded
