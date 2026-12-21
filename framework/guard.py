"""Swipe curtain, display power and idle policy. No suspend or PAM."""
import os,sys,time,json,signal,subprocess as sp,fcntl,gi
from pathlib import Path
gi.require_version('Gtk','3.0')
gi.require_version('GtkLayerShell','0.1')
from gi.repository import Gtk,Gdk,GLib,GtkLayerShell as L
run=Path(os.environ['XDG_RUNTIME_DIR'])
root=Path(__file__).resolve().parents[1]
conf=Path.home()/'.config/foxos'
conf.mkdir(exist_ok=True,parents=True)
pid=run/'fox-guard.pid'
owner=pid.open('a+')
try:fcntl.flock(owner,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:sys.exit(0)
owner.seek(0);owner.truncate();owner.write(str(os.getpid()));owner.flush()
stamp=run/'fox-locked'
w=Gtk.Window()
w.connect('delete-event',lambda *_:True)
L.init_for_window(w)
L.set_namespace(w,'fox-curtain')
L.set_layer(w,L.Layer.OVERLAY)
L.set_exclusive_zone(w,-1)
for edge in (L.Edge.BOTTOM,L.Edge.TOP,L.Edge.LEFT,L.Edge.RIGHT):L.set_anchor(w,edge,True)
L.set_keyboard_mode(w,L.KeyboardMode.EXCLUSIVE)
css=Gtk.CssProvider()
css.load_from_data(('''window{background-color:#1a1b24;background-image:linear-gradient(rgba(10,11,18,.22),rgba(10,11,18,.52)),url("''' + (root/'assets/wallpapers/midnight.png').as_uri() + '''");background-size:cover;background-position:center}
label{color:#f7f5fb;font:18px Sans}#clock{font-size:112px;font-weight:300;letter-spacing:-3px}
#hint{font-size:15px;color:#e6e3f2}#notices{background:rgba(28,30,40,.72);border:1px solid rgba(255,255,255,.10);padding:16px 24px;border-radius:20px;font-size:15px;color:#f2eff8}
button{background:#3a3f52;border:0;border-radius:16px;box-shadow:none;min-height:52px;min-width:72px}button:active{background:#7a68e6}
#handle{background:rgba(255,255,255,.92);border-radius:4px}''').encode())
Gtk.StyleContext.add_provider_for_screen(w.get_screen(),css,800)
events=Gtk.EventBox(visible_window=False,above_child=True)
import threading
sys.path.insert(0,str(root/'apps'))
from devices import ScreenPin,keypad,pin_key,send_pin
pin=ScreenPin(conf)
stack=Gtk.Stack()
stack.set_transition_type(Gtk.StackTransitionType.SLIDE_UP_DOWN)
stack.set_transition_duration(180)
w.add(stack)
stack.add_named(events,'clock')
pad=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,valign=Gtk.Align.CENTER)
stack.add_named(pad,'pin')
column=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
events.add(column)
def item(name='',text=''):
    l=Gtk.Label(label=text);l.set_name(name);column.add(l);return l
battery=item('hint')
battery.set_margin_top(36)
def space():column.pack_start(Gtk.Box(),True,True,0)
space()
date=item()
clock=item('clock')
notice=item('notices')
notice.set_halign(Gtk.Align.CENTER)
space()
item('hint','Проведите вверх, чтобы открыть')
handle=Gtk.Box();handle.set_name('handle');handle.set_size_request(128,5);handle.set_halign(Gtk.Align.CENTER)
handle.set_margin_bottom(20);column.add(handle)
def read(p,default=''):
    try:return Path(p).read_text().strip()
    except OSError:return default
def refresh():
    if not stamp.exists():return True
    t=time.localtime()
    clock.set_text(time.strftime('%H:%M',t))
    date.set_text(['Понедельник','Вторник','Среда','Четверг','Пятница','Суббота','Воскресенье'][t.tm_wday]+', '+str(t.tm_mday)+' '+'января февраля марта апреля мая июня июля августа сентября октября ноября декабря'.split()[t.tm_mon-1])
    b=Path('/sys/class/power_supply/battery')
    battery.set_text('FoxOS    ·    '+read(b/'capacity','—')+' %'+('   ·   Заряжается' if read(b/'status')=='Charging' else ''))
    notice.set_text('Защищено PIN' if pin.enabled() else (read(run/'fox-notices') or 'Нет новых уведомлений'))
    return True
def notify(name,sig):
    try:
        n=int((run/('fox-'+name+'.pid')).read_text())
        if n>1 and ('/framework/'+name+'.py').encode() in Path('/proc/%d/cmdline'%n).read_bytes():os.kill(n,sig)
    except (OSError,ValueError):pass
asleep=False
start=None
ready=0
anim=0
def notify_bar():
    sp.Popen(['swaymsg','-t','send_tick','foxguard'],stdout=sp.DEVNULL)
def power(on):
    try:return sp.call(['swaymsg','-q','output','DSI-1','power','on' if on else 'off'],timeout=3)==0
    except (OSError,sp.SubprocessError):return False
def chime():
    if (conf/'silent-unlock').exists():return
    def play():
        import math,struct,wave,io,shutil,tempfile
        player=shutil.which('pw-play') or shutil.which('paplay') or shutil.which('aplay')
        if not player:return
        buf=io.BytesIO()
        with wave.open(buf,'wb') as wav:
            wav.setparams((1,2,24000,0,'NONE',''))
            def tone(t,hz):
                return 0 if t<=0 else math.sin(math.tau*hz*t)*min(1,t*80)*math.exp(-14*t)
            wav.writeframes(b''.join(struct.pack('<h',int(4500*(tone(i/24000,660)+tone(i/24000-.065,990)))) for i in range(10080)))
        try:
            with tempfile.NamedTemporaryFile(suffix='.wav') as sound:
                sound.write(buf.getvalue())
                sound.flush()
                sp.run([player,sound.name],timeout=3,stderr=sp.DEVNULL)
        except (OSError,sp.SubprocessError):pass
    threading.Thread(target=play,daemon=True).start()

def reset_pad():
    for child in pad.get_children():child.destroy()
    stack.set_visible_child(events)

def unlock():
    global ready
    ready=float('inf')
    pad.set_sensitive(False)
    chime()
    fade(False)

def request_unlock():
    if not pin.enabled():return unlock()
    def check(value):
        if asleep or time.monotonic()<ready:return 'Введите PIN'
        if pin.verify(value):return unlock()
        return 'Неверный PIN или пауза 30 с'
    pad.set_sensitive(True)
    pad.add(keypad('Введите PIN',check,reset_pad))
    pad.show_all()
    stack.set_visible_child(pad)

def fade(show):
    global anim
    if anim:GLib.source_remove(anim)
    motion=not (conf/'no-motion').exists()
    stack.set_transition_duration(180 if motion else 0)
    begin=time.monotonic()
    def step():
        global anim
        t=min(1,(time.monotonic()-begin)/.28) if motion else 1
        stack.set_opacity(1-(1-t)**3 if show else 1-t*t)
        stack.set_margin_bottom(0 if show else int(80*t*t))
        if t>=1:
            anim=0
            if not show:
                w.hide();reset_pad();stamp.unlink(missing_ok=True);notify_bar()
            return False
        return True
    anim=GLib.timeout_add(16,step)
def cover(dark):
    global asleep,start,ready
    start=None;ready=time.monotonic()+.32
    stamp.write_text('off' if dark else 'locked')
    notify_bar()
    for service in ('status','control'):notify(service,signal.SIGHUP)
    notify('keyboard',signal.SIGUSR2)
    reset_pad()
    stack.set_margin_bottom(0)
    stack.set_opacity(0)
    w.show_all();refresh();fade(True)
    asleep=dark
    if dark:
        def blank():
            global asleep
            if asleep and not power(False):asleep=False;stamp.write_text('locked')
            return False
        GLib.timeout_add(120,blank)
    else:power(True)
    return True
def toggle():
    return cover(not asleep)
def hardware_key(_,event):
    if not stamp.exists():return False
    name=Gdk.keyval_name(event.keyval) or ''
    if name.startswith('XF86'):return False
    if asleep:
        cover(False)
        return True
    if time.monotonic()<ready:return True
    if stack.get_visible_child()==pad:
        return send_pin(pad.get_children()[0],name)
    if name in ('Return','KP_Enter','space','Up'):
        request_unlock()
    elif pin.enabled() and pin_key(name) in tuple('0123456789'):
        request_unlock()
        send_pin(pad.get_children()[0],name)
    return True

w.connect('key-press-event',hardware_key)
def gesture(_,ev):
    global start
    E=Gdk.EventType
    if asleep or time.monotonic()<ready:start=None;return True
    if ev.type in (E.TOUCH_BEGIN,E.BUTTON_PRESS):start=ev.get_coords()[-2:]
    elif ev.type==E.TOUCH_CANCEL:start=None
    elif ev.type in (E.TOUCH_END,E.BUTTON_RELEASE) and start:
        x,y=ev.get_coords()[-2:];dx=x-start[0];dy=start[1]-y;start=None
        if dy>=max(55,min(110,w.get_allocated_height()*.1)) and dy>abs(dx)*1.2:request_unlock()
    return True
events.add_events(Gdk.EventMask.TOUCH_MASK|Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK)
events.connect('event',gesture)
idle=None
def rearm():
    global idle
    if idle and idle.poll() is None:idle.terminate();idle.wait(timeout=2)
    seconds=read(conf/'idle','300')
    if seconds not in ('30','60','120','300','600','1800'):return True
    idle=sp.Popen([str(root/'bin/foxidle'),seconds],stdout=sp.PIPE)
    def wakeup(fd,cond):
        if not fd.readline():return False
        if not asleep:cover(True)
        return True
    GLib.io_add_watch(idle.stdout,GLib.IO_IN|GLib.IO_HUP,wakeup)
    return True
def cleanup():
    if idle:idle.terminate()
    if asleep:power(True)
    pid.unlink(missing_ok=True)
    Gtk.main_quit()
GLib.unix_signal_add(0,signal.SIGUSR1,toggle)
GLib.unix_signal_add(0,signal.SIGUSR2,lambda:cover(False))
GLib.unix_signal_add(0,signal.SIGHUP,rearm)
GLib.unix_signal_add(0,signal.SIGTERM,cleanup)
GLib.timeout_add_seconds(2,refresh)
rearm()
if pin.enabled() or stamp.exists() or '--lock' in sys.argv:cover(False)
Gtk.main()
