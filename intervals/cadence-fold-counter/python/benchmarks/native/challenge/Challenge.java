import research.algorithms.intervals.PhaseWindowCounter;
final class Challenge {
    static long progression(long[] x,long w,int c){
        if(x.length<=c)return w;
        long gap=x[c]-x[0];if(gap==0)return 0;
        int probe=(int)Math.min(x.length,(long)c+9);
        for(int i=c+1;i<probe;i++)if(x[i]-x[i-c]!=gap)return PhaseWindowCounter.count(x,w,c);
        long mismatch=0;for(int i=probe;i<x.length;i++)mismatch|=(x[i]-x[i-c])^gap;
        if(mismatch!=0)return PhaseWindowCounter.count(x,w,c);
        if(Long.compareUnsigned(gap,w)>=0)return w;
        long d=w-gap,maxEdges=Long.divideUnsigned(w-1,d);
        Cadence.Union holes=new Cadence.Union(w);
        for(int i=0;i<Math.min(c,x.length-c);i++){
            int edges=(x.length-1-i)/c;
            if(Long.compareUnsigned(edges,maxEdges)>0 || !holes.add(x[i],edges*d))return 0;
        }
        return holes.finish();
    }
    static long drawdown(long[] x,long w,int c){
        if(x.length<=c)return w;
        int limit=x.length-c;
        for(int r=0;r<Math.min(c,limit);r++){
            long debt=0;
            for(int i=r;i<limit;i+=c){
                long gap=x[i+c]-x[i];
                if(Long.compareUnsigned(gap,w)<=0){if(Long.compareUnsigned(gap,debt)<=0)return 0;debt+=w-gap;}
                else {long rise=gap-w;debt=Long.compareUnsigned(rise,debt)>=0?0:debt-rise;}
            }
        }
        return PhaseWindowCounter.count(x,w,c);
    }
}
