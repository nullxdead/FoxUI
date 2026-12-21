import signal
import gi,subprocess,os,threading,json,time
gi.require_version('Gtk','3.0')
gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk,Gdk,GLib,GtkLayerShell as Layer
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'apps'))
from devices import keyboards
hide_touch=False
def check_hardware():
    global hide_touch
    hidden=bool(keyboards()) and not (Path.home()/'.config/foxos/keep-touch-keyboard').exists()
    if hidden!=hide_touch:
        hide_touch=hidden
        schedule()
    return True
w=Gtk.Window()
Layer.init_for_window(w)
Layer.set_layer(w,Layer.Layer.TOP)
Layer.set_anchor(w,Layer.Edge.BOTTOM,True)
Layer.set_anchor(w,Layer.Edge.RIGHT,True)
Layer.set_namespace(w,'fox-keyboard')
Layer.set_keyboard_mode(w,Layer.KeyboardMode.NONE)
w.set_visual(w.get_screen().get_rgba_visual())
css=Gtk.CssProvider()
css.load_from_data(b"""window{background:transparent}#deck{background:rgba(30,33,43,.96);padding:8px 10px 10px;border-top:1px solid rgba(255,255,255,.06)}
button{color:#f4f2f8;background:#3a3f4d;border:0;box-shadow:none;border-radius:12px;font-size:20px;padding:0;margin:3px;min-height:48px;min-width:18px}
button:active{background:#7a68e6}#accent{background:#6f5ae0}#action{background:#2b2f3a;font-size:16px;color:#e9e6f2}#action:active,#accent:active{background:#8a7af0}#mini{min-height:32px;background:rgba(45,36,74,.85);margin:0px 12px}""")
Gtk.StyleContext.add_provider_for_screen(w.get_screen(),css,800)
layouts=[['йцукенгшщзхъ','фывапролджэ','ячсмитьбюё'],['йцукенгшщзхї','фівапролджє','ячсмитьбюґ'],['qwertyuiop','asdfghjkl','zxcvbnm'],['1234567890','@#$%&*-+=/',"!?.,:;()'"]]
lang=0
previous=0
shift=False
proc=None
def start_keys():
    global proc
    proc=subprocess.Popen([os.path.expanduser("~/FoxOS/bin/foxkeys")],stdin=subprocess.PIPE,text=True,bufsize=1)
start_keys()
def emit(key):
    global shift
    if current not in ('foxshell','foot','fox-term') and im_active and im and im.poll() is None and (len(key)==1 or key=='Пробел'):
        try:im.stdin.write((' ' if key=='Пробел' else key)+'\n')
        except BrokenPipeError:return
        if shift:shift=False;draw(True)
        return
    if proc.poll()!=None:start_keys()
    proc.stdin.write({'Удалить':'BackSpace','Ввод':'Return','Пробел':' '}.get(key,key)+'\n')
    if shift and len(key)==1:
        shift=False
        draw(True)
def button(text,cb,icon=None,style=''):
    b=Gtk.Button(label=text)
    b.set_name(style)
    if icon:
        b.set_always_show_image(True)
        b.set_image(Gtk.Image.new_from_icon_name(icon+'-symbolic',Gtk.IconSize.LARGE_TOOLBAR))
    b.set_can_focus(False)
    b.connect('clicked',lambda _:cb())
    return b
def repeat_delete(b):
    timer=[0]
    def stop(*args):
        if timer[0]:GLib.source_remove(timer[0])
        timer[0]=0
    def repeat():
        emit('Удалить');return True
    def begin():
        timer[0]=GLib.timeout_add(66,repeat);return False
    def pressed(*args):
        stop();emit('Удалить');timer[0]=GLib.timeout_add(400,begin)
    b.connect('pressed',pressed);b.connect('released',stop);b.connect('destroy',stop)
shown=False
im=None
im_active=False
shell_focus=False
current=None
animation=0
def draw(opened):
    global shown,animation
    changed=opened!=shown
    shown=opened
    if not opened:
        if animation:GLib.source_remove(animation);animation=0
        start=time.monotonic()
        def disappear():
            global animation
            t=min(1,(time.monotonic()-start)/.14)
            w.set_opacity(1-t*t)
            if t>=1:
                w.hide();animation=0
            return t<1
        animation=GLib.timeout_add(16,disappear)
        return
    if changed:
        w.hide()
        Layer.set_layer(w,Layer.Layer.TOP)
        if opened:Layer.auto_exclusive_zone_enable(w)
        Layer.set_anchor(w,Layer.Edge.LEFT,opened)
    if w.get_child():w.get_child().destroy()
    if not opened:
        w.hide()
        return
    else:
        deck=Gtk.Grid(column_homogeneous=True,row_homogeneous=True)
        deck.set_name('deck');w.add(deck)
        def switch():
            global lang,shift
            lang=(lang+1)%3;shift=False;draw(True)
        def toggle():
            global lang,previous,shift
            if lang==3:lang=previous
            else:previous,lang=lang,3
            shift=False;draw(True)
        def caps():
            global shift
            shift=not shift;draw(True)
        def row(i,letters,start=0,unit=2):
            for j,k in enumerate(letters.upper() if shift else letters):
                deck.attach(button(k,lambda key=k:emit(key)),start+j*unit,i,unit,1)
        row(0,'1234567890')
        delete=button('',lambda:None,'edit-clear','action')
        repeat_delete(delete)
        deck.attach(delete,20,0,4,1)
        lines=layouts[lang] if lang!=3 else ['@#$%&*-+=/', '!?.,:;()\'"', '_[]{}<>|']
        for i,a in enumerate(lines[:2]):row(i+1,a,12-len(a))
        row(3,lines[2],12-len(lines[2]))
        deck.attach(button('⇧',caps,None,'accent' if shift else 'action'),0,3,12-len(lines[2]),1)
        right=12+len(lines[2])
        deck.attach(button('',lambda:emit('Ввод'),'go-next','accent'),right,3,24-right,1)
        x=0
        for name,fn,width,icon in [
            ('ABC' if lang==3 else '?123',toggle,3,None),(['RU','UA','EN','ABC'][lang],switch,3,None),
            (',',lambda:emit(','),2,None),('Пробел',lambda:emit('Пробел'),8,None),('.',lambda:emit('.'),2,None),
            ('Вставить',lambda:emit('Paste'),4,None),('',lambda:draw(False),2,'go-down')]:
            deck.attach(button(name,fn,icon,'action' if width!=8 else ''),x,4,width,1);x+=width
    if changed:w.resize(1,1)
    if animation:GLib.source_remove(animation);animation=0
    w.set_opacity(0 if changed and opened else 1)
    w.show_all()
    if changed and opened:
        start=time.monotonic()
        def fade():
            global animation
            t=min(1,(time.monotonic()-start)/.15)
            w.set_opacity(1-(1-t)**3)
            if t==1:animation=0
            return t<1
        animation=GLib.timeout_add(16,fade)
def active(n):
    if n.get("focused"):return n.get("app_id")
    return next((x for c in n.get("nodes",[])+n.get("floating_nodes",[]) if (x:=active(c))),None)
def focused():
    try:return active(json.loads(subprocess.check_output(["swaymsg","-rt","get_tree"])))
    except (OSError,ValueError,subprocess.SubprocessError):return None

# All visibility decisions run on the GTK thread. A short delay coalesces
# leave/enter pairs when switching fields or moving between workspaces.
pending=0
def refresh():
    global pending
    pending=0
    visible=(current in ('foot','fox-term') or (shell_focus if current=='foxshell' else im_active))
    if hide_touch or os.path.exists(os.environ['XDG_RUNTIME_DIR']+'/fox-locked'):visible=False
    if shown!=visible:draw(visible)
    return False

def schedule(app=None,active=None,shell=None):
    global current,im_active,pending,shell_focus
    if app is not None:
        current=app
        if app!='foxshell':shell_focus=False
    if active is not None:im_active=active
    if shell is not None:shell_focus=shell
    if pending:GLib.source_remove(pending)
    pending=GLib.timeout_add(55,refresh)
    return False

def monitor():
    global im
    while True:
        with subprocess.Popen([os.path.expanduser("~/FoxOS/bin/foxim")],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,bufsize=1) as child:
            im=child
            for cmd in child.stdout:
                GLib.idle_add(schedule,focused() or '',cmd.strip()=='show')
        GLib.idle_add(schedule,None,False)
        time.sleep(2)

def windows():
    with subprocess.Popen(["swaymsg","-mrt","subscribe",'["window","workspace"]'],stdout=subprocess.PIPE,text=True) as stream:
        GLib.idle_add(schedule,focused() or '')
        for line in stream.stdout:
            if json.loads(line).get("change") in ("focus","close","init","fullscreen_mode"):
                GLib.idle_add(schedule,focused() or '')

def shell_event(active):
    schedule(focused() or '',None,active)
    return True
check_hardware()
GLib.timeout_add_seconds(2,check_hardware)
pidfile=Path(os.environ['XDG_RUNTIME_DIR'])/'fox-keyboard.pid'
pidfile.write_text(str(os.getpid()))
import atexit
atexit.register(lambda: pidfile.unlink(missing_ok=True))
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGUSR1,lambda:shell_event(True))
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGUSR2,lambda:shell_event(False))
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,signal.SIGTERM,lambda:Gtk.main_quit() or False)
threading.Thread(target=monitor,daemon=True).start()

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
threading.Thread(target=windows,daemon=True).start()
version_watch()
Gtk.main()
