import os,signal,time,subprocess as sp,json,threading,gi,html,re
from pathlib import Path
gi.require_version("Gtk","3.0")
gi.require_version("GtkLayerShell","0.1")
from gi.repository import Gtk,Gdk,Gio,GLib,Pango,GtkLayerShell as L
from gesture import swipe_down
run=Path(os.environ['XDG_RUNTIME_DIR'])
config=Path.home()/'.config/foxos'
config.mkdir(exist_ok=True,parents=True)
quiet=config/'quiet'
def spawn(*cmd):sp.Popen(cmd)
def window(name,layer,edge=None):
    w=Gtk.Window()
    L.init_for_window(w)
    L.set_layer(w,layer)
    L.set_namespace(w,name)
    L.set_keyboard_mode(w,L.KeyboardMode.NONE)
    L.set_anchor(w,L.Edge.TOP,True)
    if edge is not None:L.set_anchor(w,edge,True)
    w.set_visual(w.get_screen().get_rgba_visual())
    return w
def btn(text,fn):
    b=Gtk.Button(label=text)
    b.connect('clicked',lambda *_:fn())
    return b
def label(txt,sz=0):
    l=Gtk.Label(label=txt,xalign=0)
    l.set_ellipsize(Pango.EllipsizeMode.END)
    if sz:l.set_max_width_chars(sz)
    return l
style=Gtk.CssProvider()
style.load_from_data(b"""window {background:transparent}
#strip image{color:#f6f4fa;opacity:.96}#strip{background:rgba(20,21,28,.94);padding:0 18px;border-bottom:1px solid rgba(255,255,255,.06)}
label {font-family:sans-serif;font-size:13px;color:#f6f4fa;font-weight:500}
button{border:0;background:#2c303a;color:#f6f4fa;box-shadow:none;min-height:30px;padding:2px 12px;border-radius:14px}
button:active,#active{background:#6f5ae0;color:#ffffff}
#sheet{background:rgba(28,30,40,.97);border-radius:26px;padding:18px;border:1px solid rgba(255,255,255,.08)}
#sheet button{min-height:40px;background:#343846;border-radius:14px}
#sheet button label,#sheet image{color:#f5f1fa}
#sheet button:active{background:#5a6280}
#appmeta{font-size:12px;color:#cfc7ea;font-weight:600}
#headline{font-size:16px;font-weight:700}
#empty{padding:28px;color:#c6c1ce}
#note{background:#252833;border-radius:18px;padding:14px;border:1px solid rgba(255,255,255,.04)}
#title{font-size:22px;font-weight:700}#sub{font-weight:400;color:#c8c3d4}
""")
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),style,800)
bar=window('fox-status',L.Layer.TOP,L.Edge.LEFT)
L.set_anchor(bar,L.Edge.RIGHT,True)
L.auto_exclusive_zone_enable(bar)
strip=Gtk.Box(spacing=10)
strip.set_name('strip')
strip.set_size_request(-1,44)
bar.add(strip)
history=[]
seq=0
def gesture(child,fn):
    b=Gtk.EventBox()
    b.set_visible_window(False)
    b.set_above_child(True)
    b.add(child)
    b.set_size_request(118,42)
    b.add_events(Gdk.EventMask.TOUCH_MASK|Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
    start=[]
    def handle(_,ev):
        E=Gdk.EventType
        if ev.type in (E.BUTTON_PRESS,E.TOUCH_BEGIN):start[:]=ev.get_coords()[-2:]
        elif ev.type in (E.BUTTON_RELEASE,E.MOTION_NOTIFY,E.TOUCH_UPDATE,E.TOUCH_END):
            if start:
                x,y=ev.get_coords()[-2:]
                if swipe_down(x-start[0],y-start[1]):
                    start.clear()
                    fn()
            if ev.type in (E.BUTTON_RELEASE,E.TOUCH_END):start.clear()
        elif ev.type==E.TOUCH_CANCEL:start.clear()
        else:return False
        return True
    b.connect('event',handle)
    return b
clock=label('')
strip.pack_start(gesture(clock,lambda:center()),False,False,0)
tasks=Gtk.Box(spacing=6)
strip.pack_start(tasks,True,True,0)
battery=label('')
battery.set_xalign(1)
def control():
    sheet.hide()
    try:os.kill(int((run/'fox-control.pid').read_text()),signal.SIGUSR1)
    except (OSError,ValueError):pass
indicators=Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL,spacing=8)

def status_icon(name):
    img=Gtk.Image.new_from_icon_name(name,Gtk.IconSize.MENU)
    img.set_pixel_size(16)
    indicators.pack_start(img,False,False,0)
    return img

import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps'))
from devices import keyboards
layout_label=label('')
indicators.pack_start(layout_label,False,False,0)
bt_icon=status_icon("bluetooth-disabled-symbolic")
wifi_icon=status_icon("network-wireless-offline-symbolic")
bat_icon=status_icon("battery-good-symbolic")
indicators.pack_start(battery,False,False,0)
strip.pack_end(gesture(indicators,control),False,False,0)

def radios_worker():
    import subprocess
    try:
        connected=Path("/sys/class/net/wlan0/operstate").read_text().strip()=="up"
        GLib.idle_add(wifi_icon.set_from_icon_name,
            "network-wireless-signal-excellent-symbolic" if connected
            else "network-wireless-offline-symbolic",
            Gtk.IconSize.MENU)
    except OSError:
        pass
    try:
        result=subprocess.run(
            ["bluetoothctl","show"],
            capture_output=True,text=True,timeout=1)
        enabled="Powered: yes" in result.stdout
        GLib.idle_add(bt_icon.set_from_icon_name,
            "bluetooth-active-symbolic" if enabled
            else "bluetooth-disabled-symbolic",
            Gtk.IconSize.MENU)
    except (OSError,subprocess.TimeoutExpired):
        pass
    return True

def update_radios():
    threading.Thread(target=radios_worker,daemon=True).start()
    return True
update_radios()
GLib.timeout_add_seconds(8,update_radios)
def update():
    # Expose app names only, never notification bodies.
    names=list(dict.fromkeys(n['app'][:22] for n in history if n['app']))[:2]
    (run/'fox-notices').write_text(('Уведомления  ·  '+str(len(history))+'     '+', '.join(names)) if history else '')
    day=time.strftime('%d.%m')
    clock.set_text(time.strftime('%H:%M')+('  •  '+str(len(history)) if history else '   '+day))
    try:
        cap=Path('/sys/class/power_supply/battery/capacity').read_text().strip()
        charge=Path('/sys/class/power_supply/charger/online').read_text().strip()=='1'
        battery.set_text(cap+'%')
        level=max(0,min(100,round(int(cap)/10)*10))
        bat_icon.set_from_icon_name(
            f"battery-level-{level}"+("-charging" if charge else "")+"-symbolic",
            Gtk.IconSize.MENU)
    except OSError:battery.set_text('Управление')
    return True
def apps(node):
    if node.get('app_id') and node['app_id']!='foxshell':yield node
    for c in node.get('nodes',[])+node.get('floating_nodes',[]):yield from apps(c)
def redraw():
    for b in tasks.get_children():b.destroy()
    if not (config/'pc').exists():
        return False
    nodes=list(apps(json.loads(sp.check_output(['swaymsg','-rt','get_tree']))))
    tasks.add(btn("Пуск",lambda:spawn('swaymsg','workspace number 1')))
    focused=next((n for n in nodes if n.get('focused')),None)
    choices=Gtk.Box(spacing=5)
    scroll=Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.EXTERNAL,Gtk.PolicyType.NEVER)
    scroll.add(choices)
    tasks.pack_start(scroll,True,True,0)
    for n in nodes:
        b=btn('Браузер' if n['app_id']=='teos-browser' else n['app_id'].split('.')[-1][:15],lambda i=n['id']:spawn('foxdesk','focus',str(i)))
        if n.get('focused'):b.set_name('active')
        choices.add(b)
    if focused:
        i=str(focused['id'])
        tasks.add(btn('Свернуть',lambda:spawn('foxdesk','minimize',i)))
        tasks.add(btn('Размер',lambda:spawn('foxdesk','size',i)))
        tasks.add(btn('Закрыть',lambda:spawn('swaymsg','[con_id='+i+'] kill')))
    tasks.show_all()
    return False
def watch():
    with sp.Popen(['swaymsg','-mrt','subscribe','["window","workspace","tick"]'],stdout=sp.PIPE,text=True) as p:
        for line in p.stdout:
            if json.loads(line).get('change') not in ['title','urgent']:GLib.idle_add(redraw)
sheet=window('fox-notifications',L.Layer.OVERLAY,L.Edge.LEFT)
L.set_margin(sheet,L.Edge.LEFT,12)
toast=window('fox-banner',L.Layer.OVERLAY)
for win in (sheet,toast):L.set_margin(win,L.Edge.TOP,52)
def stack(name):
    b=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=8)
    b.set_name(name)
    return b
def notification(n):
    box=stack("note")
    box.set_size_request(min(360,max(240,bar.get_allocated_width()-80)),-1)
    row=Gtk.Box(spacing=5)
    meta=label(n['app']+'    '+n['time'],28)
    meta.set_name('appmeta')
    row.pack_start(meta,True,True,0)
    row.add(btn('Убрать',lambda:remove(n)))
    box.add(row)
    headline=label(n['title'],38)
    headline.set_name('headline')
    box.add(headline)
    if n['body']:
        msg=label(n['body'],42)
        msg.set_line_wrap(True);msg.set_lines(3);msg.set_name('sub')
        box.add(msg)
    if n['default']:box.add(btn('Открыть',lambda:activate(n)))
    return box
def clear(win):
    if win.get_child():win.get_child().destroy()
def dismissed(n,reason):
    if n.pop('live',False):
        bus.emit_signal(n['sender'],'/org/freedesktop/Notifications','org.freedesktop.Notifications','NotificationClosed',GLib.Variant('(uu)',(n['id'],reason)))
        n['default']=False
def activate(n):
    bus.emit_signal(n['sender'],'/org/freedesktop/Notifications','org.freedesktop.Notifications','ActionInvoked',GLib.Variant('(us)',(n['id'],'default')))
    remove(n);sheet.hide()
def remove(n):
    dismissed(n,2)
    if n in history:history.remove(n)
    if current==n['id']:toast.hide()
    update()
    if sheet.get_visible():center()
def reset():
    for n in history:dismissed(n,2)
    history.clear();toast.hide();center()
def toggle():
    if quiet.exists():quiet.unlink()
    else:quiet.touch();toast.hide()
    center()
def center():
    try:os.kill(int((run/"fox-control.pid").read_text()),signal.SIGHUP)
    except (OSError,ValueError):pass
    update();clear(sheet)
    box=stack('sheet')
    box.set_size_request(min(420,max(280,bar.get_allocated_width()-56)),-1)
    header=Gtk.Box()
    name=label('Уведомления')
    name.set_name('title')
    header.pack_start(name,True,True,0)
    header.add(btn('Готово',sheet.hide))
    box.add(header)
    tools=Gtk.Box(spacing=8)
    tools.add(btn('Включить баннеры' if quiet.exists() else 'Не беспокоить',toggle))
    tools.add(btn('Очистить',reset));box.add(tools)
    scroll=Gtk.ScrolledWindow()
    scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
    scroll.set_size_request(-1,min(415,max(100,bar.get_screen().get_height()-270)))
    items=stack('list')
    if not history:
        empty=stack('empty')
        img=Gtk.Image.new_from_icon_name('preferences-system-notifications-symbolic',Gtk.IconSize.DIALOG)
        img.set_pixel_size(40)
        empty.add(img)
        message=label('Новых уведомлений нет')
        message.set_xalign(.5)
        empty.add(message)
        items.add(empty)
    for n in history:items.add(notification(n))
    scroll.add(items);box.add(scroll);sheet.add(box);sheet.show_all()
current=0
def notify(sender,args):
    global seq,current
    app,repl,_,title,body,actions,hints,timeout=args
    seq+=1
    old=next((n for n in history if n['id']==repl and n['sender']==sender),None)
    if old:history.remove(old)
    current=repl if old else seq
    n=dict(id=current,app=app[:55],title=title[:150],body=html.unescape(re.sub('<[^>]*>','',body[:500])),time=time.strftime('%H:%M'),sender=sender,live=True,default='default' in actions[::2])
    history.insert(0,n)
    if len(history)>50:dismissed(history.pop(),1)
    update()
    if sheet.get_visible():center()
    if not (run/'fox-locked').exists() and not quiet.exists() and not sheet.get_visible() and sp.call(['pgrep','-x','foxlock-bin'],stdout=sp.DEVNULL)!=0:
        clear(toast);box=stack('sheet');box.add(notification(n));toast.add(box);toast.show_all()
        GLib.timeout_add(5500 if timeout<=0 else min(timeout,12000),lambda:toast.hide() if current==n['id'] else False)
    return current
xml='<node><interface name="org.freedesktop.Notifications">'
for name,inputs,outputs in [('GetCapabilities',[],['as']),('GetServerInformation',[],['s']*4),('Notify',['s','u','s','s','s','as','a{sv}','i'],['u']),('CloseNotification',['u'],[])]:
    xml+='<method name="'+name+'">'+''.join('<arg direction="'+d+'" type="'+t+'"/>' for d,types in [('in',inputs),('out',outputs)] for t in types)+'</method>'
xml+='</interface></node>'
def method(bus,sender,path,iface,name,params,reply):
    if name=='GetCapabilities':result=GLib.Variant('(as)',(['body','actions'],))
    elif name=='GetServerInformation':result=GLib.Variant('(ssss)',('FoxNotifications','FoxOS','1.0','1.2'))
    elif name=='Notify':result=GLib.Variant('(u)',(notify(sender,params.unpack()),))
    else:
        for n in history[:]:
            if n['id']==params.unpack()[0] and n['sender']==sender:
                dismissed(n,3);remove(n)
        result=None
    reply.return_value(result)
bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
interface=Gio.DBusNodeInfo.new_for_xml(xml).interfaces[0]
bus.register_object('/org/freedesktop/Notifications',interface,method,None,None)
Gio.bus_own_name_on_connection(bus,'org.freedesktop.Notifications',Gio.BusNameOwnerFlags.NONE,None,None)
bar.show_all();update();redraw()

def version_watch():
    root=Path(__file__).resolve().parents[1]
    try:
        cur=(root/'foxui-version').read_text().strip()
    except OSError:
        cur=''
    def tick():
        try:
            now=(root/'foxui-version').read_text().strip()
        except OSError:
            now=cur
        if now!=cur:
            # Apply session-level migrations from updated on-disk scripts, then restart this helper.
            try:
                subprocess.Popen([str(root/'scripts/foxdesk'),'migrate'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            except Exception:
                pass
            GLib.timeout_add(800,lambda:(os.execv(sys.argv[0],[sys.argv[0]]+sys.argv[1:]) or False))
            return False
        return True
    GLib.timeout_add_seconds(2,tick)
version_watch()
GLib.timeout_add_seconds(15,update)
# show keyboard indicator when physical keyboard present
kb_icon=status_icon('input-keyboard-symbolic')
kb_icon.set_visible(False)
def update_kb_icon():
    present=bool(keyboards())
    kb_icon.set_visible(present)
    return True
update_kb_icon(); GLib.timeout_add_seconds(3,update_kb_icon)

def update_layout(device=None):
    try:
        ids=keyboards()
        if device is None:
            inputs=json.loads(sp.check_output(['swaymsg','-rt','get_inputs'],timeout=2))
        else:inputs=[device]
        found=False
        for item in inputs:
            if item.get('type')!='keyboard' or (item.get('vendor'),item.get('product')) not in ids:continue
            found=True
            index=item.get('xkb_active_layout_index')
            if index in (0,1,2):
                GLib.idle_add(layout_label.set_text,('EN','RU','UA')[index])
                return
        if not found:GLib.idle_add(layout_label.set_text,'')
    except (OSError,ValueError,sp.SubprocessError):pass

def input_events():
    with sp.Popen(['swaymsg','-mrt','subscribe','["input"]'],stdout=sp.PIPE,text=True) as stream:
        update_layout()
        for line in stream.stdout:
            event=json.loads(line)
            if event.get('change')=='xkb_layout':update_layout(event.get('input'))
            elif event.get('change') in ('added','removed','xkb_keymap'):update_layout()

threading.Thread(target=input_events,daemon=True).start()
pidfile=Path(os.environ['XDG_RUNTIME_DIR'])/'fox-status.pid'
pidfile.write_text(str(os.getpid()))
import atexit
atexit.register(lambda: pidfile.unlink(missing_ok=True))
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,lambda:(Gtk.main_quit() or False))
threading.Thread(target=watch,daemon=True).start()
(run/"fox-status.pid").write_text(str(os.getpid()))
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGHUP,lambda:(sheet.hide(),toast.hide(),True)[2])
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGUSR1,lambda:(center(),True)[1])
Gtk.main()
