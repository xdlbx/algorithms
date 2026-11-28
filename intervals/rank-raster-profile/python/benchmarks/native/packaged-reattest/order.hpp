#pragma once
#include <algorithm>
#include <cstdint>
#include <span>
#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#endif
namespace check_sorted {
using Word=std::uint64_t;using Keys=std::span<const Word>;
inline bool scalar(Keys x){return std::is_sorted(x.begin(),x.end());}
inline bool reduction(Keys x){
    bool inversion=false;for(std::size_t i=1;i<x.size();++i)inversion|=(x[i]<x[i-1]);return !inversion;
}
inline bool neighbors(Keys x){
#if defined(__aarch64__) && defined(__ARM_NEON)
    if(x.empty())return true;std::size_t i=1;
    uint64x2_t bad=vdupq_n_u64(0);
    for(;i+1<x.size();i+=2){auto current=vld1q_u64(x.data()+i);auto previous=vld1q_u64(x.data()+i-1);bad=vorrq_u64(bad,vcgtq_u64(previous,current));}
    return !(vgetq_lane_u64(bad,0)|vgetq_lane_u64(bad,1)) && (i==x.size() || x[i]>=x[i-1]);
#else
    return reduction(x);
#endif
}
inline bool carry(Keys x){
#if defined(__aarch64__) && defined(__ARM_NEON)
    if(x.empty())return true;std::size_t i=0;auto prev=vdupq_n_u64(x[0]),bad=vdupq_n_u64(0);
    for(;i+1<x.size();i+=2){auto current=vld1q_u64(x.data()+i);auto before=vextq_u64(prev,current,1);bad=vorrq_u64(bad,vcgtq_u64(before,current));prev=current;}
    return !(vgetq_lane_u64(bad,0)|vgetq_lane_u64(bad,1)) && (i==0 || i==x.size() || x[i]>=x[i-1]);
#else
    return reduction(x);
#endif
}
}
