#pragma once
#include <algorithm>
#include <bit>
#include <cstdint>
#include <vector>
#include <utility>
using u64=std::uint64_t;
using Keys=std::vector<u64>;

struct ArcUnion {
    u64 w, lo=0, hi, first_x=0, first_size=0;
    bool active=false,empty=false;
    std::vector<std::pair<u64,u64>> intervals;
    explicit ArcUnion(u64 width):w(width),hi(width-1){}
    void cut(u64 a,u64 b) {
        if(empty || b<lo || a>hi)return;
        if(a<=lo){if(b>=hi)empty=true;else lo=b+1;}
        else if(b>=hi)hi=a-1;
        else intervals.emplace_back(a,b);
    }
    void arc(u64 x,u64 size){
        u64 e=x%w, right=e+1;
        if(size<=right) cut(right-size,e);
        else {cut(0,e); if(!empty)cut(w-(size-right),w-1);}
    }
    bool add(u64 x,u64 size){
        if(!active && !first_size){first_x=x;first_size=size;return true;}
        if(!active){active=true;arc(first_x,first_size);}
        arc(x,size);
        return !empty;
    }
    u64 finish(){
        if(!active)return w-first_size;
        if(empty)return 0;
        if(intervals.empty())return hi-lo+1;
        std::sort(intervals.begin(),intervals.end());
        u64 next=lo,valid=0;
        for(auto [a,b]:intervals){
            if(b<next)continue;
            if(a>hi)break;
            if(a>next)valid+=a-next;
            if(b>=hi)return valid;
            next=b+1;
        }
        return valid+(hi-next+1);
    }
};
inline u64 fold(const Keys& keys,u64 w,unsigned c){
    if(keys.size()<=c)return w;
    ArcUnion holes(w);
    const auto limit=keys.size()-c, chains=std::min<std::size_t>(c,limit);
    for(std::size_t r=0;r<chains;r++){
        u64 start=keys[r],sum=0;
        for(std::size_t i=r;i<limit;i+=c){
            u64 y=keys[i+c],gap=y-keys[i];
            if(gap<=w){
                if(gap<=sum)return 0;
                sum+=w-gap;
            }else{
                if(sum && !holes.add(start,sum))return 0;
                start=y;sum=0;
            }
        }
        if(sum && !holes.add(start,sum))return 0;
    }
    return holes.finish();
}
inline u64 nofold(const Keys& a,u64 w,unsigned c){
    ArcUnion holes(w);
    for(std::size_t i=c;i<a.size();++i){
        u64 gap=a[i]-a[i-c];if(!gap)return 0;
        if(gap<w && !holes.add(a[i-c],w-gap))return 0;
    }
    return holes.finish();
}
inline u64 low(unsigned n){return n==64?~u64(0):(u64(1)<<n)-1;}
inline u64 word(const Keys& a,u64 w,unsigned c){
    if(w>64)return nofold(a,w,c);
    u64 mask=low(w);
    for(std::size_t i=c;i<a.size();++i){
        u64 gap=a[i]-a[i-c];
        if(gap>=w)continue;
        if(!gap)return 0;
        unsigned end=unsigned(a[i-c]%w)+1, size=unsigned(w-gap);
        u64 removed=size<=end?low(size)<<(end-size):low(end)|(low(size-end)<<(w-size+end));
        mask&=~removed;
        if(!mask)return 0;
    }
    return std::popcount(mask);
}
