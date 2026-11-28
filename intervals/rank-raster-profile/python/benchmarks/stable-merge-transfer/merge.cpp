#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <random>
#include <span>
#include <stdexcept>
#include <string>
#include <vector>
struct Record{uint64_t key, payload; bool operator==(const Record&) const=default;};
using S=std::span<const Record>;using Out=Record*;using Rank=uint32_t;
using Fun=void(*)(S,S,Out);
static auto less=[](const Record&a,const Record&b){return a.key<b.key;};
void standard(S a,S b,Out out){std::merge(a.begin(),a.end(),b.begin(),b.end(),out,less);}
void conditional(S a,S b,Out out){
  size_t i=0,j=0;
  while(i<a.size()&&j<b.size()){
    bool right=b[j].key<a[i].key;*out++=right?b[j]:a[i];i+=!right;j+=right;
  }
  out=std::copy(a.begin()+i,a.end(),out);std::copy(b.begin()+j,b.end(),out);
}
void gallop(S a,S b,Out out){
  size_t i=0,j=0;
  while(i<a.size()&&j<b.size()){
    if(a[i].key<=b[j].key){
      if(i+7<a.size()&&a[i+7].key<=b[j].key){
        auto it=std::upper_bound(a.begin()+i+8,a.end(),b[j],less);
        out=std::copy(a.begin()+i,it,out);i=it-a.begin();
      }else *out++=a[i++];
    }else{
      if(j+7<b.size()&&b[j+7].key<a[i].key){
        auto it=std::lower_bound(b.begin()+j+8,b.end(),a[i],less);
        out=std::copy(b.begin()+j,it,out);j=it-b.begin();
      }else *out++=b[j++];
    }
  }
  out=std::copy(a.begin()+i,a.end(),out);std::copy(b.begin()+j,b.end(),out);
}
template<bool frequency,unsigned K>std::vector<Rank> table(S x,uint64_t base,size_t size){
  std::vector<Rank> rank(size);
  if constexpr(frequency){
    size_t step=x.size()/K;
    for(size_t i=0;i<step;i++)for(unsigned lane=0;lane<K;lane++)++rank[x[lane*step+i].key-base+1];
    for(size_t i=step*K;i<x.size();++i)++rank[x[i].key-base+1];
    for(size_t i=1;i<size;i++)rank[i]+=rank[i-1];
  }else{
    for(size_t i=0;i<x.size();++i)rank[x[i].key-base+1]=Rank(i+1);
    Rank prev=0;for(auto&v:rank){prev=std::max(prev,v);v=prev;}
  }
  return rank;
}
// A owns ties: A[i] follows strictly smaller B keys; B[j] follows all <= keys in A.
template<bool frequency,unsigned K,bool groups>void indexed(S a,S b,Out out){
  auto base=std::min(a.front().key,b.front().key),hi=std::max(a.back().key,b.back().key);
  auto span=hi-base;
  if(span>2'000'000||span>16*(a.size()+b.size())||a.size()>UINT32_MAX||b.size()>UINT32_MAX){standard(a,b,out);return;}
  auto A=table<frequency,K>(a,base,span+2),B=table<frequency,K>(b,base,span+2);
  if constexpr(groups){
    size_t i=0,j=0;
    for(size_t t=1;t<A.size();t++){
      size_t ni=A[t],nj=B[t];if(ni>i){out=std::copy(a.begin()+i,a.begin()+ni,out);i=ni;}
      if(nj>j){out=std::copy(b.begin()+j,b.begin()+nj,out);j=nj;}
    }
  } else {
    for(size_t i=0;i<a.size();i++)out[i+B[a[i].key-base]]=a[i];
    for(size_t i=0;i<b.size();i++)out[i+A[b[i].key-base+1]]=b[i];
  }
}
template<bool freq,unsigned K>void oneside(S a,S b,Out out){
  // Index the smaller run and emit contiguous chunks of it while streaming the other input.
  const auto base=std::min(a.front().key,b.front().key);
  const auto span=std::max(a.back().key,b.back().key)-base;
  if(span>2'000'000||span>16*(a.size()+b.size())||a.size()>UINT32_MAX||b.size()>UINT32_MAX){standard(a,b,out);return;}
  bool indexA=a.size()<=b.size();
  S small=indexA?a:b,big=indexA?b:a;
  auto rank=table<freq,K>(small,base,span+2);
  size_t prev=0;
  for(auto&x:big){
    size_t next=rank[x.key-base+indexA];
    if(next>prev){out=std::copy(small.begin()+prev,small.begin()+next,out);prev=next;}
    *out++=x;
  }
  std::copy(small.begin()+prev,small.end(),out);
}
bool common(S a,S b,Out out){
 if(a.empty()){std::copy(b.begin(),b.end(),out);return true;}
 if(b.empty()){std::copy(a.begin(),a.end(),out);return true;}
 if(a.back().key<=b.front().key){out=std::copy(a.begin(),a.end(),out);std::copy(b.begin(),b.end(),out);return true;}
 if(b.back().key<a.front().key){out=std::copy(b.begin(),b.end(),out);std::copy(a.begin(),a.end(),out);return true;}
 return false;
}
using Method=std::pair<std::string,Fun>;
const std::vector<Method> methods={
 {"std-merge",standard},{"conditional",conditional},{"gallop",gallop},
 {"rank-scatter",indexed<false,1,false>},{"rank-groups",indexed<false,1,true>},{"rank-oneside",oneside<false,1>},
 {"freq-scatter1",indexed<true,1,false>},{"freq-scatter8",indexed<true,8,false>},
 {"freq-groups8",indexed<true,8,true>},{"freq-oneside8",oneside<true,8>}};
std::vector<Record> read(const std::filesystem::path&p){auto n=std::filesystem::file_size(p);std::vector<Record>x(n/sizeof(Record));if(n%sizeof(Record)||!std::ifstream(p,std::ios::binary).read((char*)x.data(),n))throw std::runtime_error("read");return x;}
std::vector<std::string> fields(std::string line){std::vector<std::string>s;size_t a=0;
 while(true){auto p=line.find(',',a);s.emplace_back(line.substr(a,p-a));if(p==line.npos)break;a=p+1;}return s;}
int main(int argc,char**argv){std::filesystem::path root=argv[1];int seed=std::stoi(argv[2]);std::mt19937 rng(seed);
 std::ifstream in(root/"manifest.csv");std::string line;std::getline(in,line);
 std::vector<std::vector<std::string>> cases;while(std::getline(in,line))cases.push_back(fields(line));std::shuffle(cases.begin(),cases.end(),rng);
 std::cout<<"fixture,worker,method,n,span,elapsed_ns,calls,correct\n";
 for(auto&s:cases){auto a=read(root/s[1]),b=read(root/s[2]);std::vector<Record> ref=a;ref.insert(ref.end(),b.begin(),b.end());std::stable_sort(ref.begin(),ref.end(),less);
  std::vector<Record> out(ref.size());auto order=methods;std::shuffle(order.begin(),order.end(),rng);
  for(auto&m:order){uint64_t elapsed=0,calls=0;for(;calls<7||elapsed<4'000'000;){
      auto start=std::chrono::steady_clock::now();if(!common(a,b,out.data()))m.second(a,b,out.data());
      auto end=std::chrono::steady_clock::now();if(out!=ref)throw std::runtime_error(s[0]+m.first);
      if(calls++!=0)elapsed+=std::chrono::duration_cast<std::chrono::nanoseconds>(end-start).count();
    }
    std::cout<<s[0]<<','<<seed<<','<<m.first<<','<<ref.size()<<','<<ref.back().key-ref.front().key<<','<<elapsed<<','<<calls-1<<",yes\n";
  }
 }
}
