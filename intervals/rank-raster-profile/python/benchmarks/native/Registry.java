import java.util.*;
import research.algorithms.intervals.RankRasterProfile;
final class Registry {
  static final Map<String,Peak.Fn> methods=new HashMap<>(Peak.methods);
  static{methods.put("rank-max",RankRasterProfile::profile);
    put("rank-branch",9,0);put("rank-tile",0,1);put("rank-slide",0,2);
    put("hist-prefix",1,0);put("hist-tile",1,1);put("bank4",4,0);put("bank8",8,0);put("narrow-bank4",14,0);put("narrow-bank8",18,0);
    put("sorted-fill",2,0);put("sorted-block8",10,0);put("cursor-merge",3,0);put("run-hist",6,0);put("run-block8",7,0);put("rolling-hist",1,3);put("rolling-bank4",4,3);}
  static void put(String name,int fill,int fold){methods.put(name,(x,w)->Controls.model(x,w,fill,fold));}
}
