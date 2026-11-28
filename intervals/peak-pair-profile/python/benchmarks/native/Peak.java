import java.util.*;
final class Peak {
    // Canonical sparse pairs are stored as [level0,count0,level1,count1,...].
    record G(int a,int b,long base){int size(){return b-a;}}
    record P(G l,G r){int size(){return l.size()+r.size();}}
    static final G NIL=new G(0,0,0);
    static int cmp(long x,long y){return Long.compareUnsigned(x,y);}
    static long sat(long a,long b){return cmp(a,-1L-b)>0?-1L:a+b;}
    static int bound(long[]x,long v, boolean hi){int a=0,b=x.length;while(a<b){int m=(a+b)>>>1;int z=cmp(x[m],v);if(z<0 || hi&&z==0)a=m+1;else b=m;}return a;}
    static G group(long[]x,long b,long w){return new G(bound(x,b,false),bound(x,sat(b,w-1),true),b);}
    static long base(long x,long w){return x-Long.remainderUnsigned(x,w);}
    static long[] compact(long[] h){int n=0;for(long v:h)if(v!=0)++n;long[] a=new long[n*2];int j=0;for(int i=0;i<h.length;i++)if(h[i]!=0){a[j++]=i;a[j++]=h[i];}return a;}
    static ArrayList<G> align(long[]x,long w,int lo,int hi){
        var out=new ArrayList<G>();out.add(NIL);long prev=0;
        for(int i=lo;i<hi;){long b=base(x[i],w),end=sat(b,w-1);if(i>lo && b-prev!=w)out.add(NIL);int j=i+1;while(j<hi && cmp(x[j],end)<=0)++j;out.add(new G(i,j,b));prev=b;i=j;}
        out.add(NIL);return out;
    }
    static void append(ArrayList<P> pairs,ArrayList<G> gs,int floor){for(int i=1;i<gs.size();i++){P p=new P(gs.get(i-1),gs.get(i));if(p.size()>floor)pairs.add(p);}}
    interface Change{void set(long pos,int h);}
    static void steps(long[]x,long w,P p,int floor,Change change){
        G l=p.l,r=p.r;int i=l.a,j=r.a,h=l.size(),old=Math.max(floor,h);change.set(0,old);
        while(i<l.b || j<r.b){
            long a=i==l.b?w:x[i]-l.base,b=j==r.b?w:x[j]-r.base,e=cmp(a,b)<0?a:b;
            if(e==w-1)break;
            if(a==e)do{--h;++i;}while(i<l.b && x[i]-l.base==e);
            if(b==e)do{++h;++j;}while(j<r.b && x[j]-r.base==e);
            int now=Math.max(floor,h);if(now!=old){change.set(e+1,now);old=now;}
        }
    }
    static final class Events {
        long[] pos=new long[8];int[] id=new int[8],val=new int[8];int used=0;
        void add(long p,int i,int h){if(used==pos.length){pos=Arrays.copyOf(pos,used*2);id=Arrays.copyOf(id,used*2);val=Arrays.copyOf(val,used*2);}pos[used]=p;id[used]=i;val[used++]=h;}
        long[] order(long w){
            long[] a=new long[used];
            if(cmp(w,Integer.MAX_VALUE)<=0){for(int i=0;i<a.length;i++)a[i]=pos[i]<<32 | (i&0xffffffffL);Arrays.sort(a);return a;}
            Integer[] idx=new Integer[used];for(int i=0;i<used;i++)idx[i]=i;
            Arrays.sort(idx,(l,r)->cmp(pos[l],pos[r]));for(int i=0;i<used;i++)a[i]=idx[i];return a;
        }
    }
    static long[] kernel(long[]x,long w,ArrayList<P> pairs,int floor){
        if(pairs.isEmpty())return new long[]{floor,w};
        int bound=floor;for(P p:pairs)bound=Math.max(bound,p.size());long[] hist=new long[bound+1];
        if(cmp(w,2048)<=0 && (w<=64 || pairs.size()*w<=8*(x.length+w))){
            int[] phases=new int[(int)w];Arrays.fill(phases,floor);
            final class Paint implements Change{
                int prev,height;
                public void set(long next,int h){if(height>floor)for(int i=prev;i<(int)next;i++)phases[i]=Math.max(phases[i],height);prev=(int)next;height=h;}
            }
            Paint paint=new Paint();for(P p:pairs){paint.prev=0;paint.height=floor;steps(x,w,p,floor,paint);paint.set(w,floor);}
            for(int h:phases)hist[h]++;return compact(hist);
        }
        Events ev=new Events();int[] levels=new int[pairs.size()],freq=new int[bound+1];int top=floor;
        for(int j=0;j<levels.length;j++){final int id=j;steps(x,w,pairs.get(j),floor,(p,h)->{if(p==0)levels[id]=h;else ev.add(p,id,h);});freq[levels[j]]++;top=Math.max(top,levels[j]);}
        long[] order=ev.order(w);long prev=0;
        for(int i=0;i<order.length;){long p=ev.pos[(int)order[i]];hist[top]+=p-prev;
            do{int k=(int)order[i++],idx=ev.id[k],h=ev.val[k];freq[levels[idx]]--;freq[h]++;levels[idx]=h;top=Math.max(top,h);}while(i<order.length && ev.pos[(int)order[i]]==p);
            while(top>floor && freq[top]==0)--top;prev=p;
        }
        hist[top]+=w-prev;return compact(hist);
    }
    static long[] aligned(long[]x,long w,boolean prune){
        if(x.length==0)return new long[]{0,w};
        var gs=align(x,w,0,x.length);int best=0;if(prune)for(G g:gs)best=Math.max(best,g.size());
        int floor=(best>>>1)+(best&1);var pairs=new ArrayList<P>();append(pairs,gs,floor);return kernel(x,w,pairs,floor);
    }
    static int floor(long[]x,long w){
        int L=1,m=Math.min(33,x.length);
        for(int j=0;j<m;j++){int i=(int)((long)j*(x.length-1)/Math.max(1,m-1));long v=x[i],b=base(v,w);int ln=group(x,b,w).size();
            int a=bound(x,v,false),h=bound(x,v,true);L=Math.max(L,Math.max((ln>>>1)+(ln&1),h-a));ln=bound(x,sat(v,w-1),true)-a;L=Math.max(L,(ln>>>1)+(ln&1));}
        return L;
    }
    static long[] hit(long[]x,long w,boolean window){
        if(x.length==0)return new long[]{0,w};
        int L=floor(x,w);var pairs=new ArrayList<P>();long last=0,end=0;boolean seen=false;
        for(long k=window?0:L;k<(window?x.length-L:x.length);k+=window?1:(long)L+1){
            int i=(int)k;if(window && cmp(x[i+L]-x[i],w)>=0)continue;
            if(seen && cmp(x[i],end)<=0)continue;
            long b=base(x[i],w);G curr=group(x,b,w);
            if(!seen || b-last!=w){P p=new P(cmp(b,w)>=0?group(x,b-w,w):NIL,curr);if(p.size()>L)pairs.add(p);}
            P p=new P(curr,cmp(b,-1L-w)<=0?group(x,b+w,w):NIL);if(p.size()>L)pairs.add(p);
            last=b;end=sat(b,w-1);seen=true;
        }return kernel(x,w,pairs,L);
    }
    static long[] components(long[]x,long w){
        if(x.length==0)return new long[]{0,w};
        int l=0,k=0;for(int i=0;i<x.length;i++){while(cmp(x[i]-x[l],w)>=0)l++;k=Math.max(k,i-l+1);}
        int L=(k>>>1)+(k&1);if(k==L)return new long[]{k,w};var pairs=new ArrayList<P>();
        for(int i=0;i<x.length;){int j=i+1;while(j<x.length && cmp(x[j]-x[j-1],w)<0)++j;if(j-i>L)append(pairs,align(x,w,i,j),L);i=j;}return kernel(x,w,pairs,L);
    }
    static long[] moves(long[]x,long w){
        if(x.length==0)return new long[]{0,w};
        var gs=align(x,w,0,x.length);int[] lev=new int[gs.size()],freq=new int[x.length+1];long[] hist=new long[x.length+1];int top=0;
        boolean dense=cmp(w,65536)<=0 && w<=4L*x.length;
        int[] heads=dense?new int[(int)w]:null,next=dense?new int[x.length]:null,from=dense?new int[x.length]:null;
        if(dense)Arrays.fill(heads,-1);Events ev=new Events();int sz=0;
        for(int i=0;i<gs.size();i++){var g=gs.get(i);lev[i]=g.size();freq[g.size()]++;top=Math.max(top,g.size());
            for(int k=g.a;k<g.b;k++){long p=x[k]-g.base+1;if(p==w)continue;if(dense){next[sz]=heads[(int)p];from[sz]=i;heads[(int)p]=sz++;}else ev.add(p,i,0);}}
        long old=0;
        if(dense){for(int p=1;p<(int)w;p++)if(heads[p]>=0){hist[top]+=p-old;for(int j=heads[p];j>=0;j=next[j]){int b=from[j];freq[lev[b]]--;freq[--lev[b]]++;freq[lev[b-1]]--;freq[++lev[b-1]]++;top=Math.max(top,lev[b-1]);}
                    while(freq[top]==0)--top;old=p;}}
        else{long[] order=ev.order(w);for(int i=0;i<order.length;){long p=ev.pos[(int)order[i]];hist[top]+=p-old;
            do{int b=ev.id[(int)order[i++]];freq[lev[b]]--;freq[--lev[b]]++;freq[lev[b-1]]--;freq[++lev[b-1]]++;top=Math.max(top,lev[b-1]);}while(i<order.length && ev.pos[(int)order[i]]==p);
            while(freq[top]==0)--top;old=p;}}
        hist[top]+=w-old;return compact(hist);
    }
    static long[] direct(long[]x,long w){
        long[] h=new long[x.length+1];for(long p=0;cmp(p,w)<0;p++){int run=0,peak=0;long prev=0;for(long z:x){long b=cmp(z,p)<0?-1:Long.divideUnsigned(z-p,w);run=(run!=0 && b==prev)?run+1:1;peak=Math.max(peak,run);prev=b;}h[peak]++;}return compact(h);
    }
    static long[] matrix(long[]x,long w){
        if(x.length==0)return new long[]{0,w};if(cmp(w,4096)>0)return moves(x,w);
        var gs=align(x,w,0,x.length);if(gs.size()*w>4000000)return moves(x,w);
        int width=(int)w;int[] curr=new int[width],last=new int[width],peak=new int[width];int sz=0;
        for(G g:gs){Arrays.fill(curr,0);for(int j=g.a;j<g.b;j++){int v=(int)(x[j]-g.base+1);if(v<width)curr[v]++;}
            int run=0;for(int i=0;i<width;i++){run+=curr[i];curr[i]=run;peak[i]=Math.max(peak[i],sz-last[i]+run);}sz=g.size();var t=curr;curr=last;last=t;}
        int mx=0;for(int v:peak)mx=Math.max(mx,v);long[] h=new long[mx+1];for(int v:peak)h[v]++;return compact(h);
    }
    static long[] compactCluster(long[]x,int l,int r,long w){
        int n=r-l;long[] h=new long[n+1];h[n]=w-(x[r-1]-x[l]);
        for(int j=1;j<n;j++)h[Math.max(j,n-j)]+=x[l+j]-x[l+j-1];return compact(h);
    }
    static long[] certificates(long[]x,long w){
        int n=x.length;if(n<=1 || x[0]==x[n-1])return new long[]{n,w};
        if(cmp(x[n-1]-x[0],w)<0)return compactCluster(x,0,n,w);
        int best=0,second=0,first=0,last=0;
        for(int i=0;i<n;){int j=i+1;while(j<n && cmp(x[j]-x[j-1],w)<0)j++;
            if(j-i>best){second=best;best=j-i;first=i;last=j;}else second=Math.max(second,j-i);i=j;}
        if(best==1)return new long[]{1,w};
        if(second<=(best>>>1)+(best&1) && cmp(x[last-1]-x[first],w)<0)return compactCluster(x,first,last,w);
        return hit(x,w,true);
    }
    interface Fn{long[] apply(long[]x,long w);}
    static final Map<String,Fn> methods=Map.of("certified-profile",Peak::certificates,"sliding-envelope",Envelope::profile,"rank-hit",(x,w)->hit(x,w,false),"aligned-prune",(x,w)->aligned(x,w,true),"unpruned",(x,w)->aligned(x,w,false),"event-sweep",Peak::moves,"direct",Peak::direct,"component-prune",Peak::components,"threshold-windows",(x,w)->hit(x,w,true),"static-hist",Peak::matrix);
}
