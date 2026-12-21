"""Animate actual Wayland containers. All coordinates are logical pixels."""
import os,socket,struct,json,subprocess,time,sys
ipc=socket.socket(socket.AF_UNIX)
ipc.connect(os.environ['SWAYSOCK'])
def read(n):
    data=b''
    while len(data)<n:
        chunk=ipc.recv(n-len(data))
        if not chunk:raise EOFError
        data+=chunk
    return data
def call(cmd='',op=0):
    data=cmd.encode()
    ipc.sendall(struct.pack('<6sII',b'i3-ipc',len(data),op)+data)
    return json.loads(read(struct.unpack('<6sII',read(14))[1]))
def windows(o):
    if o.get('app_id'):yield o
    for c in o.get('nodes',[])+o.get('floating_nodes',[]):yield from windows(c)
def home():
    root=call('',4)
    items=list(windows(root))
    shell=next((a for a in items if a['app_id']=='foxshell'),None)
    if not shell:return
    try:
        with socket.socket(socket.AF_UNIX) as sk:sk.connect('/tmp/foxhome-'+str(shell['pid']))
    except OSError:pass
    app=next((a for a in items if a.get('focused')),None)
    if app and app!=shell and not os.path.isfile(os.path.expanduser('~/.config/foxos/pc')):animate(app,False)
    call('workspace number 1')
def animate(node,opening):
    num=int(node['id'])
    prefix=f'[con_id={num}] '
    out=next(o['rect'] for o in call('',3) if o['active'])
    rect=next((a['rect'] for a in call('',1) if a['focused']),out)
    W,H=rect['width'],rect['height']
    if node.get('fullscreen_mode') or node.get('type')=='floating_con' or node.get('floating') in ('user_on','auto_on'):return
    try:
        call(prefix+'floating enable, border none')
        start=time.monotonic()
        while True:
            t=min(1,(time.monotonic()-start)/.30)
            f=(1-t)**3 if opening else t**2
            width,height=int(W*(1-.55*f)),int(H*(1-.55*f))
            if not call(prefix+f"resize set {width} px {height} px, move absolute position {rect['x']+(W-width)//2} px {rect['y']+int((H-height)*.94)} px")[0]['success']:return
            if t>=1:break
            time.sleep(.018)
    finally:
        if not opening:call('workspace number 1')
        call(prefix+'floating disable')
if len(sys.argv)>1:home()
else:
    with subprocess.Popen(['swaymsg','-mrt','subscribe','["window"]'],stdout=subprocess.PIPE,text=True) as events:
        for line in events.stdout:
            evt=json.loads(line)
            if evt.get('change')!='new':continue
            node=evt['container']
            if not node.get('app_id') or node['app_id']=='foxshell' or node.get('type')=='floating_con':continue
            n=int(node['id'])
            if os.path.isfile(os.path.expanduser("~/.config/foxos/pc")):
                call(f'[con_id={n}] floating enable, border normal 2, resize set 70 ppt 72 ppt, move container to workspace number 2; workspace number 2; [con_id={n}] focus')
                continue
            call(f'[con_id={n}] move container to workspace number {n+10}; workspace number {n+10}')
            animate(node,True)
