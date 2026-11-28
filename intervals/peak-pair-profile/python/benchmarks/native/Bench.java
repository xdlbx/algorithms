import java.io.*;
import java.nio.*;
import java.nio.file.*;
import java.util.*;
final class Bench{
    static void run(Path manifest,Path target)throws Exception{
        try(var ou=new PrintWriter(Files.newBufferedWriter(target))){
            ou.println("language,family,stage,id,n,w,rep,method,order,elapsed_ns,calls,profile");
            var rows=Files.readAllLines(manifest);for(int row=1;row<rows.size();row++){
                String[] f=rows.get(row).split(",");int n=Integer.parseInt(f[3]),rep=Integer.parseInt(f[5]);long w=Long.parseUnsignedLong(f[4]);
                byte[] raw=Files.readAllBytes(Path.of(f[6]));if(raw.length!=8*n)throw new AssertionError("input length");long[] x=new long[n];ByteBuffer.wrap(raw).order(ByteOrder.LITTLE_ENDIAN).asLongBuffer().get(x);
                String[] pairs=f[7].split("[|]");long[] expected=new long[2*pairs.length];
                for(int i=0;i<pairs.length;i++){var p=pairs[i].split(":");expected[2*i]=Long.parseLong(p[0]);expected[2*i+1]=Long.parseUnsignedLong(p[1]);}
                int order=0;for(String name:f[8].split("[|]")){
                    Peak.Fn fn=Peak.methods.get(name);int calls=0,chunk=1;long elapsed=0;
                    while(true){
                        long old=System.nanoTime();for(int k=0;k<chunk;k++)if(!Arrays.equals(fn.apply(x,w),expected))throw new AssertionError(name+" "+f[0]);
                        elapsed+=Math.max(1,System.nanoTime()-old);calls+=chunk;
                        if(elapsed>=350000||calls>=4096||rep==0)break;
                        chunk=(int)Math.min(4096-calls,((600000-elapsed)*calls+elapsed-1)/elapsed);
                    }
                    ou.printf("Java,%s,%s,%s,%s,%s,%d,%s,%d,%d,%d,%s%n",f[0],f[1],f[2],f[3],f[4],rep,name,order++,elapsed,calls,f[7]);
                }
            }
        }
    }
    public static void main(String[]args)throws Exception{Path tmp=Files.createTempFile("peak-profile-warm-",".csv");try{for(int i=0;i<3;i++)run(Path.of(args[0]),tmp);run(Path.of(args[1]),Path.of(args[2]));}finally{Files.delete(tmp);}}
}
