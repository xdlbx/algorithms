import java.util.*;
import research.algorithms.intervals.RankRasterProfile;
final class FullRegistry {
  static final Map<String,Peak.Fn> methods=new HashMap<>(Peak.methods);
  static{methods.put("package-rank",RankRasterProfile::profile);methods.put("rank-max",RankRasterProfile::profile);
    put("rank-branch",9,0);put("rank-tile",0,1);put("rank-slide",0,2);
    put("hist-prefix",1,0);put("hist-tile",1,1);put("bank4",4,0);put("bank8",8,0);put("narrow-bank4",14,0);put("narrow-bank8",18,0);
    put("sorted-fill",2,0);put("sorted-block8",10,0);put("cursor-merge",3,0);put("run-hist",6,0);put("run-block8",7,0);put("rolling-hist",1,3);put("rolling-bank4",4,3);}
  static {
    methods.put("rank-compact",(x,w)->Tuned.model(x,w,16,1,true,0,false));
    methods.put("rank-repair16",(x,w)->Tuned.model(x,w,16,1,true,2,false));
    methods.put("rank-repair32",(x,w)->Tuned.model(x,w,32,1,true,2,false));
    methods.put("rank-block16",(x,w)->Tuned.model(x,w,16,1,true,1,false));
    methods.put("rank-stream8",(x,w)->Tuned.model(x,w,16,8,true,2,false));
    methods.put("rank-islands",(x,w)->Tuned.model(x,w,16,1,true,2,true));
    methods.put("rank-portable-islands",(x,w)->Tuned.model(x,w,16,1,true,1,true));
    methods.put("rank-portable-stream8",(x,w)->Tuned.model(x,w,16,8,true,1,false));
    methods.put("stream4-u16",(x,w)->Tuned.model(x,w,16,4,false,0,false));
    methods.put("stream4-u16-simd",(x,w)->Tuned.model(x,w,16,4,false,2,false));
    methods.put("stream4-u32",(x,w)->Tuned.model(x,w,32,4,false,0,false));
    methods.put("stream4-u32-simd",(x,w)->Tuned.model(x,w,32,4,false,2,false));
    methods.put("stream8-u16",(x,w)->Tuned.model(x,w,16,8,false,0,false));
    methods.put("stream8-u16-simd",(x,w)->Tuned.model(x,w,16,8,false,2,false));
    methods.put("stream8-u32",(x,w)->Tuned.model(x,w,32,8,false,0,false));
    methods.put("stream8-u32-simd",(x,w)->Tuned.model(x,w,32,8,false,2,false));
    methods.put("stream16-u16",(x,w)->Tuned.model(x,w,16,16,false,0,false));
    methods.put("stream16-u16-simd",(x,w)->Tuned.model(x,w,16,16,false,2,false));
    methods.put("stream16-u32",(x,w)->Tuned.model(x,w,32,16,false,0,false));
    methods.put("stream16-u32-simd",(x,w)->Tuned.model(x,w,32,16,false,2,false));
}
  static void put(String name,int fill,int fold){methods.put(name,(x,w)->Controls.model(x,w,fill,fold));}
}
