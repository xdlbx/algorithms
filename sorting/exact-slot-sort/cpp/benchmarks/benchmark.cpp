#include "../../../exact-slot-sort/cpp/sort.hpp"
#include "../../../one-spill-sort/cpp/sort.hpp"
#include "../../../twin-bucket-sort/cpp/sort.hpp"
#include "../../../any-spacing-pair-sort/cpp/sort.hpp"
#include "../../../mean-width-pair-sort/cpp/sort.hpp"
#include "baselines.hpp"
#include "third_party/ska_sort.hpp"
#include "third_party/timsort.hpp"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <random>
#include <sstream>

using namespace sorting_research;
using Fn = Route (*)(Keys&);
void external_sort(std::vector<std::uint64_t>&);
struct Method { const char* name; Fn run; };
const std::vector<Method> methods = {
    {"dyadic-strict",grid_sort},{"dyadic-one-spill",grid_one_spill},
    {"dyadic-pair-buckets",twin_bucket_sort},{"spacing-pair-sort",any_spacing_pair_sort},
    {"mean-width-pair-sort",mean_width_pair_sort},
    {"std-sort",[](Keys& x){std::sort(x.begin(),x.end());return Route::trivial;}},
    {"prescan-std",[](Keys& x){if(!std::is_sorted(x.begin(),x.end()))std::sort(x.begin(),x.end());return Route::trivial;}},
    {"timsort",[](Keys& x){gfx::timsort(x.begin(),x.end());return Route::trivial;}},
    {"ska-radix",[](Keys& x){if(!x.empty())ska_sort(x.begin(),x.end());return Route::trivial;}},
    {"vqsort",[](Keys& x){external_sort(x);return Route::trivial;}},
    {"lsd-radix",[](Keys& x){gridbench::radix_sort(x);return Route::trivial;}},
    {"matched-bucket",[](Keys& x){gridbench::bucket_sort(x);return Route::trivial;}},
    {"counting",[](Keys& x){gridbench::counting_sort(x);return Route::trivial;}},
    {"compressed-counting",[](Keys& x){gridbench::compressed_counting_sort(x);return Route::trivial;}}
};
const char* labels[]={"trivial","placed","range_fallback","collision_fallback","repaired","pairs"};
Route independent_route(const Keys& sorted,std::size_t kind) {
    if(sorted.size()<2) return Route::trivial;
    const Key lo=sorted.front(), hi=sorted.back(), n=sorted.size(), q=(hi-lo)/n;
    Key w=1;
    if(kind==4) w=q+1;
    else if(kind==3) {while(w <= (q+1)/2)w*=2;}
    else {while(w<=q)w*=2;}
    auto cell=[&](Key x){return kind==4?(x-lo)/w:x/w-lo/w;};
    if(kind<2 && cell(hi)!=n-1)return Route::range_fallback;
    std::size_t extra=0, most=0;
    for(std::size_t i=0;i<n;) {
        std::size_t j=i+1;
        while(j<n && cell(sorted[i])==cell(sorted[j]))++j;
        extra+=j-i-1;most=std::max(most,j-i);i=j;
    }
    if(kind<2 && extra>kind) return Route::collision_fallback;
    if(kind<2) return extra?Route::repaired:Route::placed;
    return most>2?Route::collision_fallback:extra?Route::pairs:Route::placed;
}
void check(const Keys& keys){
    auto expect=keys;std::sort(expect.begin(),expect.end());
    for(std::size_t i=0;i<5;++i){
        auto x=keys; const auto r=methods[i].run(x);
        if(x!=expect || r!=independent_route(expect,i))throw std::runtime_error(methods[i].name);
    }
}
std::size_t enumerate(Keys& xs,const Keys& alphabet,unsigned remaining){
    check(xs);std::size_t count=1;
    if(remaining)for(auto v:alphabet){xs.push_back(v);count+=enumerate(xs,alphabet,remaining-1);xs.pop_back();}
    return count;
}
void test() {
    Keys seq;
    const Key top=~Key{0};
    std::size_t count=0;
    for(const Keys& alphabet : std::vector<Keys>{{0,1,3,4,8,10,15},{top-15,top-14,top-12,top-7,top-3,top-1,top},{0,1,(Key{1}<<63)-1,Key{1}<<63,(Key{1}<<63)+1,top-1,top}})
        count+=enumerate(seq,alphabet,6);
    check({15,24,8,10});
    std::mt19937_64 gen(27181);
    for(unsigned i=0;i<500;++i) {
        const std::size_t n=2+gen()%1000;
        const Key d=1+gen()%100000, base=gen()%(top-n*d);
        Keys x;for(std::size_t j=0;j<n;++j)x.push_back(base+j*d+gen()%d);
        std::shuffle(x.begin(),x.end(),gen); check(x);
        for(auto f:{any_spacing_pair_sort,mean_width_pair_sort}){
            auto copied=x;
            if(f(copied)==Route::collision_fallback)throw std::runtime_error("stratification");
        }
    }
    std::cout<<count<<" enumerated arrays, 501 targeted or randomized arrays; all five candidates matched outputs and routes.\n";
}
struct Fixture { std::size_t n; int rep; std::string family,path; };
int main(int argc,char** argv){
    if(argc==2 && std::string(argv[1])=="--test"){test();return 0;}
    if(argc!=2)throw std::runtime_error("Supply a generated fixture directory or --test");
    static_assert(std::endian::native==std::endian::little);
    std::filesystem::path dir(argv[1]);
    std::ifstream manifest(dir/"manifest.csv");
    if(!manifest)throw std::runtime_error("No manifest");
    std::string line;
    std::getline(manifest,line);
    std::map<std::pair<std::size_t,int>,std::vector<Fixture>> blocks;
    while(std::getline(manifest,line)){
        std::istringstream in(line);std::string family,n,rep,path;
        std::getline(in,family,',');std::getline(in,n,',');std::getline(in,rep,',');std::getline(in,path,',');
        Fixture f{std::stoul(n),std::stoi(rep),family,path};blocks[{f.n,f.rep}].push_back(f);
    }
    std::mt19937_64 rng(533137);
    std::cout<<"language,family,n,rep,method,elapsed_ns,route\n";
    for(auto& [_,fixtures]:blocks){
        std::shuffle(fixtures.begin(),fixtures.end(),rng);
        for(const auto& f:fixtures){
            Keys input(f.n);std::ifstream in(dir/f.path,std::ios::binary);
            if(!in.read(reinterpret_cast<char*>(input.data()),f.n*sizeof(Key))||in.peek()!=EOF)throw std::runtime_error(f.path);
            auto expected=input;std::sort(expected.begin(),expected.end());
            std::vector<std::size_t> order(methods.size());
            std::iota(order.begin(),order.end(),0);std::shuffle(order.begin(),order.end(),rng);
            for(auto i:order){
                auto copy=input;
                auto start=std::chrono::steady_clock::now();
                auto r=methods[i].run(copy);
                auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
                if(copy!=expected||(i<5 && r!=independent_route(expected,i)))throw std::runtime_error(std::string(methods[i].name)+"/"+f.path);
                if(f.rep)std::cout<<"cpp,"<<f.family<<','<<f.n<<','<<f.rep<<','<<methods[i].name<<','<<elapsed<<','<<(i<5?labels[(int)r]:"baseline")<<'\n';
            }
        }
    }
}
