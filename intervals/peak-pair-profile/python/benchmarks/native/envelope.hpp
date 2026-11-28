#pragma once
struct Segment {U l,r;int h;};
inline int find_next(std::vector<int>& p,int i){while(p[i]!=i){p[i]=p[p[i]];i=p[i];}return i;}
inline Profile envelope(const V&x,U w){
    if(x.empty())return {{0,w}};
    int K=cap(x,w),L=(K+1)/2;if(K==L)return {{K,w}};
    std::vector<Segment> spans;
    auto add=[&](U a,U b,int h){if(a<b)spans.push_back({a,b,h});};
    using Wide=__uint128_t;
    Wide last=0;U key=0;int h=0;std::size_t i=0,j=0;const Wide inf=Wide(1)<<66;
    while(i<x.size() || j<x.size()){
        Wide a=i<x.size()?Wide(x[i]):inf,b=j<x.size()?Wide(x[j])+w:inf,t=std::min(a,b);
        if(h>L){
            U d=U(t-last),p=key%w;
            if(d<=w-p)add(p,p+d,h);else{add(p,w,h);add(0,d-(w-p),h);}
        }
        U raw=(a==t)?x[i]:x[j];
        if(a==t){U v=x[i];do{++i;++h;}while(i<x.size() && x[i]==v);}
        if(b==t){U v=x[j];do{++j;--h;}while(j<x.size() && x[j]==v);}
        last=t;key=raw;
    }
    if(spans.empty())return {{L,w}};
    std::sort(spans.begin(),spans.end(),[](auto a,auto b){return a.h>b.h;});
    const bool dense=w<=65536 && w<=2*spans.size()+1024;
    V coords;
    if(!dense){coords={0,w};for(auto s:spans){coords.push_back(s.l);coords.push_back(s.r);}std::sort(coords.begin(),coords.end());coords.erase(std::unique(coords.begin(),coords.end()),coords.end());}
    int n=dense?int(w):int(coords.size()-1);std::vector<int> parents(n+1);for(int k=0;k<=n;k++)parents[k]=k;
    V hist(K+1);hist[L]=w;
    for(auto s:spans){
        int left=dense?int(s.l):lower(coords,s.l), right=dense?int(s.r):lower(coords,s.r);
        for(int k=find_next(parents,left);k<right;k=find_next(parents,k+1)){
            U size=dense?1:coords[k+1]-coords[k];hist[s.h]+=size;hist[L]-=size;parents[k]=find_next(parents,k+1);
        }
    }
    return compact(hist);
}
