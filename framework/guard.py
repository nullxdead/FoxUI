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
L.init_for_window(w)
L.set_namespace(w,'fox-curtain')
L.set_layer(w,L.Layer.OVERLAY)
L.set_exclusive_zone(w,-1)
for edge in (L.Edge.BOTTOM,L.Edge.TOP,L.Edge.LEFT,L.Edge.RIGHT):L.set_anchor(w,edge,True)
L.set_keyboard_mode(w,L.KeyboardMode.EXCLUSIVE)
css=Gtk.CssProvider()
css.load_from_data(('''window{background-color:#222337;background-image:linear-gradient(rgba(13,14,32,.26),rgba(14,12,30,.62)),url("'''+(root/'assets/wallpapers/midnight.png').as_uri()+'''");background-size:cover}
label{color:white;font:20px Sans}#clock{font-size:108px;font-weight:600;letter-spacing:-4px}
#hint{font-size:17px;color:#e7e5fb}#notices{background:rgba(25,27,48,.78);border:1px solid rgba(255,255,255,.15);padding:18px 28px;border-radius:24px;font-size:17px}
#handle{background:#fafaff;border-radius:4px}''').encode())
Gtk.StyleContext.add_provider_for_screen(w.get_screen(),css,800)
events=Gtk.EventBox(visible_window=False,above_child=True)
w.add(events)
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
    notice.set_text(read(run/'fox-notices') or 'Нет новых уведомлений')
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
def fade(show):
    global anim
    if anim:GLib.source_remove(anim)
    begin=time.monotonic()
    def step():
        global anim
        t=min(1,(time.monotonic()-begin)/.22)
        column.set_opacity(1-(1-t)**3 if show else (1-t)**2)
        if t>=1:
            anim=0
            if not show:
                w.hide();stamp.unlink(missing_ok=True);notify_bar()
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
def gesture(_,ev):
    global start
    E=Gdk.EventType
    if asleep or time.monotonic()<ready:start=None;return True
    if ev.type in (E.TOUCH_BEGIN,E.BUTTON_PRESS):start=ev.get_coords()[-2:]
    elif ev.type==E.TOUCH_CANCEL:start=None
    elif ev.type in (E.TOUCH_END,E.BUTTON_RELEASE) and start:
        x,y=ev.get_coords()[-2:];dx=x-start[0];dy=start[1]-y;start=None
        if dy>=max(55,min(110,w.get_allocated_height()*.1)) and dy>abs(dx)*1.2:fade(False)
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
if stamp.exists() or '--lock' in sys.argv:cover(False)
Gtk.main()
