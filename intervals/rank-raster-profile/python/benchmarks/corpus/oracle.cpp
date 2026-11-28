// Independent full profiles, with physical-bin enumeration and sliding-scan bounds.
#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <stdexcept>
#include <unordered_map>
#include <vector>
using U=std::uint64_t;
using Profile=std::map<std::size_t,U>;
using Keys=std::vector<U>;
using Inter=std::pair<U,U>;
static std::size_t physical(const Keys& x,U w,U p){
 if(x.empty())return 0;
 U last=0; std::size_t run=0,best=0;
 for(U t:x){U b=t/w-(t%w<p);run=run&&b==last?run+1:1;last=b;best=std::max(best,run);}
 return best;
}
static Profile moving(const Keys& x,U w,const std::vector<U>& probes){
 std::unordered_map<U,std::size_t> bins;
 std::vector<std::size_t> freq(x.size()+1);std::vector<Inter> events;
 for(U t:x){bins[t/w]++;if(t%w+1<w)events.push_back({t%w+1,t/w});}
 std::sort(events.begin(),events.end());
 std::size_t peak=0,probe=0;
 for(auto [b,z]:bins){++freq[z];peak=std::max(peak,z);}
 auto change=[&](U b,int step){auto& z=bins[b];if(z)--freq[z];if(step==1)++z;else --z;if(z)++freq[z];peak=std::max(peak,z);};
 U start=0;Profile profile;
 auto record=[&](U end){if(end>start)profile[peak]+=end-start;while(probe<probes.size()&&probes[probe]<end){if(probes[probe]<start||physical(x,w,probes[probe])!=peak)throw std::runtime_error("spot phase mismatch");++probe;}start=end;};
 for(std::size_t i=0;i<events.size();){
   const U at=events[i].first;record(at);
   do{U b=events[i].second;change(b,-1);change(b-1,+1);++i;}while(i<events.size()&&events[i].first==at);
   while(peak&&!freq[peak])--peak;
 }
 record(w);return profile;
}
static U feasible(const Keys& x,U w,std::size_t limit){
 if(x.size()<=limit)return w;
 if(!limit)return 0;
 std::vector<Inter> arcs;
 for(std::size_t i=limit;i<x.size();i++){
   U left=x[i-limit],gap=x[i]-left;
   if(gap>=w)continue;
   if(!gap)return 0;
   U len=w-gap, end=left%w+1;
   if(len<=end)arcs.push_back({end-len,end});
   else{arcs.push_back({0,end});arcs.push_back({w-(len-end),w});}
 }
 std::sort(arcs.begin(),arcs.end());U cover=0,prev=0;
 for(auto [a,b]:arcs){if(b>prev){cover+=b-std::max(a,prev);prev=b;}}
 return w-cover;
}
static void levels(const Keys& x,U w,std::size_t low,std::size_t high,U a,U b,Profile& out){
 if(a==b)return;
 if(low+1==high){out[high]=b-a;return;}
 auto m=low+(high-low)/2;
 U f=feasible(x,w,m);
 if(f<a||f>b)throw std::runtime_error("CDF order");
 levels(x,w,low,m,a,f,out);levels(x,w,m,high,f,b,out);
}
// Direct phase-by-phase evaluation on this dense-span recorded workload.
static Profile physical_profile(const Keys& x,U w){
 if(x.empty())return {{0,w}};
 U spread=x.back()-x.front();
 if(spread>10000000||w>10000000)throw std::runtime_error("dense physical audit domain exceeded");
 std::vector<std::size_t> prefix(spread+2);
 for(U t:x)++prefix[t-x.front()+1];
 for(std::size_t i=1;i<prefix.size();++i)prefix[i]+=prefix[i-1];
 Profile out;
 // Translating the entire trace by -x.front() permutes all the phases.
 const std::int64_t end=static_cast<std::int64_t>(spread+1), width=static_cast<std::int64_t>(w);
 for(std::int64_t p=0;p<width;p++){
   std::size_t top=0;
   for(std::int64_t start=p-width;start<end;start+=width){
     const auto lo=std::max<std::int64_t>(start,0);
     const auto hi=std::min(start+width,end);
     top=std::max(top,prefix[hi]-prefix[lo]);
   }
   ++out[top];
 }
 return out;
}
static Profile solve(const Keys& x,U w){
 if(!w)throw std::invalid_argument("positive width required");
 std::vector<U> probes{0,std::min<U>(1,w-1),w/3,w/2,w-1};
 std::sort(probes.begin(),probes.end());probes.erase(std::unique(probes.begin(),probes.end()),probes.end());
 auto a=moving(x,w,probes);
 if(x.empty()){if(a!=Profile{{0,w}})throw std::logic_error("empty");return a;}
 Profile b;levels(x,w,0,x.size(),0,w,b);
 if(a!=b)throw std::logic_error("superlevel/sweep mismatch");
 if(a!=physical_profile(x,w))throw std::logic_error("direct profile mismatch");
 std::size_t first=0,Umax=0;
 for(std::size_t i=0;i<x.size();i++){while(x[i]-x[first]>=w)++first;Umax=std::max(Umax,i-first+1);}
 U phase_count=0;for(auto [peak,count]:a)phase_count+=count;
 if(phase_count!=w||a.begin()->first<(Umax+1)/2||a.rbegin()->first!=Umax)throw std::logic_error("bound/conservation mismatch");
 return a;
}
int main(int argc,char** argv){
 if(argc!=3)throw std::runtime_error("oracle file width");
 std::ifstream f(argv[1],std::ios::binary|std::ios::ate);auto bytes=f.tellg();
 if(!f||bytes<0||bytes%8)throw std::runtime_error("bad file");
 f.seekg(0);std::vector<unsigned char> raw(bytes);f.read(reinterpret_cast<char*>(raw.data()),bytes);
 Keys x(raw.size()/8);
 for(std::size_t i=0;i<x.size();i++)for(int j=0;j<8;j++)x[i]|=U(raw[8*i+j])<<(8*j);
 if(!std::is_sorted(x.begin(),x.end()))throw std::runtime_error("unsorted inputs");
 auto profile=solve(x,std::stoull(argv[2]));bool first=true;
 for(auto [peak,count]:profile){if(!first)std::cout<<"|";std::cout<<peak<<":"<<count;first=false;}
 std::cout<<"\n";
}
