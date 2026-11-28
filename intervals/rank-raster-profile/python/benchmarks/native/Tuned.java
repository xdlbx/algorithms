import java.util.*;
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
  static int repair16(char[] f,int begin,int end,boolean sum){
    var species=ShortVector.SPECIES_128;int lanes=species.length(),i=begin;var zero=ShortVector.zero(species);
    for(;i+lanes<=end;i+=lanes){var v=ShortVector.fromCharArray(species,f,i);
      if(!sum && !v.compare(VectorOperators.EQ,(short)0).anyTrue())continue;
      if(sum){v=v.add(v.unslice(1));v=v.add(v.unslice(2));v=v.add(v.unslice(4));v=v.add((short)f[i-1]);}
      else{v=v.lanewise(VectorOperators.UMAX,v.unslice(1));v=v.lanewise(VectorOperators.UMAX,v.unslice(2));v=v.lanewise(VectorOperators.UMAX,v.unslice(4));v=v.lanewise(VectorOperators.UMAX,(short)f[i-1]);}v.intoCharArray(f,i);}
    return i;
  }
  static int repair32(int[] f,int begin,int end,boolean sum){
    var species=IntVector.SPECIES_128;int lanes=species.length(),i=begin;
    for(;i+lanes<=end;i+=lanes){var v=IntVector.fromArray(species,f,i);if(!sum && !v.compare(VectorOperators.EQ,0).anyTrue())continue;
      if(sum){v=v.add(v.unslice(1));v=v.add(v.unslice(2));v=v.add(f[i-1]);}
      else{v=v.max(v.unslice(1));v=v.max(v.unslice(2));v=v.max(f[i-1]);}v.intoArray(f,i);}
    return i;
  }
  static long[] run16(long[] x,int w,int span,int lanes,boolean rank,int fast,boolean island){
    int n=x.length,rows=(span+w)/w+1,per=n/lanes;long base=x[0];char[] a=new char[(rows+1)*w];
    if(island){
      int i=0;for(;i+4<=n;i+=4){if(x[i]!=x[i+3]){a[w+1+(int)(x[i]-base)]=(char)(i+1);a[w+1+(int)(x[i+1]-base)]=(char)(i+2);a[w+1+(int)(x[i+2]-base)]=(char)(i+3);}a[w+1+(int)(x[i+3]-base)]=(char)(i+4);}
      for(;i<n;i++)a[w+1+(int)(x[i]-base)]=(char)(i+1);
    }else{
      for(int k=0;k<per;k++)for(int l=0;l<lanes;l++){int i=k+l*per,t=w+1+(int)(x[i]-base);if(rank)a[t]=(char)(i+1);else a[t]++;}
      for(int i=per*lanes;i<n;i++){int t=w+1+(int)(x[i]-base);if(rank)a[t]=(char)(i+1);else a[t]++;}
      if(rank&&lanes>1)for(int l=1;l<lanes;l++){int i=l*per;if(i>0&&x[i]==x[i-1])a[w+1+(int)(x[i]-base)]=(char)upper(x,x[i]);}
    }
    int end=w+span+2,p=w+1;
    if(fast==2)p=repair16(a,p,end,!rank);
    if(fast==1 && rank){for(;p+8<=end;p+=8){int zeros=0;for(int j=0;j<8;j++)zeros|=a[p+j]-1;
        if(zeros<0)for(int j=0;j<8;j++)if(a[p+j]==0)a[p+j]=a[p+j-1];}}
    int acc=a[p-1];for(;p<end;p++){acc=rank?Math.max(acc,a[p]):acc+a[p];a[p]=(char)acc;}
    Arrays.fill(a,end-1,a.length,(char)n);char[] peaks=new char[w];
    for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w;for(int k=0;k<w;k++)peaks[k]=(char)Math.max(peaks[k],a[hi+k]-a[lo+k]);}
    int highest=0;for(char v:peaks)highest=Math.max(highest,v);long[] hist=new long[highest+1];for(char v:peaks)hist[v]++;return Peak.compact(hist);
  }
  static long[] run32(long[] x,int w,int span,int lanes,boolean rank,int fast,boolean island){
    int n=x.length,rows=(span+w)/w+1,per=n/lanes;long base=x[0];int[] a=new int[(rows+1)*w];
    if(island){
      int i=0;for(;i+4<=n;i+=4){if(x[i]!=x[i+3]){a[w+1+(int)(x[i]-base)]=(int)(i+1);a[w+1+(int)(x[i+1]-base)]=(int)(i+2);a[w+1+(int)(x[i+2]-base)]=(int)(i+3);}a[w+1+(int)(x[i+3]-base)]=(int)(i+4);}
      for(;i<n;i++)a[w+1+(int)(x[i]-base)]=(int)(i+1);
    }else{
      for(int k=0;k<per;k++)for(int l=0;l<lanes;l++){int i=k+l*per,t=w+1+(int)(x[i]-base);if(rank)a[t]=(int)(i+1);else a[t]++;}
      for(int i=per*lanes;i<n;i++){int t=w+1+(int)(x[i]-base);if(rank)a[t]=(int)(i+1);else a[t]++;}
      if(rank&&lanes>1)for(int l=1;l<lanes;l++){int i=l*per;if(i>0&&x[i]==x[i-1])a[w+1+(int)(x[i]-base)]=(int)upper(x,x[i]);}
    }
    int end=w+span+2,p=w+1;
    if(fast==2)p=repair32(a,p,end,!rank);
    if(fast==1 && rank){for(;p+8<=end;p+=8){int zeros=0;for(int j=0;j<8;j++)zeros|=a[p+j]-1;
        if(zeros<0)for(int j=0;j<8;j++)if(a[p+j]==0)a[p+j]=a[p+j-1];}}
    int acc=a[p-1];for(;p<end;p++){acc=rank?Math.max(acc,a[p]):acc+a[p];a[p]=(int)acc;}
    Arrays.fill(a,end-1,a.length,(int)n);int[] peaks=new int[w];
    for(int j=0;j<rows;j++){int lo=j*w,hi=lo+w;for(int k=0;k<w;k++)peaks[k]=(int)Math.max(peaks[k],a[hi+k]-a[lo+k]);}
    int highest=0;for(int v:peaks)highest=Math.max(highest,v);long[] hist=new long[highest+1];for(int v:peaks)hist[v]++;return Peak.compact(hist);
  }
}
