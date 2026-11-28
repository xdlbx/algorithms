#pragma once
#include <algorithm>
#include <bit>
#include <cstdint>
#include <limits>
#include <numeric>
#include <utility>
#include <vector>

namespace strengthened {
using Key = std::uint64_t;
using Keys = std::vector<Key>;
inline const char* fallback(Keys& a) {
    std::sort(a.begin(), a.end());
    return "fallback";
}
inline std::pair<Key,Key> extrema(const Keys& a) {
    Key lo=a.front(), hi=lo;
    for (Key x:a) { lo=std::min(lo,x); hi=std::max(hi,x); }
    return {lo,hi};
}
inline bool insert(std::vector<Key>& bits, Key rank) {
    auto& word=bits[rank>>6];
    Key mask=Key{1}<<(rank&63);
    bool fresh=(word&mask)==0;
    word|=mask;
    return fresh;
}
inline void emit(Keys& a,const std::vector<Key>& words,Key lo,Key step) {
    std::size_t out=0;
    for (std::size_t i=0;i<words.size();++i) {
        Key v=words[i];
        while(v) {
            a[out++]=lo+(Key(i)*64+std::countr_zero(v))*step;
            v&=v-1;
        }
    }
}
inline const char* bitmap(Keys& a) {
    if(a.size()<2) return "trivial";
    auto [lo,hi]=extrema(a);
    const Key words=(hi-lo)/64;
    if(words>=a.size())return fallback(a);
    std::vector<Key> v(words+1);
    for(Key x:a)if(!insert(v,x-lo))return fallback(a);
    emit(a,v,lo,1);
    return "bitmap";
}
inline const char* counting(Keys& a) {
    if(a.size()<2)return "trivial";
    auto [lo,hi]=extrema(a);
    const Key span=hi-lo;
    if(span/16>=a.size() || span>=std::vector<std::size_t>{}.max_size())return fallback(a);
    std::vector<std::size_t> freq(span+1);
    for(Key x:a)++freq[x-lo];
    auto out=a.begin();
    for(std::size_t i=0;i<freq.size();++i)
        out=std::fill_n(out,freq[i],lo+i);
    return "counted";
}
// For positive d: inversion of its odd part gives the exact rank modulo 2^64.
// With rank <= (hi-lo)/d, reconstruction is in range and cannot wrap.
struct Rank {
    unsigned shift;
    Key low_mask;
    Key inverse;
    explicit Rank(Key d):shift(std::countr_zero(d)),low_mask((Key{1}<<shift)-1),inverse(1) {
        Key odd=d>>shift;
        for(int j=0;j<6;++j)inverse*=2-odd*inverse;
    }
    Key operator()(Key delta) const { return (delta>>shift)*inverse; }
};
inline const char* progression(Keys& a) {
    if(a.size()<2)return "trivial";
    auto [lo,hi]=extrema(a);
    Key span=hi-lo, n=a.size();
    if(span==0)return "constant";
    Key d=span/(n-1);
    if(d==0 || d*(n-1)!=span)return fallback(a);
    Rank rank(d);
    std::vector<Key> seen((a.size()-1)/64+1);
    for(Key x:a) {
        Key delta=x-lo,k=rank(delta);
        if((delta&rank.low_mask) || k>=n || !insert(seen,k))return fallback(a);
    }
    for(std::size_t i=0;i<a.size();++i)a[i]=lo+Key(i)*d;
    return "progression";
}
inline const char* gcd_bitmap(Keys& a) {
    if(a.size()<2)return "trivial";
    auto [lo,hi]=extrema(a);
    Key g=hi-lo;
    if(!g)return "constant";
    for(Key x:a) {
        Key remainder=(x-lo)%g;
        if(remainder)g=std::gcd(g,remainder);
        if(g==1)break;
    }
    const Key span=(hi-lo)/g;
    if(span/64>=a.size())return fallback(a);
    std::vector<Key> seen(span/64+1);
    Rank rank(g);
    for(Key x:a)if(!insert(seen,rank(x-lo)))return fallback(a);
    emit(a,seen,lo,g);
    return "gcd_bitmap";
}
}
