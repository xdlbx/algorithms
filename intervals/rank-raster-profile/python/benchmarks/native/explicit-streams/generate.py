from pathlib import Path
d=Path(__file__).resolve().parent
meta=[]
cpp='''#pragma once
#include "full_registry.hpp"
namespace unrolled {
using namespace rank_bench;
'''
java='''import java.util.*;
import jdk.incubator.vector.*;
import research.algorithms.intervals.RankRasterProfile;
final class Unrolled {
'''
for lanes in [4,8,16]:
 for bits in [16,32]:
  for simd in ([False,True] if lanes==8 else [False]):
   for vrows in ([False,True] if lanes==8 and simd else [False]):
    key=f'explicit{lanes}-u{bits}'+('-simd' if simd else '')+('-rows' if vrows else '')
    fn=key.replace('-','_');meta.append((key,fn))
    typ='uint16_t' if bits==16 else 'unsigned';jtyp='char' if bits==16 else 'int'
    cpp+=f'''inline RasterProfile {fn}(const V& x,U width){{
 if(x.empty()||!width||x.back()-x.front()<width||!dense_ok(x.size(),x.back()-x.front(),width))return rank_raster_profile(x,width);
'''+('if(x.size()>65535)return refined<unsigned,8,false,2>(x,width);\n' if bits==16 else '')+f'''unsigned w=width,n=x.size(),span=x.back()-x.front(),rows=(span+w)/w+1,interval=n/{lanes};U base=x.front();
 std::vector<{typ}> a((rows+1)*w);auto* f=a.data()+w;
'''
    for k in range(lanes):cpp+=f'const auto* in{k}=x.data()+{k}*interval;\n'
    cpp+='for(unsigned i=0;i<interval;++i){\n'
    for k in range(lanes):cpp+=f' ++f[in{k}[i]-base+1];\n'
    cpp+='}\n'+f'for(unsigned i=interval*{lanes};i<n;++i)++f[x[i]-base+1];\n'
    if simd:cpp+=f'scan_blocks<{typ},true>(f,span+2);\n'
    else:cpp+=f'{typ} acc=0;for(unsigned t=1;t<=span+1;++t){{acc+=f[t];f[t]=acc;}}\n'
    cpp+=f'std::fill(f+span+1,a.data()+a.size(),static_cast<{typ}>(n));std::vector<{typ}> peaks(w);\n'
    cpp+='for(unsigned j=0;j<rows;++j){auto l=a.data()+j*w;unsigned k=0;\n'
    if vrows:
     lane=8 if bits==16 else 4;suf=f'u{bits}';cpp+=f'#if defined(__aarch64__) && defined(__ARM_NEON)\n for(;k+{lane}<=w;k+={lane}){{auto v=vsubq_{suf}(vld1q_{suf}(l+k+w),vld1q_{suf}(l+k));vst1q_{suf}(peaks.data()+k,vmaxq_{suf}(vld1q_{suf}(peaks.data()+k),v));}}\n#endif\n'
    cpp+=f'for(;k<w;++k)peaks[k]=std::max(peaks[k],static_cast<{typ}>(l[k+w]-l[k]));}}return frequencies(peaks);}}\n'
    java+=f'''static long[] {fn}(long[] x,long width){{
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
'''+('if(x.length>65535)return Tuned.model(x,width,32,8,false,2,false);\n' if bits==16 else '')+f'''int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/{lanes};long base=x[0];{jtyp}[] f=new {jtyp}[(rows+1)*w];
'''
    for k in range(lanes):java+=f'int i{k}=interval*{k};\n'
    java+='for(int i=0;i<interval;++i){\n'
    for k in range(lanes):java+=f' ++f[w+1+(int)(x[i{k}++]-base)];\n'
    java+='}\n'+f'for(int i=interval*{lanes};i<n;++i)++f[w+1+(int)(x[i]-base)];\nint t=w+1;'
    if simd:java+=f't=Tuned.repair{bits}(f,t,w+span+2,true);'
    java+=f'int accum=f[t-1];for(;t<=w+span+1;++t){{accum+=f[t];f[t]=({jtyp})accum;}}Arrays.fill(f,w+span+1,f.length,({jtyp})n);{jtyp}[] peaks=new {jtyp}[w];\n'
    java+='for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;\n'
    if vrows:
     vec='ShortVector' if bits==16 else 'IntVector';load='fromCharArray' if bits==16 else 'fromArray';store='intoCharArray' if bits==16 else 'intoArray';lane=8 if bits==16 else 4
     java+=f'var sp={vec}.SPECIES_128;for(;k+{lane}<=w;k+={lane}){{var v={vec}.{load}(sp,f,hi+k).sub({vec}.{load}(sp,f,lo+k));v.lanewise(VectorOperators.UMAX,{vec}.{load}(sp,peaks,k)).{store}(peaks,k);}}\n'
    java+=f'for(;k<w;k++)peaks[k]=({jtyp})Math.max(peaks[k],f[hi+k]-f[lo+k]);}}int top=0;for({jtyp} h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for({jtyp} h:peaks)hist[h]++;return Peak.compact(hist);}}\n'
cpp+='}\ninline const std::map<std::string,Checked> unrolled_registry=[](){auto r=registry;'
java+='static final Map<String,Peak.Fn> methods=new HashMap<>(FullRegistry.methods);static{'
for name,fn in meta:cpp+=f'r["{name}"]=verify_return<unrolled::{fn}>;\n';java+=f'methods.put("{name}",Unrolled::{fn});\n'
(d/'unrolled.hpp').write_text(cpp+'return r;}();\n');(d/'Unrolled.java').write_text(java+'}}\n');(d/'added.txt').write_text('\n'.join(n for n,f in meta)+'\n')
