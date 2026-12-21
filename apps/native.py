"""FoxOS Pad native tools. One Wayland window per application."""
import sys,os,re,math,json,time,threading,subprocess as sp,shutil,ast,operator,datetime,gi
from pathlib import Path
gi.require_version('Gtk','3.0')
from gi.repository import Gtk,GLib,Gdk,Gio,GdkPixbuf,Pango
HOME=Path.home()
ROOT=Path(__file__).resolve().parent.parent
PICTURES=Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or HOME/'Pictures')
SHOTS=PICTURES/'Снимки экрана'
MUSIC=Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_MUSIC) or HOME/'Music')
APPS={'devices':'Устройства','photos':'Галерея','clock':'Часы','files':'Файлы','term':'Терминал','calc':'Калькулятор','text':'Редактор','monitor':'Система','network':'Сеть','camera':'Камера','music':'Музыка','store':'Магазин','updates':'Обновления'}
app=sys.argv[1]
arg=Path(sys.argv[2]).absolute() if len(sys.argv)>2 else None
GLib.set_prgname('fox-'+app)
GLib.set_application_name(APPS[app])
css=Gtk.CssProvider()
css.load_from_data(b"""
window,viewport,scrolledwindow{background:#12131c;color:#faf9ff}
label,image{color:inherit}label,button,entry{font-size:17px}
#heading{font-size:24px;font-weight:700}#hero{font-size:35px;font-weight:700}
#sub{color:#b1b3cb;font-size:15px}#time{font-size:68px;font-weight:300;font-feature-settings:'tnum'}
button,entry,#card{background:#242633;color:#f4f5ff;border:0;box-shadow:none;border-radius:15px;padding:6px 16px;min-height:36px}
#card{padding:19px;border-radius:24px}
button:hover{background:#33374c}button:active,#accent:active{background:#6051b4}
#accent{background:#7956e8;color:white}#flat{background:transparent;color:#b4a6ff}
#key{font-size:25px;font-weight:500}
entry:focus{background:#33354c}
textview text{background:#1b1d2a;color:#fff;font-size:20px;caret-color:#d9ccff}
textview text selection,entry selection{background:#6f52ce}
""")
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(),css,800)
win=Gtk.Window(title=APPS[app])
win.set_default_size(860,590)
win.connect('destroy',Gtk.main_quit)
def box(vertical=False,spacing=10):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,spacing=spacing)
def fill(parent,child):
    parent.pack_start(child,True,True,0)
    return child
def label(text,name='',align=0):
    a=Gtk.Label(label=text,xalign=align)
    a.set_ellipsize(Pango.EllipsizeMode.END)
    a.set_name(name)
    return a
def button(text,fn,style='',icon=None):
    b=Gtk.Button()
    b.set_name(style)
    b.set_can_focus(False)
    row=box()
    if icon:row.add(Gtk.Image.new_from_icon_name(icon+'-symbolic',Gtk.IconSize.LARGE_TOOLBAR))
    if text:fill(row,label(text,align=0 if icon else .5))
    b.add(row)
    b.connect('clicked',lambda *_:fn())
    return b
def scroll(parent,content):
    s=Gtk.ScrolledWindow()
    s.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
    s.add(content)
    fill(parent,s)
    return s
def clear(w):
    for a in w.get_children():a.destroy()
def card(vertical=True):
    v=box(vertical)
    v.set_name('card')
    return v
def inputbox(hint):
    return Gtk.Entry(placeholder_text=hint)
def run(*cmd):sp.Popen(cmd)
def async_call(fn,cb):
    def task():
        try:result=fn()
        except Exception as e:GLib.idle_add(message,str(e));return
        GLib.idle_add(lambda: (cb(result),False)[1])
    threading.Thread(target=task,daemon=True).start()
frame=box(True,12)
frame.set_border_width(18)
win.add(frame)
bar=box()
frame.add(bar)
bar.add(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(ROOT/'icons'/(app+'.svg')),36,36,True)))
bar.add(label(APPS[app],'heading'))
info=fill(bar,label('','sub',.5))
def message(s):info.set_text(s)
body=fill(frame,box(True))
def render():win.show_all()
def center(widget,width=670):
    wrapper=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    wrapper.set_halign(Gtk.Align.CENTER)
    wrapper.set_valign(Gtk.Align.CENTER)
    wrapper.add(widget)
    def fit(_,rect):wrapper.set_size_request(min(width,max(180,rect.width-18)),-1)
    body.connect('size-allocate',fit)
    scroll(body,wrapper)
def filechooser(title,action,fn):
    dlg=Gtk.FileChooserDialog(title=title,parent=win,action=action)
    dlg.add_buttons('Отмена',Gtk.ResponseType.CANCEL,'Выбрать',Gtk.ResponseType.OK)
    if action==Gtk.FileChooserAction.SAVE:dlg.set_do_overwrite_confirmation(True)
    if dlg.run()==Gtk.ResponseType.OK:
        path=Path(dlg.get_filename());dlg.destroy();fn(path)
    else:dlg.destroy()
def clock():
    panel=box(True,16)
    now=label('','time',.5)
    date=label('','heading',.5)
    panel.add(date);panel.add(now)
    row=box()
    panel.add(row)
    state={'mode':0,'start':None,'elapsed':0}
    def switch(i):
        state['mode']=i
        clear(row)
        for j,t in enumerate(['Время','Секундомер','Таймер']):
            fill(row,button(t,lambda j=j:switch(j),'accent' if j==i else ''))
        if minutes.get_parent():controls.remove(minutes)
        clear(controls)
        if i==1:
            fill(controls,button('Старт / пауза',toggle))
            fill(controls,button('Сбросить',lambda:state.update(start=None,elapsed=0)))
        if i==2:
            controls.add(minutes)
            fill(controls,button('Запустить',lambda:state.update(end=time.monotonic()+minutes.get_value()*60)))
            fill(controls,button('Отмена',lambda:state.pop('end',None)))
        tick();render()
    def toggle():
        if state['start'] is None:state['start']=time.monotonic()
        else:
            state['elapsed']+=time.monotonic()-state['start'];state['start']=None
    def tick():
        t=time.monotonic()
        if state.get('end',math.inf)<=t:
            state.pop('end');message('Время вышло')
            Gdk.Display.get_default().beep()
            if shutil.which('notify-send'):run('notify-send','Часы','Таймер завершён')
        mode=state['mode']
        d=datetime.datetime.now()
        date.set_text([d.strftime('%d.%m.%Y'),'Секундомер','Таймер   ·   минуты'][mode])
        elapsed=state['elapsed']+(t-state['start'] if state['start'] else 0)
        sec=math.ceil(state.get('end',t)-t)
        now.set_text([d.strftime('%H:%M:%S'),'%02d:%02d.%d'%(elapsed//60,elapsed%60,int(elapsed*10)%10),'%02d:%02d'%(sec//60,sec%60)][mode])
        return True
    controls=box()
    panel.add(controls)
    minutes=Gtk.SpinButton.new_with_range(1,180,1)
    minutes.set_value(5)
    controls.connect('remove',lambda *_:None)
    center(panel,530)
    def next_tick():
        tick();GLib.timeout_add(100 if state['mode']==1 and state['start'] else 1000,next_tick)
        return False
    switch(0);next_tick()
def calc():
    panel=box(True)
    display=label('0','hero',1)
    panel.add(display)
    grid=Gtk.Grid(column_homogeneous=True,row_homogeneous=True,column_spacing=9,row_spacing=9)
    panel.add(grid)
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
    def value(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float):return float(n.value)
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,ast.USub):return -value(n.operand)
        if isinstance(n,ast.BinOp) and type(n.op) in ops:return ops[type(n.op)](value(n.left),value(n.right))
        raise ValueError()
    history=label('','sub',1);panel.add(history)
    def key(k):
        s=display.get_text()
        if k=='AC':s='0'
        elif k=='⌫':s=s[:-1] or '0'
        elif k in ['=','%']:
            try:
                x=value(ast.parse(s.replace('×','*').replace('÷','/').replace('−','-').replace(',','.'),mode='eval').body)
                if not math.isfinite(x):raise ValueError()
                history.set_text(s+(' %' if k=='%' else ' ='))
                s=format(x/(100 if k=='%' else 1),'.12g').replace('.',',')
            except Exception:message('Проверьте выражение');return
        elif len(s)<55:s=('' if s=='0' and k in '0123456789−' else s)+k
        message('');display.set_text(s)
    for i,k in enumerate(['AC','⌫','%','÷',*'789×456−123+','0',',','=']):
        grid.attach(button(k,lambda k=k:key(k),'accent' if k=='=' else 'key'),i%4,i//4,2 if k=='=' else 1,1)
    center(panel,450)
def text():
    editor=Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR,left_margin=20,top_margin=16,right_margin=20)
    buf=editor.get_buffer()
    path=None
    def load(p):
        nonlocal path
        try:
            if p.stat().st_size>4000000:raise ValueError('Файл больше 4 МБ')
            data=p.read_text()
        except (ValueError,OSError) as e:message(str(e));return
        buf.set_text(data);buf.set_modified(False);path=p;message(p.name)
    def save(p):
        nonlocal path
        try:Gio.File.new_for_path(str(p)).replace_contents(buf.get_text(*buf.get_bounds(),True).encode(),None,True,Gio.FileCreateFlags.NONE,None)
        except GLib.Error as e:message(e.message);return
        path=p;buf.set_modified(False);message('Сохранено · '+p.name)
    def guard(*args):
        if not buf.get_modified():return False
        dlg=Gtk.MessageDialog(transient_for=win,modal=True,text='Закрыть без сохранения?')
        dlg.add_buttons('Назад',0,'Закрыть',1)
        result=dlg.run();dlg.destroy();return result!=1
    win.connect('delete-event',guard)
    bar.add(button('Открыть',lambda:guard() or filechooser('Открыть',Gtk.FileChooserAction.OPEN,load)))
    bar.add(button('Сохранить',lambda:save(path) if path else filechooser('Сохранить',Gtk.FileChooserAction.SAVE,save),'accent'))
    scroll(body,editor)
    if arg:load(arg)
def term(argv=None):
    gi.require_version('Vte','2.91')
    from gi.repository import Vte
    v=Vte.Terminal()
    v.set_font(Pango.FontDescription.from_string('Monospace 13'))
    fill(body,v)
    v.spawn_async(Vte.PtyFlags.DEFAULT,str(HOME),argv or ['/bin/bash','-l'],None,GLib.SpawnFlags.DEFAULT,None,None,-1,None,None,None)
    v.connect('child-exited',lambda *_:win.destroy())
    bar.add(button('Копировать',v.copy_clipboard))
    bar.add(button('Вставить',v.paste_clipboard))
    v.grab_focus()
def monitor():
    rows=box(True,5)
    scroll(body,rows)
    def read():
        memory={k:int(v.split()[0]) for k,v in (a.split(':') for a in Path('/proc/meminfo').read_text().splitlines())}
        procs=[]
        for p in Path('/proc').glob('[0-9]*'):
            try:procs.append((int((p/'statm').read_text().split()[1])*os.sysconf('SC_PAGE_SIZE'),p.name,(p/'comm').read_text().strip()))
            except (OSError,ValueError,IndexError):pass
        return memory,sorted(procs,reverse=True)[:45]
    def show(data):
        mem,procs=data
        message('Свободно %.1f ГБ ОЗУ   ·   %.1f ГБ на диске'%(mem['MemAvailable']/1048576,shutil.disk_usage(HOME).free/2**30))
        clear(rows)
        for rss,pid,name in procs:
            row=card(False);fill(row,label(name));row.add(label('PID '+pid+'     %.1f МБ'%(rss/2**20),'sub'));rows.add(row)
        render()
    def refresh():async_call(read,show)
    bar.add(button('Обновить',refresh));refresh()
images={'.png','.jpg','.jpeg','.webp','.bmp'}
songs={'.mp3','.ogg','.wav','.flac','.m4a','.opus'}
def files():
    rows=box(True,5);sc=scroll(body,rows)
    here=HOME
    def visit(p):
        nonlocal here
        try:
            if p.is_dir():
                entries=sorted((x for x in p.iterdir() if not x.name.startswith('.')),key=lambda x:(not x.is_dir(),x.name.casefold()))
            else:
                kind='photos' if p.suffix.lower() in images else 'music' if p.suffix.lower() in songs else 'text' if p.suffix.lower() in {'.py','.txt','.log','.md','.json','.csv','.qml','.sh'} else None
                if kind:run('foxapp',kind,str(p))
                else:Gio.AppInfo.launch_default_for_uri(p.as_uri(),None)
                return
        except Exception as e:message(str(e));return
        here=p;message(str(p).replace(str(HOME),'~',1));clear(rows)
        if not entries:rows.add(label('Здесь пока пусто','sub',.5))
        for f in entries:
            line=box()
            fill(line,button(f.name,lambda f=f:visit(f),icon='folder' if f.is_dir() else 'text-x-generic'))
            try:
                if f.is_file():line.add(label(('%.1f МБ'%(f.stat().st_size/1048576)) if f.stat().st_size>1048576 else ('%d КБ'%math.ceil(f.stat().st_size/1024)),'sub'))
            except OSError:pass
            rows.add(line)
        sc.get_vadjustment().set_value(0);render()
    def newfolder():
        dlg=Gtk.Dialog(title='Новая папка',transient_for=win,modal=True)
        dlg.add_buttons('Назад',0,'Создать',1)
        e=inputbox('Название');dlg.get_content_area().add(e);dlg.show_all()
        if dlg.run()==1 and e.get_text() and '/' not in e.get_text():
            try:(here/e.get_text()).mkdir();visit(here)
            except OSError as err:message(str(err))
        dlg.destroy()
    bar.add(button('',lambda:visit(here.parent),icon='go-up'))
    bar.add(button('',lambda:visit(HOME),icon='go-home'))
    bar.add(button('Загрузки',lambda:visit(Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD) or HOME/'Downloads'))))
    bar.add(button('Снимки',lambda:visit(SHOTS)))
    bar.add(button('',newfolder,icon='folder-new'))
    SHOTS.mkdir(parents=True,exist_ok=True)
    visit(HOME)
def photos():
    current=None
    library=[]
    pix=None
    preview=Gtk.Image()
    def copy(share):
        if pix is None:return
        cb=Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        cb.set_image(pix)
        message('Скопировано')
        if share:GLib.timeout_add(180,lambda:(run('foxlaunch','telegram'),False)[1])
    def fit(_,rect):
        if pix and rect.width>10 and rect.height>10:
            k=min(rect.width/pix.get_width(),rect.height/pix.get_height(),1)
            preview.set_from_pixbuf(pix.scale_simple(max(1,int(k*pix.get_width())),max(1,int(k*pix.get_height())),GdkPixbuf.InterpType.BILINEAR))
    def openpic(p):
        nonlocal pix,current,preview
        try:pix=GdkPixbuf.Pixbuf.new_from_file(str(p)).apply_embedded_orientation()
        except GLib.Error as e:message(e.message);return
        current=p;clear(body);clear(actions)
        preview=Gtk.Image()
        actions.add(button('Все',overview))
        if len(library)>1 and p in library:
            for step,icon in [(-1,'go-previous'),(1,'go-next')]:
                actions.add(button('',lambda step=step:openpic(library[(library.index(p)+step)%len(library)]),icon=icon))
        actions.add(button('Копировать',lambda:copy(False)))
        actions.add(button('В Telegram',lambda:copy(True),'accent'))
        message('');preview.clear()
        area=Gtk.Overlay()
        area.add(Gtk.DrawingArea())
        area.add_overlay(preview)
        area.connect('size-allocate',fit);fill(body,area)
        body.add(label('Telegram   ·   выберите чат и нажмите «Вставить» на клавиатуре','sub',.5))
        render()
    def overview(shots=False):
        clear(actions);clear(body)
        actions.add(button('',lambda:run('foxlaunch','fox-camera'),icon='camera-photo'))
        actions.add(button('Все фото',overview,'accent' if not shots else ''))
        actions.add(button('Снимки',lambda:overview(True),'accent' if shots else ''))
        flow=Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE,min_children_per_line=1,max_children_per_line=6,homogeneous=True)
        scroll(body,flow)
        def collect():
            return sorted((f for f in (SHOTS if shots else PICTURES).rglob('*') if f.suffix.lower() in images and f.is_file()),key=lambda f:f.stat().st_mtime,reverse=True)
        def populate(items):
            if not flow.get_parent():return
            library[:]=items;message(str(len(items))+' фото')
            if not items:flow.add(label('Нет изображений','sub',.5))
            it=iter(items)
            def add():
                if not flow.get_parent():return False
                p=next(it,None)
                if not p:return False
                try:thumb=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(p),188,140,True)
                except GLib.Error:return True
                b=Gtk.Button();b.add(Gtk.Image.new_from_pixbuf(thumb));b.connect('clicked',lambda *_:openpic(p))
                flow.add(b);b.show_all();return True
            GLib.idle_add(add);render()
        async_call(collect,populate);render()
    actions=box();bar.add(actions)
    if arg:openpic(arg)
    else:overview()
def gst():
    gi.require_version('Gst','1.0')
    from gi.repository import Gst
    Gst.init(None);return Gst
def camera():
    Gst=gst()
    area=Gtk.Overlay();area.add(Gtk.DrawingArea());fill(body,area)
    picture=Gtk.Image();area.add_overlay(picture)
    pipe=None;pix=None
    def paint():
        if not pix:picture.clear();return
        r=area.get_allocation();k=min(r.width/pix.get_width(),r.height/pix.get_height(),1)
        picture.set_from_pixbuf(pix.scale_simple(max(1,int(pix.get_width()*k)),max(1,int(pix.get_height()*k)),GdkPixbuf.InterpType.BILINEAR))
    def stop(*a):
        nonlocal pipe,pix
        if pipe:pipe.get_bus().remove_signal_watch();pipe.set_state(Gst.State.NULL)
        pipe=None;pix=None;shoot.set_sensitive(False);paint()
    def capture():
        if not pix:return
        dest=PICTURES/'Камера';dest.mkdir(parents=True,exist_ok=True)
        try:pix.savev(str(dest/('Fox-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.jpg')),'jpeg',['quality'],['95']);message('Сохранено в галерее')
        except GLib.Error as e:message(e.message)
    def start(*a):
        nonlocal pipe
        stop()
        if not win.is_active():return
        devices=[p for p in Path('/dev').glob('video*') if re.fullmatch('video[0-9]+',p.name)]
        if not devices:
            prompt.set_text('Камера недоступна\nПодключите камеру V4L2 и нажмите «Проверить»');return
        prompt.set_text('');message('Подключение…')
        pipe=Gst.parse_launch('v4l2src device='+str(devices[0])+' ! decodebin ! videoconvert ! videoscale ! video/x-raw,width=960,pixel-aspect-ratio=1/1 ! gdkpixbufsink name=preview post-messages=true sync=false')
        def event(bus,m):
            nonlocal pix
            if not pipe or pipe.get_bus()!=bus:return
            if m.type==Gst.MessageType.ERROR:stop();prompt.set_text(m.parse_error()[0].message)
            if m.type==Gst.MessageType.ELEMENT and m.get_structure() and m.get_structure().has_field('pixbuf'):
                if not pix:message('Камера активна')
                pix=m.get_structure().get_value('pixbuf');paint();shoot.set_sensitive(True)
        bus=pipe.get_bus();bus.add_signal_watch();bus.connect('message',event)
        pipe.set_state(Gst.State.PLAYING)
    prompt=label('','heading',.5);body.add(prompt)
    shoot=button('Снять',capture,'accent','camera-photo');shoot.set_sensitive(False);body.add(shoot)
    bar.add(button('Проверить',start))
    bar.add(button('Галерея',lambda:run('foxlaunch','fox-photos')))
    win.connect('notify::is-active',start);win.connect('destroy',stop)
def music():
    Gst=gst()
    player=Gst.ElementFactory.make('playbin')
    player.set_property('flags',2)
    queue=[arg] if arg else []
    index=0
    top=card();body.add(top)
    track=label('Выберите композицию','heading',.5);top.add(track)
    controls=box();top.add(controls)
    rows=box(True);scroll(body,rows)
    def play(i):
        nonlocal index
        if not queue:return
        index=i%len(queue);p=queue[index]
        player.set_state(Gst.State.NULL);player.set_property('uri',p.as_uri())
        track.set_text(p.stem);player.set_state(Gst.State.PLAYING)
    def toggle():
        state=player.get_state(0)[1]
        if state==Gst.State.NULL:play(index)
        else:player.set_state(Gst.State.PAUSED if state==Gst.State.PLAYING else Gst.State.PLAYING)
    def select(p):
        if p not in queue:queue.append(p)
        play(queue.index(p))
    def event(bus,m):
        if m.type==Gst.MessageType.EOS:play(index+1)
        if m.type==Gst.MessageType.ERROR:message(m.parse_error()[0].message);player.set_state(Gst.State.NULL)
    bus=player.get_bus();bus.add_signal_watch();bus.connect('message',event)
    win.connect('destroy',lambda *_:player.set_state(Gst.State.NULL))
    for name,fn in [('skip-backward',lambda:play(index-1)),('playback-start',toggle),('skip-forward',lambda:play(index+1))]:
        fill(controls,button('',fn,icon='media-'+name))
    bar.add(button('Открыть',lambda:filechooser('Музыка',Gtk.FileChooserAction.OPEN,select)))
    def load(paths):
        for p in paths:
            if p not in queue:queue.append(p)
            rows.add(button(p.stem,lambda p=p:select(p),icon='audio-x-generic'))
        render()
    async_call(lambda:sorted(f for f in MUSIC.rglob('*') if f.suffix.lower() in songs),load)
    if arg:play(0)
    import signal
    for sig,fn in [(signal.SIGUSR1,toggle),(signal.SIGUSR2,lambda:play(index+1)),(signal.SIGHUP,lambda:play(index-1))]:
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT,sig,lambda f=fn:(f(),True)[1])
def network():
    rows=box(True,6);scroll(body,rows)
    def refresh():
        message('Поиск сетей…')
        def get():
            return sp.check_output(['nmcli','-t','--escape','no','-f','IN-USE,SIGNAL,SSID','dev','wifi','list'],text=True,timeout=16)
        def show(data):
            clear(rows);seen=set()
            for item in data.splitlines():
                active,strength,name=item.split(':',2)
                if not name or name in seen:continue
                seen.add(name)
                rows.add(button(name+'    '+strength+'%',lambda n=name:connect(n),'accent' if active else '', 'network-wireless'))
            message('Выберите сеть' if seen else 'Нет сетей');render()
        async_call(get,show)
    def connect(name):
        clear(rows);rows.add(label(name,'heading'))
        pw=inputbox('Пароль для новой сети');pw.set_visibility(False);rows.add(pw)
        def join():
            secret=pw.get_text()
            def worker():
                # nmcli reads the secret from stdin rather than process arguments.
                return sp.run(['nmcli','--ask','-w','20','dev','wifi','connect',name],input=secret+'\n',stdout=sp.DEVNULL,stderr=sp.DEVNULL,text=True,timeout=24).returncode
            message('Подключение…');async_call(worker,lambda rc:message('Ошибка подключения') if rc else refresh())
        rows.add(button('Подключиться',join,'accent'));render()
    def radio(on):async_call(lambda:sp.check_call(['nmcli','radio','wifi',on]),lambda _:refresh())
    bar.add(button('Мои сети',lambda:run('foxapp','devices','wifi')))
    bar.add(button('Вкл.',lambda:radio('on')));bar.add(button('Выкл.',lambda:radio('off')))
    bar.add(button('Обновить',refresh));refresh()
def store():
    query=inputbox('Имя пакета APT');body.add(query)
    rows=box(True);scroll(body,rows)
    def search(*a):
        q=query.get_text().strip().lower()
        if not re.fullmatch('[a-z0-9][a-z0-9+.-]{1,50}',q):message('Введите имя пакета');return
        message('Поиск…')
        def lookup():
            import apt
            cache=apt.Cache()
            keys=sorted((k for k in cache.keys() if q in k),key=lambda k:(not k.startswith(q),len(k)))[:40]
            return [(k,cache[k].candidate.version,cache[k].is_installed) for k in keys if cache[k].candidate]
        def show(results):
            clear(rows);message('Найдено: '+str(len(results)))
            for k,v,installed in results:
                row=card(False);fill(row,label(k));row.add(label(v,'sub'))
                if installed:row.add(label('Установлено','sub'))
                else:row.add(button('Установить',lambda k=k:install(k),'accent'))
                rows.add(row)
            render()
        async_call(lookup,show)
    def install(k):
        if not re.fullmatch('[a-z0-9][a-z0-9+.-]+',k):return
        dlg=Gtk.MessageDialog(transient_for=win,modal=True,text='Установить '+k+' и зависимости из APT?')
        dlg.add_buttons('Отмена',0,'Продолжить',1)
        choice=dlg.run();dlg.destroy()
        if choice:
            clear(body)
            term(['/bin/bash','-c','sudo apt-get --no-remove install "$1"; read -p "Enter"','foxstore',k])
            render()
    query.connect('activate',search);bar.add(button('Найти',search,'accent'))
def updates():
    panel=box(True,14);center(panel,640)
    panel.add(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(str(ROOT/'icons/updates.svg'),92,92,True)))
    panel.add(label('FoxOS Pad 1.1','hero',.5))
    version=label('FoxUI   ·   ARM64','sub',.5);panel.add(version)
    details=card()
    status=label('Проверяем GitHub…','heading');details.add(status)
    progress=Gtk.Spinner();details.add(progress)
    panel.add(details)
    actions=box();panel.add(actions)
    history=box(True,10);panel.add(history)
    def update(mode):
        clear(actions);progress.start()
        status.set_text({'--check':'Проверяем GitHub…','--apply':'Установка…','--rollback':'Возвращаем предыдущую версию…'}[mode])
        def call():
            try:
                r=sp.run([str(ROOT/'scripts/foxupdate'),mode],capture_output=True,text=True)
                if r.returncode:return dict(error=r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'Ошибка проверки')
                return json.loads(r.stdout)
            except Exception as e:return dict(error=str(e))
        def show(result):
            progress.stop();clear(history)
            ver=(ROOT/'foxui-version').read_text().strip() if (ROOT/'foxui-version').exists() else '—'
            version.set_text('FoxUI '+ver+'   ·   ARM64')
            if 'error' in result:
                status.set_text('Не удалось завершить операцию')
                history.add(label(result['error'],'sub'))
            elif result.get('newer'):
                status.set_text('Доступна FoxUI '+result['available'])
                fill(actions,button('Установить',lambda:update('--apply'),'accent'))
            elif mode!='--check':
                try:
                    watcher=int((Path(os.environ['XDG_RUNTIME_DIR'])/'foxshell-watch.pid').read_text())
                    active=b'foxdesk' in Path(f'/proc/{watcher}/cmdline').read_bytes()
                except (OSError,ValueError,KeyError):active=False
                # Ensure session-level migration (helpers/Sway reload) runs after update.
                try:
                    sp.Popen([str(ROOT/'scripts/foxdesk'),'migrate'],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
                except Exception:
                    pass
                status.set_text('Готово. Оболочка и службы обновляются автоматически' if active else 'Готово. Перезапустите сеанс FoxUI')
                if not active:history.add(label('Для применения фоновых служб перезапустите сеанс FoxUI.','sub'))
            else:status.set_text('Установлена актуальная версия')
            fill(actions,button('Проверить снова',lambda:update('--check')))
            if (HOME/'.local/state/foxui/previous').is_file():
                fill(actions,button('Откатить',lambda:update('--rollback')))
            history.add(label('История изменений','heading'))
            for note in result.get('history',[]):
                l=Gtk.Label(label=str(note),wrap=True,xalign=0);l.set_name('sub');history.add(l)
            render()
        async_call(call,show)
    update('--check')
def devices():
    from devices import build
    build(bar,body,box,fill,card,label,button,scroll,clear,message,render)
{'devices':devices,'updates':updates,'store':store,'music':music,'camera':camera,'network':network,'photos':photos,'files':files,'term':term,'text':text,'monitor':monitor,'calc':calc,'clock':clock}[app]()
render()
body.set_opacity(0)
begin=time.monotonic()
def entrance():
    t=min(1,(time.monotonic()-begin)/.28)
    body.set_opacity(1-(1-t)**3)
    body.set_margin_top(round(16*(1-t)**3))
    return t<1
GLib.timeout_add(16,entrance)
Gtk.main()
