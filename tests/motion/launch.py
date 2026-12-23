# Copyright 2026 KleeUI
# SPDX-License-Identifier: Apache-2.0

"""Exercise the shipping launch selection, timeout and exact Files routing using narrow Java fakes."""

import argparse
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
args = parser.parse_args()
root = (
    args.frameworks
    / "packages/SystemUI/src/com/android/systemui/navigationbar/gestural"
)


def text(name):
    return (root / (name + ".java")).read_text(encoding="utf8")


def section(src, start, stop):
    if src.count(start) != 1 or src.count(stop) != 1:
        raise ValueError(f"Expected unique boundaries for {start!r} and {stop!r}")
    return src[src.index(start) : src.index(stop)]


host = text("KleeFloatingWindows")
task = text("KleeFloatingTask")
cases = (
    """import java.util.*;
public class CheckLaunch {
 static class android {static class app{static class WindowConfiguration{static int WINDOWING_MODE_MULTI_WINDOW=6;}}}
 static record ComponentName(String pkg,String cls) {
  String getPackageName(){return pkg;}
  String getClassName(){return cls;}
 }
 static class Drawable{}
 static class ApplicationInfo {
  boolean system=true,updated=false,enabled=true;
  int uid=10088;
  boolean isSystemApp(){return system;}
  boolean isUpdatedSystemApp(){return updated;}
 }
 static class ActivityInfo {
  boolean enabled=true,exported=true;
  int resizeMode=1;
  String permission;
  ApplicationInfo applicationInfo=new ApplicationInfo();
  ComponentName comp;
  ActivityInfo(ComponentName c){comp=c;}
  ComponentName getComponentName(){return comp;}
  static boolean isResizeableMode(int mode){return mode!=0;}
 }
 static class LauncherActivityInfo {
  ActivityInfo activity;
  LauncherActivityInfo(String pkg,String cls){activity=new ActivityInfo(new ComponentName(pkg,pkg+cls));}
  ActivityInfo getActivityInfo(){return activity;}
  ComponentName getComponentName(){return activity.comp;}
  String getLabel(){return "Files";}
  Drawable getBadgedIcon(int n){return null;}
 }
 static class PackageManager {
  static class NameNotFoundException extends Exception{}
  ActivityInfo files;
  int calls;
  ActivityInfo getActivityInfo(ComponentName target,int flags) throws NameNotFoundException{
   calls++;
   if(files==null)throw new NameNotFoundException();
   return files;
  }
 }
 static class Intent {
  static final String ACTION_MAIN="MAIN";
  ComponentName comp;
  boolean launcher;
  Intent(String action){assert action.equals(ACTION_MAIN);}
  static Intent makeMainActivity(ComponentName c){
   Intent i=new Intent(ACTION_MAIN);i.launcher=true;i.comp=c;return i;
  }
  Intent setComponent(ComponentName c){comp=c;return this;}
 }
 static class TextUtils {static boolean isEmpty(String s){return s==null||s.isEmpty();}}
 static class Toast {
  static final int LENGTH_SHORT=0; static int count;
  String label;
  boolean cancelled;
  static Toast makeText(Object o,String s,int t){Toast toast=new Toast();toast.label=s;return toast;}
  void show(){count++;}
  void cancel(){cancelled=true;}
 }
 static class ActivityManager {
  static class RunningTaskInfo {
   int taskId=123, userId=0, mode=6;
   ComponentName baseActivity;
   int getWindowingMode(){return mode;}
  }
 }
 static class Users {int getUserId(){return 0;}}
 static class TaskView {
  ActivityManager.RunningTaskInfo info;
  ActivityManager.RunningTaskInfo getTaskInfo(){return info;}
 }
 enum State {STARTING,OPEN,RELEASED}
 static class KleeFloatingTask {
  CheckLaunch host;
  State state=State.STARTING;
  TaskView task=new TaskView();
  App app;
  KleeFloatingTask(CheckLaunch h,App a){
   host=h;app=a;h.launching=this;
  }
  void dispose(boolean remove){state=State.RELEASED;}
  void onTaskCreated(int id,ComponentName name){
   assert id==123 && task.info!=null;
   state=State.OPEN;
   host.finishLaunch(this);
  }
"""
    + section(
        task, "    private void launchTimeout() {", "    void dispose(boolean remove) {"
    )
    + """
 }
 private KleeFloatingTask launching;
 private Toast feedback;
 private Object windowContext=new Object();
 private boolean allowed=true;
 Users users=new Users();
 boolean canDisplay(){return allowed;}
 String text(String zh,String en){return en;}
"""
    + section(host, "    private void clearFeedback() {", "    GradientDrawable round(")
    + section(host, "    static final class App {", "    private List<App> loadApps(")
    + """
 void run(){
  final String pkg="com.android.documentsui";
  ComponentName browser=new ComponentName(pkg,pkg+".files.FilesActivity");
  PackageManager pm=new PackageManager();
  ActivityInfo files=new ActivityInfo(browser);
  pm.files=files;
  LauncherActivityInfo l=new LauncherActivityInfo(pkg,".LauncherActivity");
  App good=new App(l,pm);
  assert good.resizable && good.component.equals(l.getComponentName());
  assert good.launchIntent().comp.equals(browser) && !good.launchIntent().launcher;
  assert new App(new LauncherActivityInfo(pkg,".files.LauncherActivity"),pm).launchIntent().comp.equals(browser);
  files.exported=false;assert !new App(l,pm).resizable;files.exported=true;
  files.enabled=false;assert !new App(l,pm).resizable;files.enabled=true;
  files.applicationInfo.uid++;assert !new App(l,pm).resizable;files.applicationInfo.uid--;
  files.permission="private";assert !new App(l,pm).resizable;files.permission=null;
  files.resizeMode=0;assert !new App(l,pm).resizable;files.resizeMode=1;
  files.applicationInfo.enabled=false;assert !new App(l,pm).resizable;files.applicationInfo.enabled=true;
  l.activity.applicationInfo.system=false;assert !new App(l,pm).resizable;
  l.activity.applicationInfo.updated=true;assert new App(l,pm).resizable;
  pm.files=null;assert !new App(l,pm).resizable;
  int count=pm.calls;
  for(LauncherActivityInfo other:new LauncherActivityInfo[]{
    new LauncherActivityInfo("com.example.documentsui",".LauncherActivity"),
    new LauncherActivityInfo(pkg,".picker.PickActivity"),
    new LauncherActivityInfo("org.kleeui.phone",".PhoneActivity")}){
   App a=new App(other,pm);assert a.resizable && a.launchIntent().launcher;
   assert other.getComponentName().equals(a.launchIntent().comp);
   other.activity.resizeMode=0;assert !new App(other,pm).resizable;
  }
  assert pm.calls==count;
  KleeFloatingTask old=new KleeFloatingTask(this,good);
  endSelection();
  KleeFloatingTask next=new KleeFloatingTask(this,good);
  old.launchTimeout();
  assert Toast.count==0 && old.state==State.RELEASED && launching==next;
  next.task.info=new ActivityManager.RunningTaskInfo();
  next.launchTimeout();
  assert next.state==State.OPEN && Toast.count==0 && launching==null;
  next.launchTimeout();
  launchFailed(old,"old",false);
  assert Toast.count==0;
  KleeFloatingTask missing=new KleeFloatingTask(this,good);
  missing.launchTimeout();
  assert Toast.count==1 && feedback.label.contains("Files") && feedback.label.contains("too long");
  Toast prior=feedback;endSelection();assert prior.cancelled&&feedback==null;
  KleeFloatingTask stale=new KleeFloatingTask(this,good);
  endSelection();
  stale.launchTimeout();assert Toast.count==1;
  KleeFloatingTask external=new KleeFloatingTask(this,good);
  external.task.info=new ActivityManager.RunningTaskInfo();external.task.info.mode=1;
  external.launchTimeout();assert external.state==State.RELEASED && Toast.count==2;
  KleeFloatingTask blocked=new KleeFloatingTask(this,good);allowed=false;
  blocked.launchTimeout();assert Toast.count==2;allowed=true;
  KleeFloatingTask changed=new KleeFloatingTask(this,good);
  changed.task.info=new ActivityManager.RunningTaskInfo();changed.task.info.userId=10;
  changed.launchTimeout();assert Toast.count==3 && changed.state==State.RELEASED;
  KleeFloatingTask failed=new KleeFloatingTask(this,good);
  launchFailed(failed,"Calendar",false);
  assert feedback.label.contains("Calendar") && !feedback.label.contains("too long");
  launchFailed(failed,"again",false);assert Toast.count==4;
  System.out.println("Files entry, same UID, resizability, task identity and delayed feedback checks passed");
 }
 public static void main(String[] args){new CheckLaunch().run();}
}"""
)
with tempfile.TemporaryDirectory(prefix="launch-") as tmp:
    file = Path(tmp) / "CheckLaunch.java"
    file.write_text(cases, encoding="utf8")
    sp.run(["javac", "-encoding", "UTF-8", str(file)], check=True)
    sp.run(["java", "-ea", "-cp", tmp, "CheckLaunch"], check=True)
