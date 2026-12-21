import sys
from pathlib import Path
import gi,subprocess,json,os
gi.require_version("Gtk","3.0")
gi.require_version("GtkLayerShell","0.1")
from gi.repository import Gtk,Gdk,GLib,GtkLayerShell as Layer
import time,threading
w=Gtk.Window()
Layer.init_for_window(w)
Layer.set_layer(w,Layer.Layer.OVERLAY)
Layer.set_anchor(w,Layer.Edge.BOTTOM,True)
Layer.set_namespace(w,"fox-home")
for side in (Layer.Edge.LEFT,Layer.Edge.RIGHT):Layer.set_anchor(w,side,True)
Layer.auto_exclusive_zone_enable(w)
w.set_visual(w.get_screen().get_rgba_visual())
style=Gtk.CssProvider()
style.load_from_data(b"window{background:rgba(20,21,28,.92)}button{background:rgba(245,243,250,.92);border:0;border-radius:99px;box-shadow:none;min-height:5px;min-width:120px;margin:10px 14px;padding:0}button:active{background:#cfc2ff}")
Gtk.StyleContext.add_provider_for_screen(w.get_screen(),style,800)
area=Gtk.EventBox()
area.set_visible_window(False)
bar=Gtk.Button()
bar.set_halign(Gtk.Align.CENTER)
area.add(bar)
from gesture import swipe_up
area.set_above_child(True)
area.add_events(Gdk.EventMask.TOUCH_MASK|Gdk.EventMask.BUTTON_PRESS_MASK|Gdk.EventMask.BUTTON_RELEASE_MASK|Gdk.EventMask.POINTER_MOTION_MASK)
origin=None
timeout=0
def cancel():
    global timeout
    if timeout:GLib.source_remove(timeout)
    timeout=0
def hold():
    global origin,timeout
    timeout=0
    origin=None
    capture()
    return False
def handle(widget,event):
    global origin,timeout
    if os.path.exists(os.environ["XDG_RUNTIME_DIR"]+"/fox-locked"):
        cancel();origin=None;return True
    t=event.type
    E=Gdk.EventType
    if t not in (E.TOUCH_BEGIN,E.TOUCH_UPDATE,E.TOUCH_END,E.TOUCH_CANCEL,E.BUTTON_PRESS,E.MOTION_NOTIFY,E.BUTTON_RELEASE):return False
    if t==E.TOUCH_CANCEL:
        cancel()
        origin=None
        return True
    x,y=event.get_coords()[-2:]
    if t in (E.TOUCH_BEGIN,E.BUTTON_PRESS):
        cancel()
        origin=(x,y)
        timeout=GLib.timeout_add(620,hold)
    elif origin:
        dx,dy=x-origin[0],y-origin[1]
        if abs(dx)+abs(dy)>10:cancel()
        if t in (E.TOUCH_END,E.BUTTON_RELEASE):
            cancel()
            origin=None
            if swipe_up(dx,dy):
                subprocess.Popen(["python3",__file__.replace("pill.py","motion.py"),"home"])
    return True
area.connect("event",handle)
def result(ok):
    bar.set_opacity(.3)
    GLib.timeout_add(250,lambda:bar.set_opacity(1))
def capture(*args):
    def run():
        ok=subprocess.call(["foxshot"])==0
        GLib.idle_add(result,ok)
    threading.Thread(target=run,daemon=True).start()
w.add(area)
def sync():
    def full(n):
        if n.get('focused') and n.get('fullscreen_mode'):return True
        return any(full(c) for c in n.get('nodes',[])+n.get('floating_nodes',[]))
    def visible():
        tree=json.loads(subprocess.check_output(['swaymsg','-rt','get_tree']))
        GLib.idle_add(w.hide if full(tree) or os.path.exists(os.environ['XDG_RUNTIME_DIR']+'/fox-locked') else w.show_all)
    with subprocess.Popen(['swaymsg','-mrt','subscribe','["window","workspace","tick"]'],stdout=subprocess.PIPE,text=True) as stream:
        visible()
        for line in stream.stdout:
            event=json.loads(line)
            if event.get('change') in ('focus','fullscreen_mode','close','init') or event.get('payload')=='foxguard':visible()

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
pidfile=Path(os.environ['XDG_RUNTIME_DIR'])/'fox-pill.pid'
pidfile.write_text(str(os.getpid()))
import atexit,signal as _signal
atexit.register(lambda: pidfile.unlink(missing_ok=True))
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,_signal.SIGTERM,lambda:(Gtk.main_quit() or False))
threading.Thread(target=sync,daemon=True).start()
version_watch()
Gtk.main()
