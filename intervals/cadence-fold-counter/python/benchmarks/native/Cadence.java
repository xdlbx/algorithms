import java.util.Arrays;
import research.algorithms.intervals.PhaseWindowCounter;

final class Cadence {
    static int cmp(long x, long y) { return Long.compareUnsigned(x, y); }
    static long rem(long x, long w) { return Long.remainderUnsigned(x, w); }

    // The remaining interval [lo,hi] starts full. Interior holes are merged at finish.
    static final class Union {
        final long w;
        long lo, hi, firstX, firstSize;
        boolean active, empty;
        long[] starts, ends;
        int count;
        Union(long w) { this.w = w; hi = w - 1; }
        boolean add(long x, long size) {
            if (firstSize == 0 && !active) { firstX=x; firstSize=size; return true; }
            if (!active) { active=true; arc(firstX,firstSize); }
            arc(x,size);
            return !empty;
        }
        void arc(long x, long size) {
            long end=rem(x,w), right=end+1;
            if (cmp(size,right)<=0) cut(right-size,end);
            else { cut(0,end); if (!empty) cut(w-(size-right),w-1); }
        }
        void cut(long a,long b) {
            if (empty || cmp(b,lo)<0 || cmp(a,hi)>0) return;
            if (cmp(a,lo)<=0) {
                if (cmp(b,hi)>=0) empty=true; else lo=b+1;
            } else if (cmp(b,hi)>=0) hi=a-1;
            else {
                if (starts==null) { starts=new long[8]; ends=new long[8]; }
                else if (count==starts.length) {
                    starts=Arrays.copyOf(starts,count*2);
                    ends=Arrays.copyOf(ends,count*2);
                }
                starts[count]=a^Long.MIN_VALUE; ends[count]=b^Long.MIN_VALUE; count++;
            }
        }
        long finish() {
            if (!active) return w-firstSize;
            if (empty) return 0;
            if (count==0) return hi-lo+1;
            Arrays.sort(starts,0,count); Arrays.sort(ends,0,count);
            int i=0,j=0,depth=0; long covered=0,start=0;
            while(i<count || j<count) {
                if(i<count && (j==count || starts[i]<=ends[j])) {
                    long a=starts[i++]^Long.MIN_VALUE;
                    if(depth++==0) start=cmp(a,lo)<0?lo:a;
                } else {
                    long b=ends[j++]^Long.MIN_VALUE;
                    if(--depth==0) {
                        long end=cmp(b,hi)>0?hi:b;
                        if(cmp(start,end)<=0) covered+=end-start+1;
                    }
                }
            }
            return hi-lo+1-covered;
        }
    }
    static long count(long[] x,long w,int c) {
        int n=x.length;
        if(n<=c) return w;
        Union union=new Union(w);
        int chains=Math.min(c,n-c);
        for(int r=0;r<chains;r++) {
            long start=x[r],sum=0;
            for(int i=r;i<n-c;i+=c) {
                long y=x[i+c], gap=y-x[i];
                if(cmp(gap,w)<=0) {
                    if(cmp(gap,sum)<=0) return 0;
                    sum+=w-gap;
                } else {
                    if(sum!=0 && !union.add(start,sum)) return 0;
                    start=y; sum=0;
                }
            }
            if(sum!=0 && !union.add(start,sum)) return 0;
        }
        return union.finish();
    }
    static long peaks(long[] x,long w,int c) {
        if(x.length<=c) return w;
        Union holes=new Union(w);
        int limit=x.length-c;
        for(int r=0;r<Math.min(c,limit);++r){
            long peak=x[r],current=0,deepest=0;
            for(int i=r;i<limit;i+=c){
                long y=x[i+c],gap=y-x[i];
                if(cmp(gap,w)<=0){
                    if(cmp(gap,current)<=0) return 0;
                    current+=w-gap;
                    if(cmp(current,deepest)>0) deepest=current;
                }else{
                    long rise=gap-w;
                    if(cmp(rise,current)<=0)current-=rise;
                    else{
                        if(deepest!=0 && !holes.add(peak,deepest))return 0;
                        peak=y;current=deepest=0;
                    }
                }
            }
            if(deepest!=0 && !holes.add(peak,deepest))return 0;
        }
        return holes.finish();
    }
    static long probe(long[] x,long w,int c){
        if(x.length<=c)return w;
        boolean all=true;
        for(int i=c;i<x.length;i++)if(cmp(x[i]-x[i-c],w)<0){all=false;break;}
        if(all)return w;
        for(int k=2;k<=64 && k<=(x.length-1)/c;k*=2){
            long bound=cmp(w,Long.divideUnsigned(-1L,k-1))>0?-1L:w*(k-1);
            for(int i=k*c;i<x.length;++i)if(cmp(x[i]-x[i-k*c],bound)<=0)return 0;
        }
        return PhaseWindowCounter.count(x,w,c);
    }
    static long nofold(long[] x,long w,int c) {
        Union u=new Union(w);
        for(int i=0;i<x.length-c;i++) {
            long gap=x[i+c]-x[i];
            if(gap==0) return 0;
            if(cmp(gap,w)<0 && !u.add(x[i],w-gap)) return 0;
        }
        return u.finish();
    }
    static long low(int k) { return k==64?-1L:(1L<<k)-1; }
    static long word(long[] x,long w,int c) {
        if(cmp(w,64)>0) return nofold(x,w,c);
        long mask=low((int)w);
        for(int i=0;i<x.length-c;i++) {
            long gap=x[i+c]-x[i];
            if(cmp(gap,w)>=0) continue;
            if(gap==0) return 0;
            int end=(int)rem(x[i],w)+1, size=(int)(w-gap);
            long removed=size<=end ? low(size)<<(end-size) : low(end) | (low(size-end)<<((int)w-size+end));
            mask&=~removed;
            if(mask==0) return 0;
        }
        return Long.bitCount(mask);
    }
}
