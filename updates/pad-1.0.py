#!/usr/bin/env python3
from pathlib import Path
import shutil, datetime, hashlib
root=Path.home()/"FoxOS"
backup=Path.home()/("FoxUI-backup-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
changes={
"shell/Main.qml":[
('  Item { Layout.fillWidth:true;Layout.preferredHeight:12;Rectangle{anchors.centerIn:parent;width:108;height:4;radius:2;color:w.muted} }',''),
('FoxOS Pad · FoxUI 3 Preview','FoxOS Pad 1.0 Update'),
('[["Восстановление","FoxBoot","foxboot"]','[["Обновление системы","Проверить обновления в терминале","foxupdate-check"],["Восстановление","FoxBoot","foxboot"]'),
('if(a==="normal"||a==="90")','if(a==="foxupdate-check")host.run("foot",["python3","/home/ubuntu/FoxOS/scripts/foxupdate","--check"]);else if(a==="normal"||a==="90")')],
"framework/pill.py":[
('Layer.set_layer(w,Layer.Layer.OVERLAY)','Layer.set_layer(w,Layer.Layer.TOP)'),
('window{background:#191729}button{background:#e6dcff;border:1px solid #7b5fbc;border-radius:6px;box-shadow:none;min-height:6px;min-width:135px;margin:14px;padding:0}','window{background:#17161c}button{background:#e6e1e9;border:0;border-radius:3px;box-shadow:none;min-height:4px;min-width:108px;margin:9px;padding:0}'),
('if swipe_up(dx,dy):','if swipe_up(dx,dy) or abs(dx)+abs(dy)<10:')],
"framework/status.py":[
('#strip{background:rgba(38,36,46,0.98);padding:0 10px;border-bottom:1px solid #454253}','#strip{background:#17161c;padding:0 14px;border:0}'),
('b.set_size_request(145,34)','b.set_size_request(76,34)'),
('clock.set_xalign(1)','clock.set_xalign(0)'),
('strip.pack_start(tasks,True,True,0)',''),
('strip.pack_end(gesture(clock,lambda:center()),False,False,0)','strip.pack_start(gesture(clock,lambda:center()),False,False,0)\nstrip.pack_start(tasks,True,True,0)'),
("clock.set_text(days[now.tm_wday]+' '+str(now.tm_mday)\n        +' '+months[now.tm_mon-1]+'  '+time.strftime('%H:%M'))","clock.set_text(time.strftime('%H:%M'))")]
}
data={}
for name,pairs in changes.items():
    p=root/name
    t=p.read_text()
    for old,new in pairs:
        if t.count(old)!=1: raise SystemExit("Unexpected source: "+name+"; no files changed")
        t=t.replace(old,new,1)
    if name.endswith(".py"): compile(t,name,"exec")
    data[name]=t
for name in data:
    dest=backup/name
    dest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(root/name,dest)
try:
    for name,t in data.items():
        p=root/name
        tmp=p.with_name(p.name+".new")
        tmp.write_text(t)
        tmp.chmod(p.stat().st_mode & 0o777)
        tmp.replace(p)
    (root/"foxui-version").write_text("1.0-update\n")
except Exception:
    for name in data: shutil.copy2(backup/name,root/name)
    raise
print("Installed. Backup:",backup)
