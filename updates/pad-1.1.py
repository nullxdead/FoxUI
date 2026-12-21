#!/usr/bin/env python3
from pathlib import Path
import shutil,datetime
root=Path.home()/"FoxOS"
backup=Path.home()/("FoxUI-1.1-backup-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
data={}
p="framework/keyboard.py"
t=(root/p).read_text()
t=t.replace('app in ("foot","fox-term") or (cmd.strip()=="show" and app!="foxshell")','app in ("foot","fox-term") or cmd.strip()=="show"')
t=t.replace("w.add(button('',lambda:draw(True),'input-keyboard','mini'))","w.hide()")
# ensure closed keyboard remains hidden even after show_all
t=t.replace("w.show_all()","w.show_all()\n    if not opened:\n        w.hide()\n        return")
compile(t,p,"exec")
data[p]=t
p="shell/Main.qml"
t=(root/p).read_text()
t=t.replace('model:["Домой","Все","Настройки","Недавние"]','model:["Приложения","Настройки","Недавние"]').replace('selected:w.page===index;onClicked:w.go(index)','selected:w.page===index+1;onClicked:w.go(index+1)')
t=t.replace('function go(p) { page=p; if(p===3)host.refresh() }','function go(p) { if(page!==p){page=p;transition.restart()} if(p===3)host.refresh() }\n NumberAnimation{id:transition;target:pages;property:"opacity";from:0.35;to:1;duration:220;easing.type:Easing.OutCubic}')
t=t.replace('StackLayout { Layout.fillWidth','StackLayout { id:pages; Layout.fillWidth')
t=t.replace('radius:29;color:hit.pressed','radius:29;scale:hit.pressed?0.88:1;Behavior on scale{NumberAnimation{duration:150;easing.type:Easing.OutCubic}} color:hit.pressed')
t=t.replace('["Системный монитор","Ресурсы устройства","fox-monitor"]','["Системный монитор","Ресурсы устройства","fox-monitor"],["Обновление системы","Проверить новую версию","foxupdate-check"]')
t=t.replace('if(a==="normal"||a==="90")','if(a==="foxupdate-check")host.run("foot",["python3","/home/ubuntu/FoxOS/scripts/foxupdate","--check"]);else if(a==="normal"||a==="90")')
data[p]=t
for name,t in data.items():
    dest=backup/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(root/name,dest)
try:
    for name,t in data.items():
        p=root/name;tmp=p.with_name(p.name+".new");tmp.write_text(t);tmp.chmod(p.stat().st_mode & 0o777);tmp.replace(p)
except Exception:
    for name in data:shutil.copy2(backup/name,root/name)
    raise
print("Patch installed. Backup:",backup)
