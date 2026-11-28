import java.util.*;
import java.util.function.Function;

public class StrongTest {
    static final List<Function<long[], String>> METHODS = List.of(Strong::bitmap, Strong::counting, Strong::progression, Strong::gcdBitmap);
    static int total=0;
    static void verify(long[] a) {
        Long[] ordered=Arrays.stream(a).boxed().toArray(Long[]::new);
        Arrays.sort(ordered,Long::compareUnsigned);
        for(var f: METHODS){
            long[] copy=a.clone();
            f.apply(copy);
            for(int i=0;i<a.length;i++) if(copy[i]!=ordered[i]) throw new AssertionError(Arrays.toString(a));
            total++;
        }
    }
    static void enumerate(long[] a,int i,long[] alphabet){
        if(i==a.length){verify(a);return;}
        for(long v:alphabet){a[i]=v;enumerate(a,i+1,alphabet);}
    }
    public static void main(String[] args){
        long[] alphabet={0,1,2,Long.MIN_VALUE,Long.MIN_VALUE+1,-1};
        for(int n=0;n<=5;n++) enumerate(new long[n],0,alphabet);
        Random rng=new Random(1121);
        for(int rep=0;rep<2000;rep++){
            int n=rng.nextInt(100)+2; long[] a=new long[n];
            long step=1+rng.nextInt(200),lo=new long[]{0,-30000,Long.MIN_VALUE-200}[rep%3];
            for(int j=0;j<n;j++)a[j]=lo+step*(rep%2==0?j:rng.nextInt(n));
            for(int i=n-1;i>0;i--){int j=rng.nextInt(i+1);long t=a[i];a[i]=a[j];a[j]=t;}
            verify(a);
        }
        System.out.println(total+" full-output differential calls passed");
    }
}
