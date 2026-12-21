import gi, subprocess, threading, os, time
gi.require_version("Gtk","3.0")
gi.require_version("GtkLayerShell","0.1")
from gi.repository import Gtk,Gdk,GLib,GtkLayerShell as Layer
w=Gtk.Window()
Layer.init_for_window(w)
Layer.set_layer(w,Layer.Layer.OVERLAY)
Layer.set_anchor(w,Layer.Edge.TOP,True)
Layer.set_margin(w,Layer.Edge.TOP,21)
Layer.set_namespace(w,"fox-volume")
w.set_visual(w.get_screen().get_rgba_visual())
css=Gtk.CssProvider()
css.load_from_data(b"""window{background:transparent}
box{background:rgba(24,18,43,.94);border-radius:26px;padding:14px 20px}
image,label{color:white;font-weight:bold;font-size:14px}
trough,progress{border:0;min-height:9px;border-radius:8px}
trough{background:#574e70}progress{background:#e2d4ff} #charging progress{background:#68efaa}""")
Gtk.StyleContext.add_provider_for_screen(w.get_screen(),css,800)
box=Gtk.Box(spacing=13)
bar=Gtk.ProgressBar()
bar.set_size_request(184,12)
speaker=Gtk.Image()
label=Gtk.Label()
label.set_width_chars(5)
for item in (speaker,bar,label):box.pack_start(item,False,False,0)
w.add(box)
def read():
    s=subprocess.check_output(["wpctl","get-volume","@DEFAULT_AUDIO_SINK@"],text=True)
    return float(s.split()[1]),"MUTED" in s
last=(0,False)
duration=1.55
bar.set_fraction(min(last[0],1))
timer=0
def animate():
    global timer
    elapsed=time.monotonic()-start
    f=1-(1-min(1,elapsed/(.8 if duration>2 else .19)))**3
    bar.set_fraction(old+(target-old)*f)
    w.set_opacity(min(1,alpha+elapsed*9,max(0,(duration-elapsed)*5)))
    if elapsed>duration:
        w.hide()
        timer=0
        return False
    return True
def show(v,m,charging=False):
    global start,old,target,alpha,timer,duration
    duration=3.0 if charging else 1.55
    bar.set_name("charging" if charging else "volume")
    old=bar.get_fraction()
    target=0 if m else min(1,v)
    label.set_text(str(round(target*100))+"%")
    speaker.set_from_icon_name("audio-volume-"+("muted" if not target else "low" if target<.4 else "medium" if target<.7 else "high")+"-symbolic",Gtk.IconSize.LARGE_TOOLBAR)
    if charging:
        speaker.set_from_icon_name("battery-good-charging-symbolic",Gtk.IconSize.LARGE_TOOLBAR)
        label.set_text("Зарядка   "+str(round(v*100))+"%")
        old=0
        threading.Thread(target=chime,daemon=True).start()
    start=time.monotonic()
    alpha=w.get_opacity() if w.get_visible() else 0
    w.set_opacity(alpha)
    w.show_all()
    if not timer:timer=GLib.timeout_add(16,animate)
def monitor():
    global last
    with subprocess.Popen(["stdbuf","-oL",os.path.expanduser("~/FoxOS/vendor/usr/bin/pactl"),"subscribe"],stdout=subprocess.PIPE,text=True,env=dict(os.environ,LC_ALL="C")) as p:
        for line in p.stdout:
            if "on sink " not in line:continue
            try:state=read()
            except Exception:continue
            if state!=last:
                last=state
                GLib.idle_add(show,*state)
def chime():
    import wave,math,struct,io,tempfile
    file=io.BytesIO()
    with wave.open(file,'wb') as sound:
        sound.setparams((1,2,48000,0,'NONE',''))
        frames=bytearray()
        for n in range(33600):
            t=n/48000
            y=0
            for hz,delay in [(659.25,0),(987.77,.11),(1318.5,.155)]:
                u=t-delay
                if u>0:y+=math.sin(math.tau*hz*u)*min(1,u*80)*math.exp(-8*u)
            frames.extend(struct.pack('<h',int(y*4700)))
        sound.writeframes(frames)
    for _ in range(20):
        try:
            if read()[1]:return
            with tempfile.NamedTemporaryFile(suffix=".wav",dir=os.environ["XDG_RUNTIME_DIR"]) as clip:
                clip.write(file.getvalue())
                clip.flush()
                result=subprocess.run(["pw-play",clip.name],timeout=4)
            print("charge sound exit",result.returncode,flush=True)
            if not result.returncode:return
        except Exception:pass
        time.sleep(1)
def audio_loop():
    global last
    while True:
        try:
            last=read()
            monitor()
        except Exception:pass
        time.sleep(3)
threading.Thread(target=audio_loop,daemon=True).start()
def power():
    from pathlib import Path
    import socket
    base=Path("/sys/class/power_supply")
    prev=False
    sock=None
    try:
        sock=socket.socket(socket.AF_NETLINK,socket.SOCK_DGRAM,15)
        sock.bind((0,1))
        sock.settimeout(3)
    except OSError:sock=None
    while True:
        try:
            current=(base/"charger/online").read_text().strip()=="1"
            if current and not prev:
                GLib.idle_add(show,int((base/"battery/capacity").read_text())/100,False,True)
            prev=current
        except (OSError,ValueError):pass
        if sock is None:time.sleep(2);continue
        try:
            while b"SUBSYSTEM=power_supply" not in sock.recv(8192):pass
        except socket.timeout:pass
        except OSError:sock=None
threading.Thread(target=power,daemon=True).start()
Gtk.main()
