#pragma once
#include "peak.hpp"
#include "rank_raster_profile.hpp"
using research::algorithms::intervals::RasterProfile;
using research::algorithms::intervals::rank_raster_profile;
namespace rank_bench {
using Keys=std::span<const uint64_t>;
using namespace research::algorithms::intervals::raster_detail;
template<unsigned Banks,class Counter>void counts(Keys x,unsigned span,unsigned* f){
    std::vector<Counter> bank(std::size_t(Banks)*(span+1));
    std::size_t i=0;const uint64_t base=x.front();
    for(;i+Banks<=x.size();i+=Banks)for(unsigned j=0;j<Banks;j++)++bank[j*(span+1)+unsigned(x[i+j]-base)];
    for(;i<x.size();i++)++bank[unsigned(x[i]-base)];
    for(unsigned t=0;t<=span;t++){unsigned n=0;for(unsigned j=0;j<Banks;j++)n+=bank[j*(span+1)+t];f[t+1]=n;}
}
template<int Fill,int Fold=0>RasterProfile model(const V& x,U width){
    if(x.empty() || !width || x.back()-x.front()<width || !dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
    unsigned n=x.size(),w=width,span=x.back()-x.front(),rows=(span+w)/w+1;
    U base=x.front();std::vector<unsigned> arena(std::size_t(rows+1)*w);auto* f=arena.data()+w;
    if constexpr(Fill==0 || Fill==9){
        for(unsigned i=0;i<n;i++)f[x[i]-base+1]=i+1;
        unsigned acc=0;for(unsigned i=1;i<=span+1;i++){
            if constexpr(Fill==9){if(f[i])acc=f[i];else f[i]=acc;}
            else{acc=std::max(acc,f[i]);f[i]=acc;}
        }
    }else if constexpr(Fill==1 || Fill==4 || Fill==8 || Fill==14 || Fill==18 || Fill==6 || Fill==7){
        if constexpr(Fill==1)for(auto z:x)++f[z-base+1];
        if constexpr(Fill==4)counts<4,unsigned>(x,span,f);
        if constexpr(Fill==8)counts<8,unsigned>(x,span,f);
        if constexpr(Fill==14){if(n<=65535)counts<4,uint16_t>(x,span,f);else counts<4,unsigned>(x,span,f);}
        if constexpr(Fill==18){if(n<=65535)counts<8,uint16_t>(x,span,f);else counts<8,unsigned>(x,span,f);}
        if constexpr(Fill==6 || Fill==7)for(unsigned i=0;i<n;){
            auto v=x[i];unsigned j=i+1;
            if constexpr(Fill==7)while(j+7<n && x[j+7]==v)j+=8;
            while(j<n && x[j]==v)++j;
            f[v-base+1]=j-i;i=j;
        }
        if constexpr(Fold!=3){unsigned acc=0;for(unsigned t=1;t<=span+1;t++){acc+=f[t];f[t]=acc;}}
    }else if constexpr(Fill==2 || Fill==10){
        unsigned t=1,i=0;
        if constexpr(Fill==10)while(i+8<n){
            if(t>x[i+8]-base){i+=8;continue;}
            for(unsigned j=i;j<i+8;++j){unsigned stop=x[j]-base;while(t<=stop)f[t++]=j;}i+=8;
        }
        for(;i<n;i++){unsigned stop=x[i]-base;while(t<=stop)f[t++]=i;}
    }else if constexpr(Fill==3){unsigned i=0;for(unsigned t=0;t<=span;t++){while(i<n && x[i]-base==t)++i;f[t+1]=i;}}
    std::vector<unsigned> peaks(w);
    if constexpr(Fold==3){
        // A unit-step rolling window uses raw per-coordinate multiplicities, with no cumulative table.
        unsigned live=0,p=0;for(unsigned start=0;start<rows*w;++start){
            live+=arena[start+w]-arena[start];peaks[p]=std::max(peaks[p],live);if(++p==w)p=0;}
    }else{
        std::fill(f+span+1,arena.data()+arena.size(),n);
        if constexpr(Fold==1){for(unsigned p=0;p<w;p+=64){unsigned e=std::min(w,p+64);
            for(unsigned j=0;j<rows;j++){auto lo=arena.data()+std::size_t(j)*w;for(unsigned k=p;k<e;k++)peaks[k]=std::max(peaks[k],lo[k+w]-lo[k]);}}}
        else if constexpr(Fold==2){unsigned p=0;for(unsigned k=0;k<rows*w;k++){peaks[p]=std::max(peaks[p],arena[k+w]-arena[k]);if(++p==w)p=0;}}
        else{for(unsigned j=0;j<rows;j++){auto* lo=arena.data()+std::size_t(j)*w;auto* hi=lo+w;for(unsigned p=0;p<w;p++)peaks[p]=std::max(peaks[p],hi[p]-lo[p]);}}
    }
    return frequencies(peaks);
}
}
