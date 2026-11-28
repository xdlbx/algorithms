from pathlib import Path
D=Path(__file__).resolve().parent
modes={'rank-compact':(16,1,1,0,0),'rank-repair16':(16,1,1,2,0),'rank-repair32':(32,1,1,2,0),'rank-block16':(16,1,1,1,0),'rank-stream8':(16,8,1,2,0),'rank-islands':(16,1,1,2,1),'rank-portable-islands':(16,1,1,1,1),'rank-portable-stream8':(16,8,1,1,0)}
for L in (4,8,16):
 for B in (16,32):
  for fast in (0,2):modes[f'stream{L}-u{B}'+('-simd' if fast else '')]=(B,L,0,fast,0)
(D/'newmethods.txt').write_text('\n'.join(modes)+'\n')
c=(D/'registry.hpp').read_text().replace('#include "controls.hpp"','#include "refined.hpp"')
a=c.index('  {"rank-max"');new=''
for name,(bits,lanes,rank,fast,island) in modes.items():
 t='uint16_t' if bits==16 else 'unsigned'
 new+=f'  {{"{name}",verify_return<rank_bench::refined<{t},{lanes},{str(bool(rank)).lower()},{fast},{str(bool(island)).lower()}>>}},\n'
(D/'full_registry.hpp').write_text(c[:a]+new+c[a:])
j=(D/'Registry.java').read_text().replace('final class Registry','final class FullRegistry')
a=j.index('  static void put(')
new='  static {\n'
for name,(bits,lanes,rank,fast,island) in modes.items():new+=f'    methods.put("{name}",(x,w)->Tuned.model(x,w,{bits},{lanes},{str(bool(rank)).lower()},{fast},{str(bool(island)).lower()}));\n'
(D/'FullRegistry.java').write_text(j[:a]+new+'}\n'+j[a:])
src='''import java.util.*;
import jdk.incubator.vector.*;
import research.algorithms.intervals.RankRasterProfile;
final class Tuned {
 static int upper(long[]x,long v){int l=0,r=x.length;while(l<r){int m=(l+r)>>>1;if(Long.compareUnsigned(x[m],v)<=0)l=m+1;else r=m;}return l;}
 static long[] model(long[]x,long w,int bits,int lanes,boolean rank,int fast,boolean island){
    if(x.length==0||w==0)return RankRasterProfile.profile(x,w);
    long span=x[x.length-1]-x[0];
    if(Long.compareUnsigned(span,w)<0 || Long.compareUnsigned(span,4194304)>=0 || Long.compareUnsigned(w,1048576)>0 || span+3*w+1>8388608 || span>65535 && x.length<(span+16)/16)return RankRasterProfile.profile(x,w);
    return bits==16 && x.length<=65535?run16(x,(int)w,(int)span,lanes,rank,fast,island):run32(x,(int)w,(int)span,lanes,rank,fast,island);
 }
'''
src+=(D/'vector-prefix.java.txt').read_text()
for bits,t in [(16,'char'),(32,'int')]:src+=(D/'tuned_template.java.txt').read_text().replace('BITS',str(bits)).replace('TYPE',t)
(D/'Tuned.java').write_text(src+'}\n')
