#pragma once
#include "controls.hpp"
#if defined(__aarch64__) && defined(__ARM_NEON)
#include <arm_neon.h>
#endif
namespace rank_bench {
template<class T,bool Sum>void scan_blocks(T* f,unsigned end){
    unsigned p=1;
#if defined(__aarch64__) && defined(__ARM_NEON)
    if constexpr(sizeof(T)==2){
      const auto zero=vdupq_n_u16(0);
      for(;p+8<=end;p+=8){auto v=vld1q_u16(f+p);
        if constexpr(Sum){
          v=vaddq_u16(v,vextq_u16(zero,v,7));v=vaddq_u16(v,vextq_u16(zero,v,6));v=vaddq_u16(v,vextq_u16(zero,v,4));v=vaddq_u16(v,vdupq_n_u16(f[p-1]));
        }else{
          if(vminvq_u16(v)!=0)continue;v=vmaxq_u16(v,vextq_u16(zero,v,7));v=vmaxq_u16(v,vextq_u16(zero,v,6));v=vmaxq_u16(v,vextq_u16(zero,v,4));v=vmaxq_u16(v,vdupq_n_u16(f[p-1]));
        }vst1q_u16(f+p,v);
      }
    }else{
      const auto zero=vdupq_n_u32(0);
      for(;p+4<=end;p+=4){auto v=vld1q_u32(f+p);
        if constexpr(Sum){v=vaddq_u32(v,vextq_u32(zero,v,3));v=vaddq_u32(v,vextq_u32(zero,v,2));v=vaddq_u32(v,vdupq_n_u32(f[p-1]));}
        else{if(vminvq_u32(v)!=0)continue;v=vmaxq_u32(v,vextq_u32(zero,v,3));v=vmaxq_u32(v,vextq_u32(zero,v,2));v=vmaxq_u32(v,vdupq_n_u32(f[p-1]));}
        vst1q_u32(f+p,v);
      }
    }
#endif
    for(;p<end;++p){if constexpr(Sum)f[p]+=f[p-1];else if(!f[p])f[p]=f[p-1];}
}
template<class T,unsigned L,bool Rank,int Fast,bool Islands=false>
RasterProfile refined(const V&x,U width){
    if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
    if constexpr(sizeof(T)==2)if(x.size()>65535)return refined<unsigned,L,Rank,Fast,Islands>(x,width);
    unsigned n=x.size(),w=width,span=x.back()-x.front(),rows=(span+w)/w+1,per=n/L;U base=x.front();
    std::vector<T> a(std::size_t(rows+1)*w);T* f=a.data()+w;
    if constexpr(Islands){unsigned i=0;for(;i+4<=n;i+=4){if(x[i+3]!=x[i]){
        f[x[i]-base+1]=i+1;f[x[i+1]-base+1]=i+2;f[x[i+2]-base+1]=i+3;}f[x[i+3]-base+1]=i+4;}
        for(;i<n;i++)f[x[i]-base+1]=i+1;
    }else{
      for(unsigned k=0;k<per;k++)for(unsigned lane=0;lane<L;lane++){unsigned i=k+lane*per;auto& cell=f[x[i]-base+1];if constexpr(Rank)cell=T(i+1);else ++cell;}
      for(unsigned i=per*L;i<n;i++){auto &cell=f[x[i]-base+1];if constexpr(Rank)cell=T(i+1);else ++cell;}
      if constexpr(Rank && L>1)for(unsigned lane=1;lane<L;lane++){unsigned i=lane*per;if(i && x[i]==x[i-1])f[x[i]-base+1]=std::upper_bound(x.begin()+i,x.end(),x[i])-x.begin();}
    }
    if constexpr(Fast==2)scan_blocks<T,!Rank>(f,span+2);
    else if constexpr(Fast==1 && Rank){unsigned p=1;for(;p+8<=span+2;p+=8){bool missing=false;for(unsigned j=0;j<8;j++)missing|=f[p+j]==0;
        if(missing)for(unsigned j=0;j<8;j++)if(!f[p+j])f[p+j]=f[p+j-1];}for(;p<span+2;p++)if(!f[p])f[p]=f[p-1];}
    else{T prev=0;for(unsigned p=1;p<=span+1;p++){if constexpr(Rank)prev=std::max(prev,f[p]);else prev+=f[p];f[p]=prev;}}
    std::fill(f+span+1,a.data()+a.size(),T(n));std::vector<T> peaks(w);
    for(unsigned j=0;j<rows;j++){auto lo=a.data()+std::size_t(j)*w;for(unsigned p=0;p<w;p++)peaks[p]=std::max(peaks[p],T(lo[w+p]-lo[p]));}
    return frequencies(peaks);
}
}
