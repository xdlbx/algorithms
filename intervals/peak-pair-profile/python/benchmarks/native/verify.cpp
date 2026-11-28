#include "peak.hpp"
#include <iostream>
#include <random>
#include <stdexcept>
int main(){
    std::mt19937_64 rng(0x7065616b31);std::size_t cases=0,checks=0;
    auto run=[&](const V& x,U w,bool small){
        auto ref=small?direct(x,w):moves(x,w);U sum=0;for(auto [h,d]:ref)sum+=d;
        if(sum!=w)throw std::runtime_error("normalization");
        for(auto [m,fn]:methods){if(m=="direct" && !small)continue;
            if(fn(x,w)!=ref){std::cerr<<"mismatch "<<m<<" w="<<w<<" n="<<x.size()<<"\n";exit(1);}++checks;}
        ++cases;
    };
    for(unsigned n=0;n<=6;n++)for(unsigned k=0;k<(1u<<(2*n));k++){
        V x(n);for(unsigned i=0;i<n;i++)x[i]=(k>>(i*2))&3;std::sort(x.begin(),x.end());
        U offset=k%2?~U(0)-3:0;for(auto& z:x)z+=offset;for(U w=1;w<=9;w++)run(x,w,true);
    }
    for(unsigned rep=0;rep<10000;rep++){
        unsigned n=rng()%65;U w=1+rng()%128;V x(n);for(U& v:x)v=rng()%3000;std::sort(x.begin(),x.end());
        U off=rep%3==0?~U(0)-3000:rep%3==1?(U(1)<<63)-2000:0;for(auto& v:x)v+=off;run(x,w,true);
        for(auto& v:x)v=rng();std::sort(x.begin(),x.end());run(x,~U(0)-(rep%3==0?0:rng()),false);
    }
    std::cout<<cases<<" input/width cases; "<<checks<<" full-profile comparisons including high words.\n";
}
