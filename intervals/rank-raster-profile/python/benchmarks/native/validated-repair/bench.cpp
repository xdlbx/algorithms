#include <bit>
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include "checked_repair.hpp"
#include "explicit-streams/unrolled.hpp"

namespace {
using Method = RasterProfile (*)(const V&, U);
RasterProfile shipped(const V& keys, U w) { return rank_raster_profile(keys, w); }
RasterProfile candidate(const V& keys, U w) { return checked_repair::profile(keys, w); }
RasterProfile sibling(const V& keys, U w) { return rank_bench::refined<uint16_t,1,true,2>(keys,w); }
RasterProfile guarded(const V& keys, U w) {
    if (!check_sorted::reduction(keys)) throw std::invalid_argument("descending timestamp");
    return sibling(keys,w);
}
const std::map<std::string,Method> contestants{
    {"candidate", candidate}, {"shipped", shipped}, {"sibling-guarded", guarded}, {"sibling-unchecked", sibling},
    {"stream8-u16", rank_bench::refined<uint16_t,8,false,0>},
    {"stream8-u32", rank_bench::refined<unsigned,8,false,0>}, {"explicit8-u32", unrolled::explicit8_u32}
};
RasterProfile read_profile(const std::string& text) {
    RasterProfile out;
    std::istringstream entries(text);
    for (std::string cell; std::getline(entries,cell,'|');) {
        const auto split = cell.find(':');
        if (split == std::string::npos) throw std::invalid_argument("bad oracle entry");
        out.emplace_back(std::stoul(cell.substr(0,split)), std::stoull(cell.substr(split+1)));
    }
    return out;
}
}

int main(int argc, char** argv) {
    if (argc != 2) throw std::invalid_argument("expected fixture directory");
    static_assert(std::endian::native == std::endian::little);
    std::string id, last_date, method, answers;
    unsigned round, order;
    V keys(32768);
    RasterProfile expected;
    std::cout << "date,round,order,method,calls,elapsed_ns\n";
    while (std::cin >> id >> round >> order >> method >> answers) {
        if (id != last_date) {
            std::ifstream f(std::string(argv[1]) + "/" + id + ".u64le", std::ios::binary);
            if (!f.read(reinterpret_cast<char*>(keys.data()), keys.size()*sizeof(U)) || f.peek() != EOF)
                throw std::runtime_error("invalid fixture length");
            expected = read_profile(answers);
            last_date = id;
        }
        const auto run = contestants.at(method);
        const unsigned calls = round == 0 ? 1 : 64;
        const auto start = std::chrono::steady_clock::now();
        for (unsigned i = 0; i < calls; ++i) {
            asm volatile("" ::: "memory");
            if (run(keys,300) != expected) throw std::logic_error(id + " " + method + " wrong profile");
        }
        const auto elapsed = std::chrono::duration_cast<std::chrono::nanoseconds>(
            std::chrono::steady_clock::now()-start).count();
        if (round != 0) std::cout << id << ',' << round << ',' << order << ',' << method
                                  << ',' << calls << ',' << elapsed << '\n';
    }
}
