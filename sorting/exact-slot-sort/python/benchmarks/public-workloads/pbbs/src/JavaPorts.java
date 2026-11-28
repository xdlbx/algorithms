import java.nio.*;
import java.nio.file.*;
import java.util.*;
import research.algorithms.sorting.*;
class JavaPorts {
    interface Sorter {String sort(long[] values);}
    record Method(String name,Sorter fn) {}
    static long[] read(String file,int n) throws Exception {
        var buffer=ByteBuffer.wrap(Files.readAllBytes(Path.of(file))).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer();
        if(buffer.remaining()!=n)throw new IllegalStateException("length");
        var result=new long[n]; buffer.get(result);return result;
    }
    public static void main(String[] args) throws Exception {
        int n=Integer.parseInt(args[3]),reps=Integer.parseInt(args[4]);
        long[] source=read(args[0],n),oracle=read(args[1],n);
        var methods=new ArrayList<>(List.of(
            new Method("exact-slot-sort",ExactSlotSort::sort),new Method("one-spill-sort",OneSpillSort::sort),
            new Method("twin-bucket-sort",TwinBucketSort::sort),new Method("any-spacing-pair-sort",AnySpacingPairSort::sort),
            new Method("mean-width-pair-sort",MeanWidthPairSort::sort),
            new Method("arrays-sort",a->{Arrays.sort(a);return "builtin";}),
            new Method("bounded-counting",a->{int[] count=new int[n];for(long v:a)++count[Math.toIntExact(v)];int j=0;for(int i=0;i<n;++i)for(int k=count[i];k>0;--k)a[j++]=i;return "known-range";})));
        var rng=new Random(20261128);
        for(int r=0;r<=reps;++r) {
            Collections.shuffle(methods,rng);
            for(int i=0;i<methods.size();++i) {
                var m=methods.get(i);var data=source.clone();
                long start=System.nanoTime();String route=m.fn().sort(data);long elapsed=System.nanoTime()-start;
                if(!Arrays.equals(data,oracle))throw new IllegalStateException(m.name());
                System.out.printf("java,%s,%d,%d,%d,%s,%s,%d,yes%n",args[2],n,r,i,m.name(),route,elapsed);
            }
        }
    }
}
