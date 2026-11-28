import java.util.*;
final class Envelope {
    record S(long l,long r,int h){}
    static void add(ArrayList<S> v,long l,long r,int h){if(Peak.cmp(l,r)<0)v.add(new S(l,r,h));}
    static int find(int[] p,int i){while(i!=p[i]){p[i]=p[p[i]];i=p[i];}return i;}
    static long[] profile(long[]x,long w){
        if(x.length==0)return new long[]{0,w};
        int K=0,left=0;for(int i=0;i<x.length;i++){while(Peak.cmp(x[i]-x[left],w)>=0)left++;K=Math.max(K,i-left+1);}
        int L=(K>>>1)+(K&1);if(K==L)return new long[]{K,w};
        var spans=new ArrayList<S>();int h=0,i=0,j=0;long last=0,key=0;
        while(i<x.length || j<x.length){
            long a=i<x.length?x[i]:0,b=j<x.length?x[j]+w:0;
            int z=i==x.length ? 1 : j==x.length || Peak.cmp(b,x[j])<0 ? -1 : Peak.cmp(a,b);
            long t=z<=0?a:b,raw=z<=0?x[i]:x[j];
            if(h>L){
                long d=t-last,p=Long.remainderUnsigned(key,w);
                if(Peak.cmp(d,w-p)<=0)add(spans,p,p+d,h);
                else{add(spans,p,w,h);add(spans,0,d-(w-p),h);}
            }
            if(z<=0){long v=x[i];do{++i;++h;}while(i<x.length && x[i]==v);}
            if(z>=0){long v=x[j];do{++j;--h;}while(j<x.length && x[j]==v);}
            last=t;key=raw;
        }
        if(spans.isEmpty())return new long[]{L,w};
        spans.sort((a,b)->Integer.compare(b.h,a.h));
        boolean dense=Peak.cmp(w,65536)<=0 && w<=2L*spans.size()+1024;
        long[] coords=null;int n;
        if(dense)n=(int)w;
        else{coords=new long[2+2*spans.size()];int m=0;coords[m++]=Long.MIN_VALUE;coords[m++]=w^Long.MIN_VALUE;for(S s:spans){coords[m++]=s.l^Long.MIN_VALUE;coords[m++]=s.r^Long.MIN_VALUE;}Arrays.sort(coords);int end=0;for(long v:coords)if(end==0||v!=coords[end-1])coords[end++]=v;n=end-1;}
        int[] parent=new int[n+1];for(i=0;i<=n;i++)parent[i]=i;long[] hist=new long[K+1];hist[L]=w;
        for(S s:spans){
            int l=dense?(int)s.l:Arrays.binarySearch(coords,0,n+1,s.l^Long.MIN_VALUE),r=dense?(int)s.r:Arrays.binarySearch(coords,0,n+1,s.r^Long.MIN_VALUE);
            for(int k=find(parent,l);k<r;k=find(parent,k+1)){long size=dense?1:coords[k+1]-coords[k];hist[s.h]+=size;hist[L]-=size;parent[k]=find(parent,k+1);}
        }
        return Peak.compact(hist);
    }
}
