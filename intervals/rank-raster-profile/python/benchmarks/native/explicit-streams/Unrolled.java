import java.util.*;
import jdk.incubator.vector.*;
import research.algorithms.intervals.RankRasterProfile;
final class Unrolled {
static long[] explicit4_u16(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
if(x.length>65535)return Tuned.model(x,width,32,8,false,2,false);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/4;long base=x[0];char[] f=new char[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
}
for(int i=interval*4;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(char)accum;}Arrays.fill(f,w+span+1,f.length,(char)n);char[] peaks=new char[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(char)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(char h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(char h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit4_u32(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/4;long base=x[0];int[] f=new int[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
}
for(int i=interval*4;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(int)accum;}Arrays.fill(f,w+span+1,f.length,(int)n);int[] peaks=new int[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(int)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(int h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(int h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit8_u16(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
if(x.length>65535)return Tuned.model(x,width,32,8,false,2,false);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/8;long base=x[0];char[] f=new char[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
}
for(int i=interval*8;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(char)accum;}Arrays.fill(f,w+span+1,f.length,(char)n);char[] peaks=new char[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(char)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(char h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(char h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit8_u16_simd(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
if(x.length>65535)return Tuned.model(x,width,32,8,false,2,false);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/8;long base=x[0];char[] f=new char[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
}
for(int i=interval*8;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;t=Tuned.repair16(f,t,w+span+2,true);int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(char)accum;}Arrays.fill(f,w+span+1,f.length,(char)n);char[] peaks=new char[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(char)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(char h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(char h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit8_u16_simd_rows(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
if(x.length>65535)return Tuned.model(x,width,32,8,false,2,false);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/8;long base=x[0];char[] f=new char[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
}
for(int i=interval*8;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;t=Tuned.repair16(f,t,w+span+2,true);int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(char)accum;}Arrays.fill(f,w+span+1,f.length,(char)n);char[] peaks=new char[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
var sp=ShortVector.SPECIES_128;for(;k+8<=w;k+=8){var v=ShortVector.fromCharArray(sp,f,hi+k).sub(ShortVector.fromCharArray(sp,f,lo+k));v.lanewise(VectorOperators.UMAX,ShortVector.fromCharArray(sp,peaks,k)).intoCharArray(peaks,k);}
for(;k<w;k++)peaks[k]=(char)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(char h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(char h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit8_u32(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/8;long base=x[0];int[] f=new int[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
}
for(int i=interval*8;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(int)accum;}Arrays.fill(f,w+span+1,f.length,(int)n);int[] peaks=new int[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(int)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(int h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(int h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit8_u32_simd(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/8;long base=x[0];int[] f=new int[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
}
for(int i=interval*8;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;t=Tuned.repair32(f,t,w+span+2,true);int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(int)accum;}Arrays.fill(f,w+span+1,f.length,(int)n);int[] peaks=new int[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(int)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(int h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(int h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit8_u32_simd_rows(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/8;long base=x[0];int[] f=new int[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
}
for(int i=interval*8;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;t=Tuned.repair32(f,t,w+span+2,true);int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(int)accum;}Arrays.fill(f,w+span+1,f.length,(int)n);int[] peaks=new int[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
var sp=IntVector.SPECIES_128;for(;k+4<=w;k+=4){var v=IntVector.fromArray(sp,f,hi+k).sub(IntVector.fromArray(sp,f,lo+k));v.lanewise(VectorOperators.UMAX,IntVector.fromArray(sp,peaks,k)).intoArray(peaks,k);}
for(;k<w;k++)peaks[k]=(int)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(int h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(int h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit16_u16(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
if(x.length>65535)return Tuned.model(x,width,32,8,false,2,false);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/16;long base=x[0];char[] f=new char[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
int i8=interval*8;
int i9=interval*9;
int i10=interval*10;
int i11=interval*11;
int i12=interval*12;
int i13=interval*13;
int i14=interval*14;
int i15=interval*15;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
 ++f[w+1+(int)(x[i8++]-base)];
 ++f[w+1+(int)(x[i9++]-base)];
 ++f[w+1+(int)(x[i10++]-base)];
 ++f[w+1+(int)(x[i11++]-base)];
 ++f[w+1+(int)(x[i12++]-base)];
 ++f[w+1+(int)(x[i13++]-base)];
 ++f[w+1+(int)(x[i14++]-base)];
 ++f[w+1+(int)(x[i15++]-base)];
}
for(int i=interval*16;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(char)accum;}Arrays.fill(f,w+span+1,f.length,(char)n);char[] peaks=new char[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(char)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(char h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(char h:peaks)hist[h]++;return Peak.compact(hist);}
static long[] explicit16_u32(long[] x,long width){
 if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
 long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0||Long.compareUnsigned(extent,4194304)>=0||Long.compareUnsigned(width,1048576)>0||extent+3*width+1>8388608||extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
int w=(int)width,n=x.length,span=(int)extent,rows=(span+w)/w+1,interval=n/16;long base=x[0];int[] f=new int[(rows+1)*w];
int i0=interval*0;
int i1=interval*1;
int i2=interval*2;
int i3=interval*3;
int i4=interval*4;
int i5=interval*5;
int i6=interval*6;
int i7=interval*7;
int i8=interval*8;
int i9=interval*9;
int i10=interval*10;
int i11=interval*11;
int i12=interval*12;
int i13=interval*13;
int i14=interval*14;
int i15=interval*15;
for(int i=0;i<interval;++i){
 ++f[w+1+(int)(x[i0++]-base)];
 ++f[w+1+(int)(x[i1++]-base)];
 ++f[w+1+(int)(x[i2++]-base)];
 ++f[w+1+(int)(x[i3++]-base)];
 ++f[w+1+(int)(x[i4++]-base)];
 ++f[w+1+(int)(x[i5++]-base)];
 ++f[w+1+(int)(x[i6++]-base)];
 ++f[w+1+(int)(x[i7++]-base)];
 ++f[w+1+(int)(x[i8++]-base)];
 ++f[w+1+(int)(x[i9++]-base)];
 ++f[w+1+(int)(x[i10++]-base)];
 ++f[w+1+(int)(x[i11++]-base)];
 ++f[w+1+(int)(x[i12++]-base)];
 ++f[w+1+(int)(x[i13++]-base)];
 ++f[w+1+(int)(x[i14++]-base)];
 ++f[w+1+(int)(x[i15++]-base)];
}
for(int i=interval*16;i<n;++i)++f[w+1+(int)(x[i]-base)];
int t=w+1;int accum=f[t-1];for(;t<=w+span+1;++t){accum+=f[t];f[t]=(int)accum;}Arrays.fill(f,w+span+1,f.length,(int)n);int[] peaks=new int[w];
for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w,k=0;
for(;k<w;k++)peaks[k]=(int)Math.max(peaks[k],f[hi+k]-f[lo+k]);}int top=0;for(int h:peaks)top=Math.max(top,h);long[] hist=new long[top+1];for(int h:peaks)hist[h]++;return Peak.compact(hist);}
static final Map<String,Peak.Fn> methods=new HashMap<>(FullRegistry.methods);static{methods.put("explicit4-u16",Unrolled::explicit4_u16);
methods.put("explicit4-u32",Unrolled::explicit4_u32);
methods.put("explicit8-u16",Unrolled::explicit8_u16);
methods.put("explicit8-u16-simd",Unrolled::explicit8_u16_simd);
methods.put("explicit8-u16-simd-rows",Unrolled::explicit8_u16_simd_rows);
methods.put("explicit8-u32",Unrolled::explicit8_u32);
methods.put("explicit8-u32-simd",Unrolled::explicit8_u32_simd);
methods.put("explicit8-u32-simd-rows",Unrolled::explicit8_u32_simd_rows);
methods.put("explicit16-u16",Unrolled::explicit16_u16);
methods.put("explicit16-u32",Unrolled::explicit16_u32);
}}
