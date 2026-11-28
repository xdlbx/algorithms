#pragma once
#include "controls.hpp"
inline u64 progression(const Keys& x,u64 w,unsigned c){
    if(x.size()<=c)return w;
    const u64 gap=x[c]-x[0];if(gap==0)return 0;
    const auto probe=std::min(x.size(),std::size_t(c)+9);
    for(std::size_t i=c+1;i<probe;i++)if(x[i]-x[i-c]!=gap)return phase<0>(x,w,c);
    u64 mismatch=0;
    for(auto i=probe;i<x.size();i++)mismatch|=(x[i]-x[i-c])^gap;
    if(mismatch)return phase<0>(x,w,c);
    if(gap>=w)return w;
    const u64 d=w-gap, max_edges=(w-1)/d;
    ArcUnion holes(w);
    for(std::size_t i=0;i<std::min<std::size_t>(c,x.size()-c);++i){
        std::size_t edges=(x.size()-1-i)/c;
        if(edges>max_edges || !holes.add(x[i],edges*d))return 0;
    }
    return holes.finish();
}
inline u64 drawdown(const Keys& x,u64 w,unsigned c){
    if(x.size()<=c)return w;
    const auto limit=x.size()-c;
    for(std::size_t r=0;r<std::min<std::size_t>(c,limit);++r){
        u64 debt=0;
        for(auto i=r;i<limit;i+=c){
            const u64 gap=x[i+c]-x[i];
            if(gap<=w){if(gap<=debt)return 0;debt+=w-gap;}
            else {auto rise=gap-w;debt=rise>=debt?0:debt-rise;}
        }
    }
    return phase<0>(x,w,c);
}
