#pragma once
#include "full_registry.hpp"
namespace unrolled {
using namespace rank_bench;
inline RasterProfile explicit4_u16(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
if(x.size()>65535)return refined<unsigned,8,false,2>(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/4;U base=x.front();
 std::vector<uint16_t> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
}
for(unsigned i=interval*4;i<n;++i)++f[x[i]-base+1];
uint16_t acc=0;for(unsigned t=1;t<=span+1;++t){acc+=f[t];f[t]=acc;}
std::fill(f+span+1,a.data()+a.size(),static_cast<uint16_t>(n));std::vector<uint16_t> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<uint16_t>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit4_u32(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/4;U base=x.front();
 std::vector<unsigned> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
}
for(unsigned i=interval*4;i<n;++i)++f[x[i]-base+1];
unsigned acc=0;for(unsigned t=1;t<=span+1;++t){acc+=f[t];f[t]=acc;}
std::fill(f+span+1,a.data()+a.size(),static_cast<unsigned>(n));std::vector<unsigned> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<unsigned>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit8_u16(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
if(x.size()>65535)return refined<unsigned,8,false,2>(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/8;U base=x.front();
 std::vector<uint16_t> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
}
for(unsigned i=interval*8;i<n;++i)++f[x[i]-base+1];
uint16_t acc=0;for(unsigned t=1;t<=span+1;++t){acc+=f[t];f[t]=acc;}
std::fill(f+span+1,a.data()+a.size(),static_cast<uint16_t>(n));std::vector<uint16_t> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<uint16_t>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit8_u16_simd(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
if(x.size()>65535)return refined<unsigned,8,false,2>(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/8;U base=x.front();
 std::vector<uint16_t> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
}
for(unsigned i=interval*8;i<n;++i)++f[x[i]-base+1];
scan_blocks<uint16_t,true>(f,span+2);
std::fill(f+span+1,a.data()+a.size(),static_cast<uint16_t>(n));std::vector<uint16_t> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<uint16_t>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit8_u16_simd_rows(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
if(x.size()>65535)return refined<unsigned,8,false,2>(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/8;U base=x.front();
 std::vector<uint16_t> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
}
for(unsigned i=interval*8;i<n;++i)++f[x[i]-base+1];
scan_blocks<uint16_t,true>(f,span+2);
std::fill(f+span+1,a.data()+a.size(),static_cast<uint16_t>(n));std::vector<uint16_t> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
#if defined(__aarch64__) && defined(__ARM_NEON)
 for(;k+8<=w;k+=8){auto v=vsubq_u16(vld1q_u16(l+k+w),vld1q_u16(l+k));vst1q_u16(peaks.data()+k,vmaxq_u16(vld1q_u16(peaks.data()+k),v));}
#endif
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<uint16_t>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit8_u32(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/8;U base=x.front();
 std::vector<unsigned> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
}
for(unsigned i=interval*8;i<n;++i)++f[x[i]-base+1];
unsigned acc=0;for(unsigned t=1;t<=span+1;++t){acc+=f[t];f[t]=acc;}
std::fill(f+span+1,a.data()+a.size(),static_cast<unsigned>(n));std::vector<unsigned> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<unsigned>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit8_u32_simd(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/8;U base=x.front();
 std::vector<unsigned> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
}
for(unsigned i=interval*8;i<n;++i)++f[x[i]-base+1];
scan_blocks<unsigned,true>(f,span+2);
std::fill(f+span+1,a.data()+a.size(),static_cast<unsigned>(n));std::vector<unsigned> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<unsigned>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit8_u32_simd_rows(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/8;U base=x.front();
 std::vector<unsigned> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
}
for(unsigned i=interval*8;i<n;++i)++f[x[i]-base+1];
scan_blocks<unsigned,true>(f,span+2);
std::fill(f+span+1,a.data()+a.size(),static_cast<unsigned>(n));std::vector<unsigned> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
#if defined(__aarch64__) && defined(__ARM_NEON)
 for(;k+4<=w;k+=4){auto v=vsubq_u32(vld1q_u32(l+k+w),vld1q_u32(l+k));vst1q_u32(peaks.data()+k,vmaxq_u32(vld1q_u32(peaks.data()+k),v));}
#endif
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<unsigned>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit16_u16(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
if(x.size()>65535)return refined<unsigned,8,false,2>(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/16;U base=x.front();
 std::vector<uint16_t> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
const auto* in8=x.data()+8*interval;
const auto* in9=x.data()+9*interval;
const auto* in10=x.data()+10*interval;
const auto* in11=x.data()+11*interval;
const auto* in12=x.data()+12*interval;
const auto* in13=x.data()+13*interval;
const auto* in14=x.data()+14*interval;
const auto* in15=x.data()+15*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
 ++f[in8[i]-base+1];
 ++f[in9[i]-base+1];
 ++f[in10[i]-base+1];
 ++f[in11[i]-base+1];
 ++f[in12[i]-base+1];
 ++f[in13[i]-base+1];
 ++f[in14[i]-base+1];
 ++f[in15[i]-base+1];
}
for(unsigned i=interval*16;i<n;++i)++f[x[i]-base+1];
uint16_t acc=0;for(unsigned t=1;t<=span+1;++t){acc+=f[t];f[t]=acc;}
std::fill(f+span+1,a.data()+a.size(),static_cast<uint16_t>(n));std::vector<uint16_t> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<uint16_t>(l[k+w]-l[k]));}return frequencies(peaks);}
inline RasterProfile explicit16_u32(const V& x,U width){
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/16;U base=x.front();
 std::vector<unsigned> a((rows+1)*w);auto* f=a.data()+w;
const auto* in0=x.data()+0*interval;
const auto* in1=x.data()+1*interval;
const auto* in2=x.data()+2*interval;
const auto* in3=x.data()+3*interval;
const auto* in4=x.data()+4*interval;
const auto* in5=x.data()+5*interval;
const auto* in6=x.data()+6*interval;
const auto* in7=x.data()+7*interval;
const auto* in8=x.data()+8*interval;
const auto* in9=x.data()+9*interval;
const auto* in10=x.data()+10*interval;
const auto* in11=x.data()+11*interval;
const auto* in12=x.data()+12*interval;
const auto* in13=x.data()+13*interval;
const auto* in14=x.data()+14*interval;
const auto* in15=x.data()+15*interval;
for(unsigned i=0;i<interval;++i){
 ++f[in0[i]-base+1];
 ++f[in1[i]-base+1];
 ++f[in2[i]-base+1];
 ++f[in3[i]-base+1];
 ++f[in4[i]-base+1];
 ++f[in5[i]-base+1];
 ++f[in6[i]-base+1];
 ++f[in7[i]-base+1];
 ++f[in8[i]-base+1];
 ++f[in9[i]-base+1];
 ++f[in10[i]-base+1];
 ++f[in11[i]-base+1];
 ++f[in12[i]-base+1];
 ++f[in13[i]-base+1];
 ++f[in14[i]-base+1];
 ++f[in15[i]-base+1];
}
for(unsigned i=interval*16;i<n;++i)++f[x[i]-base+1];
unsigned acc=0;for(unsigned t=1;t<=span+1;++t){acc+=f[t];f[t]=acc;}
std::fill(f+span+1,a.data()+a.size(),static_cast<unsigned>(n));std::vector<unsigned> peaks(w);
for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;
for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<unsigned>(l[k+w]-l[k]));}return frequencies(peaks);}
}
inline const std::map<std::string,Checked> unrolled_registry=[](){auto r=registry;r["explicit4-u16"]=verify_return<unrolled::explicit4_u16>;
r["explicit4-u32"]=verify_return<unrolled::explicit4_u32>;
r["explicit8-u16"]=verify_return<unrolled::explicit8_u16>;
r["explicit8-u16-simd"]=verify_return<unrolled::explicit8_u16_simd>;
r["explicit8-u16-simd-rows"]=verify_return<unrolled::explicit8_u16_simd_rows>;
r["explicit8-u32"]=verify_return<unrolled::explicit8_u32>;
r["explicit8-u32-simd"]=verify_return<unrolled::explicit8_u32_simd>;
r["explicit8-u32-simd-rows"]=verify_return<unrolled::explicit8_u32_simd_rows>;
r["explicit16-u16"]=verify_return<unrolled::explicit16_u16>;
r["explicit16-u32"]=verify_return<unrolled::explicit16_u32>;
return r;}();
