#include "controls.hpp"
#include <iostream>
#include <random>
#include <cassert>
int main(){
    std::mt19937_64 rng(0x466f6c64);
    size_t calls=0;
    for(unsigned k=0;k<=7;k++){
        unsigned num=1;for(unsigned i=0;i<k;i++)num*=4;
        for(unsigned v=0;v<num;v++){
            Keys x(k);auto t=v;for(u64& z:x){z=t%4;t/=4;}std::sort(x.begin(),x.end());
            u64 base=(v%3==0)?~u64(0)-3:((v%3==1)?u64(1)<<63:0);for(auto& z:x)z+=base;
            for(unsigned w=1;w<=8;w++)for(unsigned c=1;c<=4;c++){
                const u64 expected=direct(x,w,c);
                for(const auto& [name,fn]:methods){if(fn(x,w,c)!=expected){std::cerr<<name<<" exhaustive mismatch\n";return 1;}calls++;}
            }
        }
    }
    for(unsigned t=0;t<30000;t++){
        unsigned n=rng()%48,c=1+rng()%9;u64 w=1+rng()%170;Keys x(n);u64 z=t%2?~u64(0)-50000:0;
        for(auto& v:x){z+=rng()%(3*w+1);v=z;}
        const auto expected=direct(x,w,c);
        for(const auto& [name,fn]:methods){if(fn(x,w,c)!=expected){std::cerr<<name<<" random mismatch\n";return 1;}calls++;}
        for(auto& v:x)v=rng();std::sort(x.begin(),x.end());w=rng()|1;
        const auto wide=sweep<0>(x,w,c);
        for(Counter fn:{fold,peaks,paired_probe,nofold,word,phase<0>,phase<1>,phase<2>,phase<3>}){assert(fn(x,w,c)==wide);calls++;}
    }
    std::cout<<calls<<" full-count comparisons passed (all native controls, plus arbitrary unsigned widths).\n";
}
