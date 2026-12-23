# Copyright 2026 KleeUI
# SPDX-License-Identifier: Apache-2.0

"""Compile the shipping math and gesture classes using deterministic JVM stand-ins."""

import argparse
import shutil
import subprocess as sp
import tempfile
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument(
    "--frameworks",
    type=Path,
    default=Path("frameworks/base"),
    help="frameworks/base checkout",
)
parser.add_argument(
    "--launcher",
    type=Path,
    default=Path("packages/apps/Launcher3"),
    help="Launcher3 checkout",
)
args = parser.parse_args()
ui = (
    args.frameworks
    / "packages/SystemUI/src/com/android/systemui/navigationbar/gestural"
)
home = args.launcher / "quickstep/src/com/android/quickstep/util"

fixture = {
    "android/os/Handler.java": """package android.os;
public class Handler {
 public long now, due; public Runnable pending;
 public void removeCallbacks(Runnable task){if(task==pending) pending=null;}
 public void postDelayed(Runnable task,long ms){assert pending==null;pending=task;due=now+ms;}
 public void tick(long ms){now+=ms;if (pending!=null&&due<=now){Runnable task=pending;pending=null;task.run();}}
}""",
    "android/view/MotionEvent.java": """package android.view;
public class MotionEvent {
 public static final int ACTION_DOWN=0,ACTION_UP=1,ACTION_MOVE=2,ACTION_CANCEL=3,TOOL_TYPE_FINGER=1;
 public int action,count=1,tool=1,display;public float x,y;
 public MotionEvent(int a,float x,float y){this.action=a;this.x=x;this.y=y;}
 public int getPointerCount(){return count;}
 public int getToolType(int index){return tool;}
 public int getDisplayId(){return display;}
 public float getX(){return x;}public float getY(){return y;}
 public int getActionMasked(){return action;}
 public static MotionEvent obtainNoHistory(MotionEvent m){return new MotionEvent(m.action,m.x,m.y);}
 public void recycle(){}
}""",
    "android/graphics/Matrix.java": """package android.graphics;
public class Matrix { public float sx,sy,tx,ty;
 public void reset(){sx=sy=1f;tx=ty=0;}
 public void setScale(float a,float b){sx=a;sy=b;tx=ty=0;}
 public void postTranslate(float x,float y){tx+=x;ty+=y;}
}""",
    "android/graphics/Rect.java": """package android.graphics;
public class Rect {public int l,t,r,b;
 public void set(int a,int y,int x,int z){l=a;t=y;r=x;b=z;}
 public void setEmpty(){set(0,0,0,0);}
}""",
    "android/graphics/RectF.java": """package android.graphics;
public class RectF { public float l,t,r,b;
 public RectF(float a,float y,float x,float z){l=a;t=y;r=x;b=z;}
 public boolean isEmpty(){return width()<=0||height()<=0;}
 public float width(){return r-l;}public float height(){return b-t;}
 public float centerX(){return (r+l)*.5f;}public float centerY(){return (b+t)*.5f;}
}""",
    "KleeFloatingWindows.java": """package com.android.systemui.navigationbar.gestural;
class KleeFloatingWindows {
 boolean available=true,hint=false,left;int times;
 boolean isAvailable(){return available;}
 void showArrow(boolean onLeft,int y){assert !hint;hint=true;left=onLeft;}
 void showHint(boolean onLeft,int y){hint=true;left=onLeft;}
 void hideHint(){hint=false;}
 void showShelf(boolean onLeft){assert onLeft==left;assert !hint;times++;}
}""",
    "Checks.java": """package com.android.systemui.navigationbar.gestural;
import android.view.MotionEvent;
import android.os.Handler;
import java.util.Random;
public class Checks implements KleeEdgeHold.Callback {
 Handler h = new Handler();
 KleeFloatingWindows w = new KleeFloatingWindows();
 KleeEdgeHold hold=new KleeEdgeHold(h,w,this,2.75f);
 boolean allowed=true,hasPanel,panel; int take,finish;
 public boolean beginPanelHint(int display) {
    assert !panel && display==0;panel=hasPanel;return panel;
 }
 public void finishPanelHint(int display) {
    assert panel && display==0;panel=false;finish++;
 }
 public boolean canOpen(){return allowed;}
 public void takeOver(MotionEvent m){assert m.getActionMasked()==2;take++;}
 void begin(boolean left,int tool) {
    MotionEvent d=new MotionEvent(0,left?3:1077,1000);
    d.tool=tool;
    assert !hold.intercept(d);
    hold.begin(d,left,1080);
 }
 boolean fire(int a,int x,int y){return hold.intercept(new MotionEvent(a,x,y));}
 void run(){
    begin(false,1);fire(2,650,1002);h.tick(359);assert take==0;assert !fire(1,650,1000);
    h.tick(1000);assert take==0&&w.times==0;
    begin(false,1);fire(2,903,1000);h.tick(600);assert take==0;hold.cancel();
    begin(false,1);fire(2,690,1500);h.tick(520);assert take==0;
    begin(false,1);fire(2,706,1000);h.tick(250);fire(2,621,1000);h.tick(300);assert take==0;
    h.tick(60);assert hold.isClaimed()&&take==1&&w.hint;assert fire(1,627,1000);assert w.times==1;
    begin(true,1);fire(2,350,1010);h.tick(363);assert hold.isClaimed()&&take==2;
    assert fire(2,41,1000);assert !hold.isClaimed()&&!w.hint;fire(1,36,1000);assert w.times==1;
    begin(true,1);fire(2,348,1007);h.tick(380);assert fire(1,348,1007);assert w.times==2&&w.left;
    begin(true,1);fire(2,342,1000);allowed=false;h.tick(500);assert take==3;allowed=true;
    begin(true,1);fire(2,387,1000);h.tick(96);fire(3,387,1000);h.tick(500);assert take==3;
    begin(true,1);fire(2,405,1000);MotionEvent multi=new MotionEvent(2,416,1000);multi.count=2;hold.intercept(multi);h.tick(500);assert take==3;
    begin(true,2);fire(2,350,1000);h.tick(500);assert take==3;
    w.available=false;begin(true,1);fire(2,350,1000);h.tick(500);assert take==3;
    w.available=true;begin(false,1);fire(2,675,1000);h.tick(390);assert take==4;assert fire(3,675,1000);
    assert !hold.isClaimed()&&!w.hint&&w.times==2;
    MotionEvent right=new MotionEvent(0,1075,950);
    hold.beginHome(right,false,1080);fire(2,920,956);assert w.hint;
    assert !fire(1,710,953);h.tick(520);assert !w.hint&&take==4&&w.times==2;
    hold.beginHome(right,false,1080);fire(2,1067,1010);fire(2,613,968);
    h.tick(450);assert !w.hint&&take==4;fire(1,613,955);
    hold.beginHome(right,false,1080);fire(2,705,954);assert w.hint;
    h.tick(399);assert hold.isClaimed()&&take==5;assert fire(1,704,950);
    assert !w.hint&&w.times==3&&!w.left;
    hold.beginHome(right,false,1080);fire(2,713,960);fire(2,1074,960);
    h.tick(390);assert !hold.isClaimed()&&!w.hint;fire(1,1074,956);assert w.times==3;
    hasPanel=true;w.left=false;
    begin(false,1);fire(2,705,1004);h.tick(362);
    assert panel&&hold.isClaimed()&&!w.hint;assert fire(1,704,1005);
    assert !panel&&!w.hint&&finish==1&&w.times==4;
    begin(true,1);fire(2,348,1000);h.tick(365);
    assert panel&&hold.isClaimed()&&!w.hint;assert fire(2,20,1007);
    assert !panel&&!w.hint&&finish==2&&w.times==4;
    begin(true,1);fire(2,348,1000);h.tick(370);assert panel;
    assert fire(3,347,1004);hold.cancel();
    assert !panel&&!w.hint&&finish==3&&w.times==4;
    begin(false,1);fire(2,649,1006);h.tick(362);assert panel;
    allowed=false;assert fire(1,649,1006);allowed=true;
    assert !panel&&!w.hint&&finish==4&&w.times==4;
    hold.beginHome(right,false,1080);fire(2,697,954);h.tick(385);
    assert !panel&&w.hint;assert fire(1,696,956);
    assert !w.hint&&finish==4&&w.times==5;
    System.out.println("22 gesture cases passed");
    int sweeps=0;
    Random rand=new Random(128);
    int n=0;
    for(float d:new float[]{1,1.5f,2.75f,3.5f,4f})for (int[] sz:new int[][]{{1080,2400},{2400,1080},{1440,3200},{720,1600},{1600,720},{1760,1760}}) {
        for(int side : new int[]{0, -1, 1}) {
        int sideInset=Math.round(d*39);
        int li=side<0 ? sideInset : 0, ri=side>0 ? sideInset : 0;
        KleeWindowGeometry g=new KleeWindowGeometry(sz[0],sz[1],Math.round(34*d),Math.round(24*d),d,li,ri);
        assert g.sameDisplay(new KleeWindowGeometry(sz[0],sz[1],Math.round(34*d),Math.round(24*d),d,ri,li))==(side==0);
        for(int w:new int[]{g.initialWidth,g.minWidth,g.maxWidth}){
          int middle=(g.screenWidth+li-ri-w)/2;
          assert g.dragScale(middle,w)==1f;
          float last=1f;
          for(int i=middle;i>=li-w/2-200;i--){
             int lx=g.dragX(i,w),rx=g.screenWidth+li-ri-w-lx;
             float factor=g.dragScale(lx,w);
             assert factor<=last+.00001f && factor>=.64999f && factor<=1f;
             assert Math.abs(factor-g.dragScale(rx,w))<.00001f;
             float grab=w*.4f;
             float marker=lx+(1-factor)*(grab-w*.5f)+w*.5f+(grab-w*.5f)*factor;
             assert Math.abs(marker-(lx+grab))<.001f;
             last=factor;
          }
          assert last<.66f || g.dp(18)+4>=w*.45f;
          sweeps++;
        }
        for(int k=0;k<5000;k++){
            int width=g.minWidth+rand.nextInt(g.maxWidth-g.minWidth+1);
            int x=g.fitX(rand.nextInt(6000)-2500,width),y=g.fitY(rand.nextInt(6000)-2500,width);
            assert x>=li+g.pad&&x+width<=g.screenWidth-ri-g.pad&&y>=g.top&&y+g.height(width)<=g.bottom;
            boolean left=rand.nextBoolean();
            int next=g.resizedWidth(width,x,y,(rand.nextFloat()-.5f)*4000,(rand.nextFloat()-.5f)*5000,left);
            int nx=left?x+width-next:x;
            assert next>=g.minWidth&&next<=g.maxWidth&&nx>=li+g.pad&&nx+next<=g.screenWidth-ri-g.pad&&y+g.height(next)<=g.bottom : "resize "+d+" "+width+" "+next;
            assert g.dockSide(g.screenWidth/2-width/2,width,0)==0;
            assert g.dockSide(-width*.5f+2,width,0)==-1;
            assert g.dockSide(g.screenWidth-width*.5f-2,width,0)==1;
            int hgt=g.dockHeight(),stride=hgt+g.dp(6),limit=g.bottom-hgt;
            int[] prev=new int[k%3];
            for(int j=0;j<prev.length;j++){
                int low=(j==0?g.top:prev[j-1]+stride);
                int high=limit-(prev.length-j-1)*stride;
                prev[j]=low+rand.nextInt(high-low+1);
            }
            int[] placed=prev.clone();
            int target=g.fitY(rand.nextInt(sz[1]+500)-250,g.minWidth);
            if(k%4!=0)target=rand.nextInt(sz[1]+500)-250;
            int chosen=g.placeHandle(target,placed);
            int[] all=java.util.Arrays.copyOf(placed,placed.length+1);
            all[placed.length]=chosen;
            java.util.Arrays.sort(all);
            assert all[0]>=g.top && all[placed.length]<=limit;
            for(int j=0;j<placed.length;j++)assert all[j+1]-all[j]>=stride;
            int nearest=Integer.MAX_VALUE;
            for(int j=0;j<=prev.length;j++){
                int a=(j==0?g.top:prev[j-1]+stride);
                int b=(j==prev.length?limit:prev[j]-stride);
                if(a<=b)nearest=Math.min(nearest,Math.abs(KleeWindowGeometry.fit(target,a,b)-target));
            }
            if(nearest!=Integer.MAX_VALUE){
                assert java.util.Arrays.equals(prev,placed) : "did not need to move a handle";
                assert Math.abs(chosen-target)==nearest : "missed closest gap";
            }
            n++;
        }
        }
    }
    System.out.println(sweeps+" symmetric edge sweeps passed");
    System.out.println(n+" geometry and dock placement cases passed");
 }
 public static void main(String[] args){new Checks().run();com.android.quickstep.util.MotionChecks.test();}
}""",
    "MotionChecks.java": """package com.android.quickstep.util;
import android.graphics.*;
import java.util.Random;
public class MotionChecks {
 public static void test(){
    Random random=new Random(2026);
    float prior=0;
    for(int i=0;i<=10000;i++){
      float p=i/10000f;
      float q=KleeHomeMotion.longSideProgress(p);
      assert q>=prior&&q>=p&&q<=1;prior=q;
      float alpha=KleeHomeMotion.windowAlpha(p),icon=KleeHomeMotion.iconAlpha(p);
      assert alpha+icon>=.999f && alpha<=1 && icon<=1;
      if (p<.82f)assert alpha==1;
      if (p>=.96f)assert alpha==0&&icon==1;
      RectF src=new RectF(10,20,1070,2370);
      float w=random.nextInt(920)+101,h=random.nextInt(1750)+101;
      RectF dest=new RectF(36,57,36+w,57+h);
      Rect crop=new Rect();Matrix m=new Matrix();
      float k=KleeHomeMotion.centerCrop(src,dest,m,crop);
      assert m.sx==m.sy&&m.sx==k&&k>0;
      assert Math.abs(crop.l*k+m.tx-dest.l)<.55f && Math.abs(crop.t*k+m.ty-dest.t)<.55f;
      assert Math.abs(crop.r*k+m.tx-dest.r)<.55f && Math.abs(crop.b*k+m.ty-dest.b)<.55f;
      assert crop.l>=src.l&&crop.r<=src.r&&crop.t>=src.t&&crop.b<=src.b;
    }
    System.out.println("10001 icon and center-crop cases passed");
 }
}""",
}
with tempfile.TemporaryDirectory(prefix="motion-") as d:
    d = Path(d)
    for name, v in fixture.items():
        p = d / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(v, encoding="utf8")
    for n in ["KleeWindowGeometry.java", "KleeHomeMotion.java", "KleeEdgeHold.java"]:
        shutil.copy2((home if n == "KleeHomeMotion.java" else ui) / n, d / n)
    sp.run(
        [
            "javac",
            "-encoding",
            "UTF-8",
            "-d",
            str(d),
            *[str(x) for x in d.rglob("*.java")],
        ],
        check=True,
    )
    sp.run(
        [
            "java",
            "-ea",
            "-cp",
            str(d),
            "com.android.systemui.navigationbar.gestural.Checks",
        ],
        check=True,
    )
