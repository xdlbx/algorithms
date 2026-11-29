#include "guard.hpp"
#include <rapidjson/memorystream.h>
#include <rapidjson/reader.h>
#include <simdjson.h>
#include <cstdlib>
#include <memory>
#include "sparser_search.hpp"

namespace guarded {
struct Handler : rapidjson::BaseReaderHandler<rapidjson::UTF8<>, Handler> {
  explicit Handler(View target) : query(target) {}
  View query;
  size_t level = 0;
  bool wanted = false, resolved = false, hit = false;
  bool Key(const char *s, rapidjson::SizeType n, bool) {
    wanted = level == 1 && View(s,n) == "type";
    return true;
  }
  bool value(bool equal) {
    if (wanted) { resolved = true; hit = equal; return false; }
    return true;
  }
  bool String(const char *s, rapidjson::SizeType n, bool) { return value(View(s,n) == query); }
  bool RawNumber(const char *, rapidjson::SizeType, bool) { return value(false); }
  bool Null() { return value(false); }
  bool Bool(bool) { return value(false); }
  bool StartObject() { ++level; return value(false); }
  bool StartArray() { ++level; return value(false); }
  bool EndObject(rapidjson::SizeType) { --level; return true; }
  bool EndArray(rapidjson::SizeType) { --level; return true; }
};

inline bool sax(View line, View query) {
  rapidjson::MemoryStream source(line.data(), line.size());
  rapidjson::Reader reader;
  Handler handler(query);
  auto status = reader.Parse<rapidjson::kParseNumbersAsStringsFlag | rapidjson::kParseIterativeFlag>(source, handler);
  if (handler.resolved || status) return handler.hit;
  // For example, an implementation may reject an oversized exponent
  // before reaching the field. The lexical walker never converts it.
  return lookup(line, query);
}

size_t ondemand(View input, View query, bool strict) {
  if (input.empty()) return 0;
  try {
    simdjson::padded_string padded(input);
    simdjson::ondemand::parser parser;
    simdjson::ondemand::document_stream stream = parser.iterate_many(padded);
    size_t count = 0;
    for (auto doc : stream) {
      for (auto member : doc.get_object()) {
        View key = member.unescaped_key();
        if (key != "type") continue;
        auto val = member.value();
        if (val.type() == simdjson::ondemand::json_type::string)
          count += static_cast<View>(val.get_string()) == query;
        break;
      }
    }
    if (stream.truncated_bytes()) throw simdjson::simdjson_error(simdjson::CAPACITY);
    return count;
  } catch (const simdjson::simdjson_error &) {
    if (strict) throw;
    return lines(input, [&](View line){ return lookup(line, query); });
  }
}

struct Callback {
  Pos end;
  View value, raw;
  bool exclude_raw;
};
bool contains(View input, View term) {
  return term.empty() || memmem(input.data(), input.size(), term.data(), term.size()) != nullptr;
}
int verify_raw(const char *p, void *arg) {
  auto &ctx = *static_cast<Callback *>(arg);
  View line(p, newline(p,ctx.end) - p);
  if (ctx.exclude_raw && contains(line, ctx.raw)) return 0;
  return sax(line, ctx.value);
}

size_t upstream_pass(View input, View term, Callback &ctx) {
  sparser_query_t predicate{};
  predicate.count = 1;
  predicate.lens[0] = term.size();
  std::memcpy(predicate.queries[0], term.data(), term.size());
  // Upstream treats input+length-1 as end. The string owns a sentinel byte
  // (Ruby guarantees trailing NUL); this pointer is never dereferenced.
  auto *stats = sparser_search(const_cast<char *>(input.data()), input.size()+1, '\n',
                               &predicate, verify_raw, &ctx);
  size_t hits = stats->callback_passed;
  std::free(stats);
  return hits;
}

size_t sparser(View input, View query) {
  if (input.empty()) return 0;
  // Any bounded prefix is a necessary raw substring of an unescaped match.
  View raw = query.substr(0, SPARSER_MAX_QUERY_LENGTH);
  if (raw.empty()) return lines(input, [&](View line){ return sax(line, query); });
  Callback ctx{input.data()+input.size(), query, raw, false};
  size_t n = upstream_pass(input, raw, ctx);
  ctx.exclude_raw = true;
  return n + upstream_pass(input, "\\", ctx);
}

extern "C" int64_t gj_count(unsigned method, const char *p, size_t n, const char *v, size_t m) noexcept {
  try {
    View input(p,n), query(v,m);
    switch (method) {
      case 0: return guarded_count(input, query);
      case 1: return lines(input, [&](View s){ return plain(s, query); });
      case 2: return ondemand(input, query, false);
      case 3: return lines(input, [&](View s){ return sax(s, query); });
      case 4: return sparser(input, query);
      case 5: return lines(input, [&](View s){
        return (contains(s,query) || contains(s,"\\")) && sax(s,query);
      });
      case 6: return lines(input, [&](View s){ return lookup(s, query); });
      case 7: return ondemand(input, query, true);
    }
  } catch (const std::exception &) {}
  return -1;
}
}
