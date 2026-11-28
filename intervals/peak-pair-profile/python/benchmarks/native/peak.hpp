#pragma once
#include <algorithm>
#include <cstdint>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
using U=std::uint64_t;using V=std::vector<U>;using Profile=std::vector<std::pair<int,U>>;
struct Group {int a=0,b=0;U base=0;int size()const{return b-a;}};
struct Pair {Group left,right;int size()const{return left.size()+right.size();}};
inline U plus_sat(U a,U b){return a>~U(0)-b?~U(0):a+b;}
inline int lower(const V&x,U z){return std::lower_bound(x.begin(),x.end(),z)-x.begin();}
inline int upper(const V&x,U z){return std::upper_bound(x.begin(),x.end(),z)-x.begin();}
inline Group group(const V&x,U b,U w){return {lower(x,b),upper(x,plus_sat(b,w-1)),b};}
inline Profile compact(const V&h){Profile out;for(std::size_t i=0;i<h.size();++i)if(h[i])out.emplace_back(i,h[i]);return out;}
inline std::vector<Group> align(const V&x,U w,int lo,int hi){
    std::vector<Group> g;g.push_back({});U prev=0;
    for(int i=lo;i<hi;){
        U base=x[i]-x[i]%w, end=plus_sat(base,w-1);
        if(i>lo && base-prev!=w)g.push_back({});
        int j=i+1;
        while(j<hi && x[j]<=end)++j;
        g.push_back({i,j,base});prev=base;i=j;
    }
    g.push_back({});return g;
}
struct Change{U p;int idx,h;};
inline bool by_position(const Change&a,const Change&b){return a.p<b.p;}
inline Profile sparse_sweep(U w,int floor,const std::vector<int>&first,std::vector<Change>&events,int upperBound){
    if(first.empty())return {{floor,w}};
    auto levels=first;std::vector<int> freq(upperBound+1);V hist(upperBound+1);int top=floor;
    for(int h:levels){++freq[h];top=std::max(top,h);}
    std::sort(events.begin(),events.end(),by_position);U prev=0;
    for(std::size_t i=0;i<events.size();){
        U p=events[i].p;hist[top]+=p-prev;
        do{auto e=events[i++];--freq[levels[e.idx]];++freq[e.h];levels[e.idx]=e.h;top=std::max(top,e.h);}while(i<events.size() && events[i].p==p);
        while(top>floor && !freq[top])--top;
        prev=p;
    }
    hist[top]+=w-prev;return compact(hist);
}
template<class F>void pair_steps(const V&x,U w,const Pair&v,int floor,F visit){
    auto l=v.left,r=v.right;int i=l.a,j=r.a,h=l.size(),h0=std::max(floor,h);
    visit(U(0),h0);
    while(i<l.b || j<r.b){
        U a=i==l.b?w:x[i]-l.base,b=j==r.b?w:x[j]-r.base, e=std::min(a,b);
        if(e==w-1)break;
        if(a==e)do{--h;++i;}while(i<l.b && x[i]-l.base==e);
        if(b==e)do{++h;++j;}while(j<r.b && x[j]-r.base==e);
        int now=std::max(floor,h);
        if(now!=h0){visit(e+1,now);h0=now;}
    }
}
inline Profile pair_kernel(const V&x,U w,const std::vector<Pair>&pairs,int floor){
    if(pairs.empty())return {{floor,w}};
    int bound=floor;for(auto& v:pairs)bound=std::max(bound,v.size());
    if(w<=2048 && (w<=64 || (U)pairs.size()*w<=8*(x.size()+w))){
        std::vector<int> phases(w,floor);
        for(auto& v:pairs){
            int prev=0,height=floor;
            auto emit=[&](U next,int h){if(height>floor)for(int p=prev;p<int(next);p++)phases[p]=std::max(phases[p],height);prev=next;height=h;};
            pair_steps(x,w,v,floor,emit);emit(w,floor);
        }
        V hist(bound+1);for(int h:phases)++hist[h];return compact(hist);
    }
    std::vector<Change> ev;std::vector<int> init;init.reserve(pairs.size());
    for(auto&v:pairs){
        int id=init.size();
        pair_steps(x,w,v,floor,[&](U p,int h){if(!p)init.push_back(h);else ev.push_back({p,id,h});});
    }
    return sparse_sweep(w,floor,init,ev,bound);
}
inline void append(const std::vector<Group>&g,int floor,std::vector<Pair>&pairs){
    for(std::size_t i=1;i<g.size();++i){Pair p{g[i-1],g[i]};if(p.size()>floor)pairs.push_back(p);}
}
template<bool prune>Profile aligned(const V&x,U w){
    if(x.empty())return {{0,w}};
    auto g=align(x,w,0,x.size());int best=0;
    if constexpr(prune)for(auto v:g)best=std::max(best,v.size());
    int floor=(best+1)/2;std::vector<Pair> pairs;append(g,floor,pairs);return pair_kernel(x,w,pairs,floor);
}
inline int sample_floor(const V&x,U w){
    int L=1;int n=x.size(),m=std::min(n,33);
    for(int j=0;j<m;++j){
        int i=(int)(U(j)*(n-1)/std::max(1,m-1));U v=x[i],b=v-v%w;
        L=std::max(L,(group(x,b,w).size()+1)/2);
        int left=lower(x,v),right=upper(x,v);
        L=std::max({L,right-left,(upper(x,plus_sat(v,w-1))-left+1)/2});
    }
    return L;
}
inline Profile ranked(const V&x,U w){
    if(x.empty())return {{0,w}};
    int L=sample_floor(x,w);std::vector<Pair> pairs;
    U last=0;bool seen=false;
    for(std::size_t i=L;i<x.size();i+=std::size_t(L)+1){
        U b=x[i]-x[i]%w;if(seen && b==last)continue;
        Group curr=group(x,b,w);
        if(!seen || b-last!=w){Pair p{b>=w?group(x,b-w,w):Group{},curr};if(p.size()>L)pairs.push_back(p);}
        Pair p{curr,b<=~U(0)-w?group(x,b+w,w):Group{}};if(p.size()>L)pairs.push_back(p);
        seen=true;last=b;
    }
    return pair_kernel(x,w,pairs,L);
}
inline int cap(const V&x,U w){
    int h=0,l=0;for(int i=0;i<(int)x.size();++i){while(x[i]-x[l]>=w)++l;h=std::max(h,i-l+1);}return h;
}
inline Profile components(const V&x,U w){
    if(x.empty())return {{0,w}};
    int K=cap(x,w),L=(K+1)/2;
    if(K==L)return {{K,w}};
    std::vector<Pair> pairs;
    for(int i=0,n=x.size();i<n;){
        int j=i+1;while(j<n && x[j]-x[j-1]<w)++j;
        if(j-i>L)append(align(x,w,i,j),L,pairs);
        i=j;
    }
    return pair_kernel(x,w,pairs,L);
}
inline Profile direct(const V&x,U w){
    V hist(x.size()+1);
    for(U p=0;p<w;++p){U old=0;int run=0,peak=0;for(U z:x){U id=z<p?~U(0):(z-p)/w;run=(run && id==old)?run+1:1;peak=std::max(peak,run);old=id;}++hist[peak];}return compact(hist);
}
struct Move{U p;int bin;};
inline Profile moves(const V&x,U w){
    if(x.empty())return {{0,w}};
    auto g=align(x,w,0,x.size());std::vector<int> levels(g.size()),freq(x.size()+1);V hist(x.size()+1);int top=0;
    std::vector<Move> ev;std::vector<int> heads,next,from;
    const bool dense=w<=65536 && w<=x.size()*4;
    if(dense){heads.assign(w,-1);next.reserve(x.size());from.reserve(x.size());}else ev.reserve(x.size());
    for(int i=0;i<(int)g.size();++i){
        auto v=g[i];levels[i]=v.size();freq[v.size()]++;top=std::max(top,v.size());
        for(int k=v.a;k<v.b;++k){U e=x[k]-v.base+1;if(e==w)continue;
            if(dense){int id=next.size();next.push_back(heads[e]);from.push_back(i);heads[e]=id;}
            else ev.push_back({e,i});}
    }
    auto step=[&](int b){--freq[levels[b]];++freq[--levels[b]];--freq[levels[b-1]];++freq[++levels[b-1]];top=std::max(top,levels[b-1]);};
    U last=0;
    if(dense){for(U p=1;p<w;p++)if(heads[p]>=0){hist[top]+=p-last;for(int i=heads[p];i>=0;i=next[i])step(from[i]);while(!freq[top])--top;last=p;}}
    else{std::sort(ev.begin(),ev.end(),[](auto a,auto b){return a.p<b.p;});
        for(std::size_t i=0;i<ev.size();){U p=ev[i].p;hist[top]+=p-last;do{step(ev[i++].bin);}while(i<ev.size() && ev[i].p==p);while(!freq[top])--top;last=p;}}
    hist[top]+=w-last;return compact(hist);
}
inline Profile window_filter(const V&x,U w){
    if(x.empty())return {{0,w}};
    int L=sample_floor(x,w);std::vector<Pair> pairs;U last=0,end=0;bool seen=false;
    for(int i=0;i<(int)x.size()-L;++i){
        if(x[i+L]-x[i]>=w)continue;
        if(seen && x[i]<=end)continue;
        U b=x[i]-x[i]%w;auto curr=group(x,b,w);
        if(!seen || b-last!=w){Pair p{b>=w?group(x,b-w,w):Group{},curr};if(p.size()>L)pairs.push_back(p);}
        Pair p{curr,b<=~U(0)-w?group(x,b+w,w):Group{}};if(p.size()>L)pairs.push_back(p);
        seen=true;last=b;end=plus_sat(b,w-1);
    }
    return pair_kernel(x,w,pairs,L);
}
inline Profile static_hist(const V&x,U w){
    if(x.empty())return {{0,w}};
    if(w>4096)return moves(x,w);
    auto g=align(x,w,0,x.size());
    if(g.size()*w>4000000)return moves(x,w);
    std::vector<int> last(w),curr(w),ph(w);int prevSize=0;
    for(auto v:g){
        std::fill(curr.begin(),curr.end(),0);
        for(int k=v.a;k<v.b;++k){U p=x[k]-v.base+1;if(p<w)++curr[p];}
        int prefix=0;
        for(std::size_t p=0;p<w;++p){prefix+=curr[p];curr[p]=prefix;ph[p]=std::max(ph[p],prevSize-last[p]+prefix);}
        prevSize=v.size();last.swap(curr);
    }
    V bins(*std::max_element(ph.begin(),ph.end())+1);for(auto h:ph)++bins[h];return compact(bins);
}
inline Profile compact_cluster(const V&x,int l,int r,U w){
    int n=r-l;V h(n+1);h[n]=w-(x[r-1]-x[l]);
    for(int j=1;j<n;j++)h[std::max(j,n-j)]+=x[l+j]-x[l+j-1];
    return compact(h);
}
inline Profile certificates(const V&x,U w){
    int n=x.size();if(n<=1 || x.front()==x.back())return {{n,w}};
    if(x.back()-x.front()<w)return compact_cluster(x,0,n,w);
    int best=0,second=0,first=0,last=0;
    for(int i=0;i<n;){int j=i+1;while(j<n && x[j]-x[j-1]<w)++j;
        if(j-i>best){second=best;best=j-i;first=i;last=j;}else second=std::max(second,j-i);i=j;}
    if(best==1)return {{1,w}};
    if(second<=(best+1)/2 && x[last-1]-x[first]<w)return compact_cluster(x,first,last,w);
    return window_filter(x,w);
}
#include "envelope.hpp"
using Fn=Profile(*)(const V&,U);
inline const std::map<std::string,Fn> methods={{"certified-profile",certificates},{"sliding-envelope",envelope},{"static-hist",static_hist},{"threshold-windows",window_filter},{"rank-hit",ranked},{"aligned-prune",aligned<true>},{"unpruned",aligned<false>},{"component-prune",components},{"event-sweep",moves},{"direct",direct}};
