#pragma once
#include "cadence.hpp"
#include <array>
#include <string>
#include <map>
inline u64 after(u64 x,u64 w){u64 r=x%w;return r==w-1?0:r+1;}
inline u64 rotate(u64 r,u64 a,u64 w){return r>=a?r-a:w-(a-r);}
inline u64 phase_end(const Keys& x,u64 w,unsigned c,u64 l,u64 h){
    ArcUnion holes(w);holes.active=true;holes.lo=l;holes.hi=h;
    for(std::size_t i=c;i<x.size();i++)if(x[i]-x[i-c]<w){
        u64 a=after(x[i-c],w),b=x[i]%w;
        if(a>b && b+1<a)holes.cut(b+1,a-1);
    }
    return holes.finish();
}
template<int mode>
u64 anchored(const Keys& x,u64 w,unsigned c,u64 anchor,u64 n){
    if constexpr(mode==2){
        u64 count=0;
        for(u64 j=0,p=anchor;j<n;j++,p=(p==w-1?0:p+1)){
            bool ok=true;
            for(std::size_t i=c;i<x.size();i++){
                u64 gap=x[i]-x[i-c];if(gap>=w)continue;
                u64 r=x[i-c]%w,d=p>r?p-r:w-(r-p);if(d>gap){ok=false;break;}
            }
            count+=ok;
        }
        return count;
    }
    u64 bits=low(n), l=0,h=n-1;
    std::array<int,65> holes{};bool have=false;
    for(std::size_t i=c;i<x.size();i++){
        auto gap=x[i]-x[i-c];if(gap>=w)continue;if(!gap)return 0;
        u64 a=rotate(after(x[i-c],w),anchor,w),b=rotate(x[i]%w,anchor,w);
        if constexpr(mode==1){
            u64 p=low(std::min(n,a)),q=low(std::min(n,b+1));
            bits&=a<=b?(q&~p):(q|~p);
            if(!bits)return 0;
        }else{
            if(a<=b){l=std::max(l,a);h=std::min(h,b);if(l>h)return 0;}
            else if(b<h && l<a){
                if(b<l){if(a>h)return 0;l=a;}
                else if(a>h)h=b;
                else if (b+1<a){++holes[b+1];--holes[a];have=true;}
            }
        }
    }
    if constexpr(mode==1)return std::popcount(bits);
    if(!have)return h-l+1;
    unsigned out=0;int depth=0;
    for(unsigned k=0;k<=h;k++){depth+=holes[k];out+=k>=l && !depth;}return out;
}
template<int mode>
u64 phase(const Keys& x,u64 w,unsigned c){
    if(x.size()<=c)return w;
    if constexpr(mode!=0)if(w<=64)return anchored<mode>(x,w,c,0,w);
    u64 lo=0,hi=w-1;bool holes=false;
    for(std::size_t i=c;i<x.size();i++){
        u64 gap=x[i]-x[i-c];if(gap>=w)continue;if(!gap)return 0;
        u64 a=after(x[i-c],w);
        if constexpr(mode!=0)if(gap<=64)return anchored<mode>(x,w,c,a,gap);
        u64 b=x[i]%w;
        if(a<=b){lo=std::max(lo,a);hi=std::min(hi,b);if(lo>hi)return 0;}else holes=true;
    }
    return holes?phase_end(x,w,c,lo,hi):hi-lo+1;
}
inline u64 direct(const Keys& x,u64 w,unsigned c){
    u64 valid=0;
    for(u64 p=0;p<w;++p){
        u64 prev=0;unsigned n=0;
        for(u64 k:x){u64 bin=k<p?~u64(0):(k-p)/w;n=(n && prev==bin)?n+1:1;prev=bin;if(n>c)break;}
        valid+=n<=c;
    }
    return valid;
}
template<int m>
u64 sweep(const Keys& x,u64 w,unsigned c){
    using Event=std::pair<u64,int>;std::vector<Event> events;
    std::vector<int> delta;if constexpr(m==1)delta.resize(w);
    std::vector<u64> mask;if constexpr(m==2)mask.assign((w+63)/64,~u64(0));
    if constexpr(m==2)if(w%64)mask.back()=low(w%64);
    auto clear=[&](u64 a,u64 b){
        if(a>=b)return;
        auto left=a/64,right=(b-1)/64;u64 leftmask=~u64(0)<<(a%64),rightmask=low((b-1)%64+1);
        if(left==right)mask[left]&=~(leftmask&rightmask);
        else{mask[left]&=~leftmask;for(u64 i=left+1;i<right;++i)mask[i]=0;mask[right]&=~rightmask;}
    };
    int depth=0;
    for(std::size_t i=c;i<x.size();i++){
        u64 gap=x[i]-x[i-c];if(!gap)return 0;if(gap>=w)continue;
        u64 a=after(x[i],w),b=after(x[i-c],w);
        if constexpr(m==2){if(a<b)clear(a,b);else{clear(a,w);clear(0,b);}
            if(std::none_of(mask.begin(),mask.end(),[](u64 x){return x!=0;}))return 0;
        }else{if(a>b)++depth;if constexpr(m==1){++delta[a];--delta[b];}else{events.emplace_back(a,1);events.emplace_back(b,-1);}}
    }
    u64 result=0;
    if constexpr(m==2){for(auto v:mask)result+=std::popcount(v);return result;}
    if constexpr(m==1){for(int d:delta){depth+=d;result+=!depth;}return result;}
    std::sort(events.begin(),events.end());u64 prev=0;
    for(auto [p,d]:events){if(!depth)result+=p-prev;depth+=d;prev=p;}
    return result+(!depth?w-prev:0);
}
template<int mode>
u64 early(const Keys& x,u64 w,unsigned c){
    if(x.size()<=c)return w;
    bool all=true;
    for(std::size_t i=0;i<x.size()-c;i++){
        if constexpr(mode!=1)if(i+2*std::size_t(c)<x.size() && x[i+2*c]-x[i]<=w)return 0;
        if constexpr(mode!=2)if(x[i+c]-x[i]<w){if constexpr(mode==1)return phase<0>(x,w,c);all=false;}
    }
    if constexpr(mode!=2)if(all)return w;
    return phase<0>(x,w,c);
}
inline u64 peaks(const Keys& x,u64 w,unsigned c){
    if(x.size()<=c)return w;
    ArcUnion holes(w);
    auto limit=x.size()-c;
    for(std::size_t r=0;r<std::min<std::size_t>(c,limit);++r){
        u64 peak=x[r], current=0, deepest=0;
        for(auto i=r;i<limit;i+=c){
            u64 y=x[i+c], gap=y-x[i];
            if(gap<=w){
                if(gap<=current)return 0;
                current+=w-gap;
                deepest=std::max(deepest,current);
            }else{
                u64 rise=gap-w;
                if(rise<=current)current-=rise;
                else {
                    if(deepest && !holes.add(peak,deepest))return 0;
                    peak=y;current=deepest=0;
                }
            }
        }
        if(deepest && !holes.add(peak,deepest))return 0;
    }
    return holes.finish();
}
inline u64 paired_probe(const Keys& x,u64 w,unsigned c){
    if(x.size()<=c)return w;
    bool unrestricted=true;
    for(std::size_t i=c;i<x.size();++i)if(x[i]-x[i-c]<w){unrestricted=false;break;}
    if(unrestricted)return w;
    for(unsigned k=2;k<=64 && k<=(x.size()-1)/c;k*=2){
        u64 span=w>~u64(0)/(k-1)?~u64(0):w*(k-1);
        for(std::size_t i=std::size_t(k)*c;i<x.size();i++)if(x[i]-x[i-k*c]<=span)return 0;
    }
    return phase<0>(x,w,c);
}
using Counter=u64(*)(const Keys&,u64,unsigned);
inline const std::map<std::string,Counter> methods={
    {"record-peak",peaks},{"paired-probe",paired_probe},{"cadence-fold",fold},{"no-fold-union",nofold},{"word-mask",word},
    {"phase-window",phase<0>},{"anchor-mask",phase<1>},{"anchor-scalar",phase<2>},{"anchor-difference",phase<3>},
    {"endpoint-sweep",sweep<0>},{"dense-difference",sweep<1>},{"bitset",sweep<2>},{"direct",direct},
    {"early-proof",early<0>},{"separated",early<1>},{"crowded",early<2>}};
