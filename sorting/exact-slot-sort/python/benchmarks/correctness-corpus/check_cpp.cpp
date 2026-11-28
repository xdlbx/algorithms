#include "exact-slot-sort/cpp/sort.hpp"
#include "one-spill-sort/cpp/sort.hpp"
#include "twin-bucket-sort/cpp/sort.hpp"
#include "any-spacing-pair-sort/cpp/sort.hpp"
#include "mean-width-pair-sort/cpp/sort.hpp"
#include "mean-width-pair-sort/cpp/native/mean_width_pair_sort.h"
#include <array>
#include <bit>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>

using namespace sorting_research;
using Sort = Route (*)(Keys&);
constexpr std::array<Sort,5> methods = {grid_sort,grid_one_spill,twin_bucket_sort,any_spacing_pair_sort,mean_width_pair_sort};
constexpr std::array<const char*,6> names = {"trivial","placed","range_fallback","collision_fallback","repaired","pairs"};
void take(std::istream& in, void* to, std::size_t n) {
    if(n && !in.read(static_cast<char*>(to),static_cast<std::streamsize>(n))) throw std::runtime_error("truncated record");
}
Keys vector_from(std::istream& in,std::size_t n) {
    Keys keys(n);
    take(in,keys.data(),n*8);
    if constexpr(std::endian::native==std::endian::big) {
        for(auto& word:keys) {
            Key result=0;
            for(unsigned i=0;i<8;i++){result=(result<<8)|(word&255);word>>=8;}
            word=result;
        }
    }
    return keys;
}
int main(int argc,char** argv) {
    if(argc!=2)throw std::runtime_error("expected corpus path");
    std::ifstream input(argv[1],std::ios::binary);
    char magic[8];take(input,magic,8);
    if(std::memcmp(magic,"SRTQA001",8)!=0 || mwps_abi_version()!=1)throw std::runtime_error("header or ABI version");
    for(std::size_t index=0;input.peek()!=EOF;++index){
        std::array<unsigned char,9> h{}; take(input,h.data(),h.size());
        std::uint32_t n=0;
        for(unsigned i=0;i<4;++i)n|=static_cast<std::uint32_t>(h[i])<<(8*i);
        const auto keys=vector_from(input,n), expected=vector_from(input,n);
        std::cout<<index;
        for(std::size_t j=0;j<6;++j){
            auto copy=keys;
            std::size_t route;
            if(j<5) route=static_cast<std::size_t>(methods[j](copy));
            else {
                const int raw=mwps_sort_u64_v1(copy.data(),copy.size());
                // C ABI codes differ from the five C++ headers' Route enumeration.
                constexpr std::array<std::size_t,4> mapping={0,1,5,3};
                if(raw<0 || raw>=4)throw std::runtime_error("ABI exception on valid input");
                route=mapping[raw];
            }
            if(copy!=expected||route!=h[4+std::min(j,std::size_t{4})])
                throw std::runtime_error("case "+std::to_string(index)+" method "+std::to_string(j));
            std::cout<<','<<names.at(route);
        }
        std::cout<<'\n';
    }
}
