import java.io.*;import java.nio.*;import java.nio.file.*;import java.util.*;import research.algorithms.intervals.*;
final class PackageBench {
    interface Verified{boolean test();}
    static void measure(Verified f,String prefix,PrintWriter out){int calls=0,batch=1;long ns=0;while(true){long t=System.nanoTime();for(int i=0;i<batch;i++)if(!f.test())throw new AssertionError(prefix);ns+=Math.max(1,System.nanoTime()-t);calls+=batch;if(calls>=4096||ns>=250000)break;batch=(int)Math.min(4096-calls,((500000-ns)*calls+ns-1)/ns);}out.printf("%s,%d,%d%n",prefix,ns,calls);}
    static void run(Path schedule,Path output)throws Exception{try(var out=new PrintWriter(Files.newBufferedWriter(output))){out.println("algorithm,source,stage,id,n,w,c,worker,language,method,elapsed_ns,calls");
        for(String line:Files.readAllLines(schedule).stream().skip(1).toList()){String[] f=line.split(",");int n=Integer.parseInt(f[4]),c=Integer.parseInt(f[6]);long w=Long.parseUnsignedLong(f[5]);long[] x=new long[n];ByteBuffer.wrap(Files.readAllBytes(Path.of(f[7]))).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(x);String pre=String.join(",",Arrays.copyOf(f,7))+","+f[9]+",java,";
        for(String method:f[10].split("[|]")){if(f[0].equals("peak")){var tokens=f[8].split("[|:]");long[]ref=new long[tokens.length];for(int i=0;i<ref.length;i++)ref[i]=Long.parseUnsignedLong(tokens[i]);
        if(method.equals("package"))measure(()->Arrays.equals(PeakPairProfile.profile(x,w),ref),pre+method,out);else measure(()->Arrays.equals(Peak.hit(x,w,false),ref),pre+method,out);
        }else{long e=Long.parseUnsignedLong(f[8]);if(method.equals("package"))measure(()->CadenceFoldCounter.count(x,w,c)==e,pre+method,out);else measure(()->Cadence.count(x,w,c)==e,pre+method,out);}}}}}
    public static void main(String[] args)throws Exception{Path p=Files.createTempFile("parity","csv");try{for(int i=0;i<3;i++)run(Path.of(args[0]),p);run(Path.of(args[1]),Path.of(args[2]));}finally{Files.delete(p);}}
}
