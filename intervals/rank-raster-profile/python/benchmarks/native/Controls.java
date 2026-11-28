import java.util.*;
import research.algorithms.intervals.RankRasterProfile;
final class Controls {
  static void bank(long[] x,long base,int span,int[] f,int off,int banks,boolean narrow){
    int stride=span+1;
    if(narrow && x.length<=65535){
      char[] tmp=new char[banks*stride];
      for(int i=0;i<x.length;i++)tmp[(i&(banks-1))*stride+(int)(x[i]-base)]++;
      for(int t=0;t<stride;t++){int sum=0;for(int j=0;j<banks;j++)sum+=tmp[j*stride+t];f[off+1+t]=sum;}
    }else{
      int[] tmp=new int[banks*stride];
      for(int i=0;i<x.length;i++)tmp[(i&(banks-1))*stride+(int)(x[i]-base)]++;
      for(int t=0;t<stride;t++){int sum=0;for(int j=0;j<banks;j++)sum+=tmp[j*stride+t];f[off+1+t]=sum;}
    }
  }
  static long[] model(long[]x,long width,int fill,int fold){
    if(x.length==0 || width==0)return RankRasterProfile.profile(x,width);
    long extent=x[x.length-1]-x[0];if(Long.compareUnsigned(extent,width)<0 || Long.compareUnsigned(extent,4194304)>=0
      || Long.compareUnsigned(width,1048576)>0 || extent+3*width+1>8388608 || extent>65535 && x.length<(extent+16)/16)return RankRasterProfile.profile(x,width);
    int w=(int)width,span=(int)extent,n=x.length,rows=(span+w)/w+1;long base=x[0];
    int[] f=new int[(rows+1)*w];
    if(fill==0 || fill==9){
      for(int i=0;i<n;i++)f[w+1+(int)(x[i]-base)]=i+1;
      int prev=0;for(int t=w+1;t<=w+span+1;t++){if(fill==9){if(f[t]!=0)prev=f[t];else f[t]=prev;}else{prev=Math.max(prev,f[t]);f[t]=prev;}}
    }else if(fill==2 || fill==10){
      int t=1,i=0;if(fill==10)while(i+8<n){if(t>x[i+8]-base){i+=8;continue;}
        for(int j=i;j<i+8;j++){int stop=(int)(x[j]-base);while(t<=stop)f[w+t++]=j;}i+=8;}
      for(;i<n;i++){int stop=(int)(x[i]-base);while(t<=stop)f[w+t++]=i;}
    }else if(fill==3){int i=0;for(int t=0;t<=span;t++){while(i<n && x[i]-base==t)++i;f[w+t+1]=i;}}
    else{
      if(fill==1){for(long z:x)f[w+1+(int)(z-base)]++;}
      else if(fill==4 || fill==8 || fill==14 || fill==18)bank(x,base,span,f,w,fill>=10?fill-10:fill,fill>=10);
      else {for(int i=0;i<n;){long v=x[i];int j=i+1;if(fill==7)while(j+7<n && x[j+7]==v)j+=8;
           while(j<n && x[j]==v)++j;f[w+1+(int)(v-base)]=j-i;i=j;}}
      if(fold!=3){int prev=0;for(int i=w+1;i<=w+span+1;i++){prev+=f[i];f[i]=prev;}}
    }
    int[] peaks=new int[w];
    if(fold==3){int live=0,p=0;for(int k=0;k<rows*w;k++){live+=f[k+w]-f[k];peaks[p]=Math.max(peaks[p],live);if(++p==w)p=0;}}
    else{
      Arrays.fill(f,w+span+1,f.length,n);
      if(fold==1){for(int p=0;p<w;p+=64){int end=Math.min(w,p+64);for(int j=0;j<rows;j++){int lo=j*w;for(int k=p;k<end;k++)peaks[k]=Math.max(peaks[k],f[lo+w+k]-f[lo+k]);}}}
      else if(fold==2){int p=0;for(int k=0;k<rows*w;k++){peaks[p]=Math.max(peaks[p],f[k+w]-f[k]);if(++p==w)p=0;}}
      else {for(int row=0;row<rows;row++){int lo=row*w,hi=lo+w;for(int p=0;p<w;p++)peaks[p]=Math.max(peaks[p],f[hi+p]-f[lo+p]);}}
    }
    int highest=0;for(int k:peaks)highest=Math.max(highest,k);long[] counts=new long[highest+1];for(int k:peaks)counts[k]++;return Peak.compact(counts);
  }
}
