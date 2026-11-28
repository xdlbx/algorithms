import java.util.Arrays;
import java.util.Random;
public final class Verify{
    public static void main(String[] args){
        long calls=0;Random r=new Random(0x466f6c64);
        for(int k=0;k<=7;k++){
            for(int code=0;code<(1<<(k*2));code++){
                long[] x=new long[k];int t=code;for(int i=0;i<k;i++){x[i]=t%4;t/=4;}Arrays.sort(x);
                long base=code%3==0?-4:code%3==1?Long.MIN_VALUE:0;for(int i=0;i<k;i++)x[i]+=base;
                for(long w=1;w<=8;w++)for(int c=1;c<=4;c++){
                    long expected=PhaseBench.brute(x,w,c);for(var method:AnchorBench.METHODS.entrySet()){
                        if(method.getValue().run(x,w,c)!=expected)throw new AssertionError(method.getKey());calls++;
                    }
                }
            }
        }
        for(int rep=0;rep<30000;rep++){
            int n=r.nextInt(48), c=1+r.nextInt(9);long w=1+r.nextInt(170),z=(rep%2==1?-50001:0);long[] x=new long[n];
            for(int i=0;i<n;i++){z+=r.nextInt((int)(3*w+1));x[i]=z;}long expected=PhaseBench.brute(x,w,c);
            for(var method:AnchorBench.METHODS.entrySet()){if(method.getValue().run(x,w,c)!=expected)throw new AssertionError(method.getKey());calls++;}
            for(int i=0;i<n;i++)x[i]=r.nextLong();Arrays.sort(x);for(int i=0;i<n;i++)x[i]^=Long.MIN_VALUE;
            w=r.nextLong()|1;expected=PhaseBench.events(x,w,c);
            for(String m:new String[]{"cadence-fold","record-peak","paired-probe","no-fold-union","word-mask","phase-window","anchor-mask","anchor-scalar","anchor-difference"}){
                if(AnchorBench.METHODS.get(m).run(x,w,c)!=expected)throw new AssertionError(m);calls++;
            }
        }
        System.out.println(calls+" full-count comparisons passed (16 methods, plus arbitrary unsigned widths).");
    }
}
