import java.util.*;
final class Verify{
    static long checks=0,cases=0;
    static void check(long[]x,long w,boolean small){
        long[] ref=small?Peak.direct(x,w):Peak.moves(x,w);long sum=0;for(int j=1;j<ref.length;j+=2)sum+=ref[j];if(sum!=w)throw new AssertionError();
        for(var entry:Peak.methods.entrySet()){if(!small && entry.getKey().equals("direct"))continue;long[] out=entry.getValue().apply(x,w);if(!Arrays.equals(out,ref))throw new AssertionError(entry.getKey()+" n="+x.length+" w="+Long.toUnsignedString(w));checks++;}cases++;
    }
    public static void main(String[]args){Random rng=new Random(0x7065616b31L);
        for(int n=0;n<=6;n++)for(int k=0;k<(1<<(2*n));k++){long[] x=new long[n];for(int i=0;i<n;i++)x[i]=(k>>>(2*i))&3;Arrays.sort(x);long off=k%2==1?-4:0;for(int i=0;i<n;i++)x[i]+=off;for(long w=1;w<=9;w++)check(x,w,true);}
        for(int rep=0;rep<10000;rep++){int n=rng.nextInt(65),w=1+rng.nextInt(128);long[] x=new long[n];for(int i=0;i<n;i++)x[i]=rng.nextInt(3000);Arrays.sort(x);long off=rep%3==0?-3001:rep%3==1?Long.MIN_VALUE-2000:0;for(int i=0;i<n;i++)x[i]+=off;check(x,w,true);
            for(int i=0;i<n;i++)x[i]=rng.nextLong();Arrays.sort(x);for(int i=0;i<n;i++)x[i]^=Long.MIN_VALUE;check(x,rep%3==0?-1:rng.nextLong()|1,false);}
        System.out.printf("%d input/width cases; %d full-profile comparisons including high words.%n",cases,checks);
    }
}
