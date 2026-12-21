import json,gi,subprocess as sp,os,time,threading
from pathlib import Path
gi.require_version('Gtk','3.0')
gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk,Gdk,GLib,Pango,GtkLayerShell as L
css=Gtk.CssProvider()
css.load_from_data(b"""window{background:transparent}
#panel{background:rgba(28,30,40,.96);border:1px solid rgba(255,255,255,.08);border-radius:28px;padding:18px}
label,image{color:#f4f2f8;font-size:14px;font-weight:500}
#title{font-size:22px;font-weight:700} #status{color:#c9c2d8;font-size:12px}
button{background:#2e3240;color:#f4f2f8;border:0;border-radius:16px;box-shadow:none;min-height:42px;padding:4px 12px}
button label,button image{color:#f4f2f8} button:active{background:#4f5872}
button.destructive-action{background:#b54a63;color:white}
#active{background:#7a68e6;color:#ffffff} #active label,#active image{color:#ffffff}
#pod{background:#252833;border-radius:20px;padding:12px;border:1px solid rgba(255,255,255,.04)}
#musicbox button{background:#343846;padding:0;border:0;min-width:40px;min-height:40px;border-radius:12px}
#musicbox button:active{background:#6f5ae0}
scale{padding:8px 6px} scale trough,scale highlight{min-height:8px;border-radius:8px;border:0;background:#464b5a}
scale highlight{background:#8a7af0} scale slider{background:#f5f3ff;border:0;border-radius:12px;min-height:20px;min-width:20px;margin:-6px;box-shadow:none}
#ear{min-height:4px;padding:0;border-radius:4px;margin:0;background:#cfc7e8}
#radio{min-height:54px} #radio label{font-weight:600}
""")
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,800)
def window(name,margin):
    w=Gtk.Window()
    L.init_for_window(w)
    L.set_namespace(w,name)
    L.set_layer(w,L.Layer.OVERLAY)
    L.set_keyboard_mode(w,L.KeyboardMode.NONE)
    for e in (L.Edge.RIGHT,L.Edge.TOP):L.set_anchor(w,e,True)
    L.set_margin(w,L.Edge.TOP,margin)
    L.set_margin(w,L.Edge.RIGHT,14)
    w.set_visual(w.get_screen().get_rgba_visual())
    return w
panel=window('fox-control',46)
ear=window('fox-control-handle',0)
target=Gtk.EventBox()
target.set_visible_window(False)
target.set_size_request(90,44)
line=Gtk.Box()
line.set_name('ear')
line.set_size_request(44,4)
line.set_halign(Gtk.Align.CENTER)
line.set_valign(Gtk.Align.END)
target.add(line)
ear.add(target)
deck=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=11)
deck.set_name('panel')
deck.set_size_request(420,-1)
panel.add(deck)
def row():
    r=Gtk.Box(spacing=9)
    deck.pack_start(r,False,False,0)
    return r
def label(r,text):
    l=Gtk.Label(label=text,xalign=0)
    r.pack_start(l,True,True,0)
    return l
def button(r,text,callback):
    b=Gtk.Button(label=text)
    icons={"Блокировка":"system-lock-screen","Выключить":"system-shutdown","Перезагрузить":"system-reboot","Питание":"system-shutdown","Сменить режим":"computer","Без звука":"audio-volume-muted","Снимок экрана":"camera-photo","Подключения":"network-wireless","Процессы":"utilities-system-monitor"}
    if text in icons:
        b.set_image(Gtk.Image.new_from_icon_name(icons[text]+"-symbolic",Gtk.IconSize.LARGE_TOOLBAR))
        b.set_always_show_image(True)
    b.connect('clicked',lambda _:callback())
    r.pack_start(b,True,True,0)
    return b
top=row()
title=label(top,"Управление")
title.set_name("title")
button(top,'Готово',panel.hide)
status=label(top,'')
top.reorder_child(status,1)
status.set_ellipsize(Pango.EllipsizeMode.END)
status.set_max_width_chars(18)
status.set_name('status')
bright=Path('/sys/class/backlight/tb330fu_bl')
def getvol():
    try:
        v=sp.check_output(['wpctl','get-volume','@DEFAULT_AUDIO_SINK@'],timeout=.6,text=True)
        return round(100*float(v.split()[1])),'MUTED' in v
    except Exception:return None,False
sync=False
pending=0
def setvol(v):
    global pending
    pending=0
    sp.Popen(['wpctl','set-volume','@DEFAULT_AUDIO_SINK@',str(v)+'%'])
    return False
def adjust(bar,l,kind):
    global pending
    if sync:return
    v=round(bar.get_value())
    l.set_text(kind+'   '+str(v)+'%')
    if kind=='Громкость':
        if pending:GLib.source_remove(pending)
        pending=GLib.timeout_add(45,setvol,v)
    else:
        try:(bright/'brightness').write_text(str(round(v*int((bright/'max_brightness').read_text())/100)))
        except OSError:status.set_text('Нет доступа к подсветке')
def slider(kind,low):
    group=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=4)
    group.set_name('pod');deck.add(group)
    l=label(group,kind)
    line=Gtk.Box(spacing=9);group.add(line)
    icons=['audio-volume-low','audio-volume-high'] if kind=='Громкость' else ['display-brightness','weather-clear']
    line.add(Gtk.Image.new_from_icon_name(icons[0]+'-symbolic',Gtk.IconSize.LARGE_TOOLBAR))
    bar=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,low,100,1)
    bar.set_draw_value(False)
    bar.connect('value-changed',adjust,l,kind)
    line.pack_start(bar,True,True,0)
    line.add(Gtk.Image.new_from_icon_name(icons[1]+'-symbolic',Gtk.IconSize.LARGE_TOOLBAR))
    return l,bar
quick=row()
quick.set_homogeneous(True)
links=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=9)
quick.add(links)
wifi=button(links,'Wi-Fi',lambda:launch('foxlaunch','fox-network'))
bt=button(links,'Bluetooth',lambda:radio())
def glyph(b,name):
    b.set_image(Gtk.Image.new_from_icon_name(name+'-symbolic',Gtk.IconSize.LARGE_TOOLBAR))
    b.set_always_show_image(True)
glyph(wifi,'network-wireless');glyph(bt,'bluetooth')
for tile in (wifi,bt):
    tile.set_size_request(-1,56)
player=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
player.set_name('pod');quick.add(player)
player.add(Gtk.Image.new_from_icon_name('audio-x-generic-symbolic',Gtk.IconSize.LARGE_TOOLBAR))
track=Gtk.Label(label='Музыка')
track.set_max_width_chars(15);track.set_ellipsize(Pango.EllipsizeMode.END);player.add(track)
transport=Gtk.Box(spacing=4);transport.set_name('musicbox');player.add(transport)
def music(action):
    tree=json.loads(sp.check_output(['swaymsg','-rt','get_tree']))
    def find(n):
        if n.get('app_id')=='fox-music':return n['pid']
        return next((v for c in n['nodes']+n['floating_nodes'] if (v:=find(c))),None)
    pid=find(tree)
    if pid:os.kill(pid,action)
    else:launch('foxlaunch','fox-music')
import signal
for fn,icon in [(signal.SIGHUP,'skip-backward'),(signal.SIGUSR1,'playback-start'),(signal.SIGUSR2,'skip-forward')]:
    glyph(button(transport,'',lambda f=fn:music(f)),'media-'+icon)
def radio():
    bt.set_sensitive(False)
    def task():
        try:
            r=sp.run(['bluetoothctl','power','off' if radio.enabled else 'on'],timeout=5,capture_output=True)
            if r.returncode:GLib.idle_add(status.set_text,'Ошибка Bluetooth')
        finally:GLib.idle_add(refresh_links)
    threading.Thread(target=task,daemon=True).start()
radio.enabled=False
def refresh_links():
    def task():
        def get(*args):
            try:return sp.check_output(args,timeout=3,text=True,stderr=sp.DEVNULL).strip()
            except Exception:return ''
        net=get('nmcli','-g','GENERAL.CONNECTION','device','show','wlan0')
        powered=get('bluetoothctl','show')
        def apply():
            wifi.set_label('Wi-Fi  '+net[:10] if net and net!='--' else 'Wi-Fi')
            wifi.set_name('active' if net and net!='--' else '')
            radio.enabled='Powered: yes' in powered
            bt.set_sensitive(bool(powered));bt.set_name('active' if radio.enabled else '')
            bt.set_label('Bluetooth  '+('Вкл.' if radio.enabled else 'Выкл.' if powered else '—'))
        GLib.idle_add(apply)
    threading.Thread(target=task,daemon=True).start()
buttons=row()
def toggle_quiet():
    if quiet.exists():quiet.unlink()
    else:quiet.touch()
    focus.set_name('active' if quiet.exists() else '')
quiet=Path.home()/'.config/foxos/quiet'
quiet.parent.mkdir(parents=True,exist_ok=True)
focus=button(buttons,'Фокус',toggle_quiet);glyph(focus,'weather-clear-night')
button(buttons,'Снимок',lambda:launch('foxshot')).set_image(Gtk.Image.new_from_icon_name('camera-photo-symbolic',Gtk.IconSize.LARGE_TOOLBAR))
mute=button(buttons,'Без звука',lambda:toggle_mute())
bl,back=slider('Яркость',5)
vl,vol=slider('Громкость',0)
def refresh():
    global sync
    sync=True
    refresh_links()
    focus.set_name('active' if quiet.exists() else '')
    state=Path('/sys/class/power_supply/battery')
    cap=(state/'capacity').read_text().strip()
    status.set_text(cap+'%'+('    •    Зарядка' if (state/'status').read_text().strip()=='Charging' else ''))
    value,off=getvol()
    vol.set_sensitive(value is not None)
    vol.set_value(value or 0)
    vl.set_text('Громкость   '+(str(value)+'%' if value is not None else 'Ожидание звука'))
    mute.set_label('Включить звук' if off else 'Без звука')
    v=round(100*int((bright/'brightness').read_text())/int((bright/'max_brightness').read_text()))
    bl.set_text('Яркость   '+str(v)+'%')
    back.set_value(v)
    sync=False
    return False
def toggle_mute():
    sp.Popen(['wpctl','set-mute','@DEFAULT_AUDIO_SINK@','toggle'])
    GLib.timeout_add(180,refresh)
def launch(*args):
    panel.hide()
    GLib.timeout_add(250,lambda:bool(sp.Popen(args)) and False)
mode=row()
mode_button=button(mode,"Сменить режим",lambda:launch("foxdesk","toggle"))
button(mode,"Система",lambda:launch("foxlaunch","fox-monitor"))
button(mode,"Питание",lambda:power_menu())
locks=row()
button(locks,"Блокировка",lambda:invoke(["foxlock"]))
actions=row()
power_buttons=[]
def ask(action):
    power_buttons[0].set_label("Перезагрузить")
    power_buttons[1].set_label("Выключить")
    for b in power_buttons:b.get_style_context().remove_class("destructive-action")
    if action is None:
        ask.choice=None
        confirmation.hide()
        return
    if ask.choice!=action:
        ask.choice=action
        b=power_buttons[action]
        b.set_label("Подтвердить")
        b.get_style_context().add_class("destructive-action")
        question.set_text(["Перезагрузить планшет?","Выключить планшет?"][action]+"\nСохраните открытые файлы.")
        confirmation.set_no_show_all(False)
        confirmation.show_all()
        confirmation.set_no_show_all(True)
        return
    ask(None)
    invoke(["systemctl","--no-ask-password",["reboot","poweroff"][action]])
ask.choice=None
def invoke(argv):
    panel.hide()
    def run():
        try:
            sp.run(argv,check=True,timeout=20)
        except (sp.SubprocessError,OSError):
            GLib.idle_add(failed)
    def failed():
        if not panel.get_visible():show()
        status.set_text("Команда не выполнена. Проверьте журнал.")
    threading.Thread(target=run,daemon=True).start()
power_buttons.append(button(actions,"Перезагрузить",lambda:ask(0)))
power_buttons.append(button(actions,"Выключить",lambda:ask(1)))
confirmation=row()
question=label(confirmation,"")
button(confirmation,"Отмена",lambda:ask(None))
confirmation.set_no_show_all(True)
def power_menu():
    panel.hide()
    show(True)
    return True
def show(power=False):

    if panel.get_visible():panel.hide();return
    try:os.kill(int((Path(os.environ["XDG_RUNTIME_DIR"])/"fox-status.pid").read_text()),signal.SIGHUP)
    except (OSError,ValueError):pass
    ask(None)
    mode_button.set_label("Режим планшета" if (Path.home()/".config/foxos/pc").exists() else "Режим ПК")
    refresh()
    panel.set_opacity(0)
    panel.resize(1,1)
    panel.show_all()
    title.set_text("Питание и режим" if power else "Управление")
    if not power:actions.hide();locks.hide()
    panel.resize(1,1)
    if power:
        for item in deck.get_children():
            if item not in (top,locks,actions,confirmation):item.hide()
    start=time.monotonic()
    def frame():
        f=min(1,(time.monotonic()-start)/.22)
        panel.set_opacity(1-(1-f)**3)
        L.set_margin(panel,L.Edge.TOP,50-int(8*(1-f)**3))
        return f<1
    GLib.timeout_add(16,frame)
from gesture import swipe_down
target.set_above_child(True)
target.add_events(Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.TOUCH_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
origin=None
def handle(_,event):
    global origin
    t=event.type
    E=Gdk.EventType
    if t in (E.TOUCH_BEGIN,E.BUTTON_PRESS):
        origin=event.get_coords()[-2:]
    elif t==E.TOUCH_CANCEL:origin=None
    elif t in (E.TOUCH_UPDATE,E.MOTION_NOTIFY,E.TOUCH_END,E.BUTTON_RELEASE):
        if origin:
            x,y=event.get_coords()[-2:]
            if swipe_down(x-origin[0],y-origin[1]):
                origin=None
                if not panel.get_visible():show()
        if t in (E.TOUCH_END,E.BUTTON_RELEASE):origin=None
    else:return False
    return True
target.connect("event",handle)
ear.hide()
import signal
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGUSR1,lambda:(show(),True)[1])
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGUSR2,power_menu)
(Path(os.environ["XDG_RUNTIME_DIR"])/"fox-control.pid").write_text(str(os.getpid()))
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGHUP,lambda:(panel.hide(),True)[1])
Gtk.main()
