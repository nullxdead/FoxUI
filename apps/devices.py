"""Touch controls for the current user's hardware and display policy."""
import sys,os,subprocess as sp,signal,re,json,threading
from pathlib import Path
from gi.repository import Gtk,GLib,Gdk

import hashlib,hmac,tempfile,time,fcntl

def keyboards(base=Path('/sys/class/input')):
    """Match actual evdev typing devices, excluding power keys and Wayland IMs."""
    result=set()
    for dev in base.glob('event*/device'):
        try:
            # The last Linux capability word contains A, Z, Enter and Space.
            bits=int((dev/'capabilities/key').read_text().split()[-1],16)
            if not all(bits & (1<<key) for key in (30,44,28,57)):continue
            result.add(tuple(int((dev/'id'/part).read_text(),16) for part in ('vendor','product')))
        except (OSError,ValueError,IndexError):continue
    return result

def pin_key(name):
    if name.startswith('KP_'):name=name[3:]
    if name in tuple('0123456789'):return name
    return {'BackSpace':'⌫','Escape':'Назад'}.get(name)

def send_pin(grid,name):
    key=pin_key(name)
    if key is not None:grid.input_pin(None,key)
    return True

class ScreenPin:
    def __init__(self,folder):
        self.path=folder/'screen-pin'
        self.delay=folder/'screen-delay'

    def enabled(self):
        return os.path.lexists(self.path)

    @staticmethod
    def derive(code,salt):
        return hashlib.scrypt(code.encode('ascii'),salt=salt,n=16384,r=8,p=1,dklen=32)

    def save(self,code):
        if not re.fullmatch('[0-9]{6}',code):raise ValueError('PIN')
        salt=os.urandom(16)
        with tempfile.NamedTemporaryFile(dir=self.path.parent,delete=False) as f:
            f.write(salt+self.derive(code,salt))
            f.flush()
            os.fsync(f.fileno())
        os.replace(f.name,self.path)

    def verify(self,code):
        with self.delay.open('a+') as state:
            fcntl.flock(state,fcntl.LOCK_EX)
            state.seek(0)
            count,until=json.loads(state.read() or '[0,0]')
            if time.time()<until:return False
            data=self.path.read_bytes()
            ok=len(data)==48 and hmac.compare_digest(self.derive(code,data[:16]),data[16:])
            count=0 if ok else count+1
            state.truncate(0)
            json.dump([count,time.time()+30 if count>=5 else 0],state)
            return ok

def keypad(prompt,submit,cancel):
    grid=Gtk.Grid(column_spacing=10,row_spacing=10,halign=Gtk.Align.CENTER)
    grid.set_margin_top(10); grid.set_margin_bottom(10)
    title=Gtk.Label(label=prompt)
    title.set_margin_bottom(6)
    dots=Gtk.Label()
    dots.set_margin_bottom(10)
    grid.attach(title,0,0,3,1)
    grid.attach(dots,0,1,3,1)
    code=''
    def press(_,key):
        nonlocal code
        if key=='Назад':
            code=''
            cancel()
            return
        code=code[:-1] if key=='⌫' else code+key
        if len(code)==6:
            value,code=code,''
            try:result=submit(value)
            except (OSError,ValueError):result='Ошибка чтения или записи PIN'
            if result is None:return
            title.set_text(result)
        dots.set_text('  '.join('●'*len(code)+'○'*(6-len(code))))
    for i,key in enumerate([*'123456789','Назад','0','⌫']):
        b=Gtk.Button(label=key)
        b.set_size_request(92,58)
        b.connect('clicked',press,key)
        grid.attach(b,i%3,2+i//3,1,1)
    press(None,'⌫')
    grid.input_pin=press
    return grid

def configure_pin(parent,pin,remove):
    dialog=Gtk.Dialog(title='Код блокировки',transient_for=parent,modal=True)
    dialog.set_border_width(18)
    previous=pin.path.read_bytes() if pin.enabled() else None
    stage='old' if previous is not None else 'new'
    first=''
    def finish():dialog.response(Gtk.ResponseType.CANCEL)
    def submit(value):
        nonlocal first,stage
        if (pin.path.read_bytes() if pin.enabled() else None)!=previous:
            return 'PIN изменён. Закройте окно'
        if stage=='old':
            if not pin.verify(value):return 'Неверный PIN или пауза 30 с'
            if remove:
                pin.path.unlink()
                return finish()
            stage='new'
            return 'Введите новый PIN'
        if stage=='new':
            first=value
            stage='repeat'
            return 'Повторите PIN'
        if value!=first:
            stage='new'
            return 'Не совпадает. Введите новый PIN'
        pin.save(value)
        finish()
    grid=keypad('Текущий PIN' if previous is not None else 'Новый PIN из 6 цифр',submit,finish)
    dialog.get_content_area().add(grid)
    dialog.connect('key-press-event',lambda _,event:send_pin(grid,Gdk.keyval_name(event.keyval) or ''))
    dialog.show_all()
    dialog.run()
    dialog.destroy()

def build(bar,body,box,fill,card,label,button,scroll,clear,message,render):
    settings=Path.home()/'.config/foxos'
    settings.mkdir(parents=True,exist_ok=True)
    rows=box(True);scroll(body,rows)
    selector=Gtk.ComboBoxText()
    pages=['Экран и блокировка','Bluetooth','Звук','Батарея','Сохранённые сети']
    for title in pages:selector.append_text(title)
    bar.add(selector)
    generation=0
    def command(*args,limit=10):
        proc=sp.run(args,env=dict(os.environ,LC_ALL='C'),text=True,capture_output=True,timeout=limit)
        if proc.returncode or 'Failed to ' in proc.stdout:raise RuntimeError((proc.stderr or proc.stdout or 'Команда не выполнена').strip()[:130])
        return proc.stdout
    def work(task,done):
        token=generation
        def thread():
            try:value=task()
            except Exception as err:
                GLib.idle_add(lambda text=str(err):message(text) if token==generation else False)
                return
            GLib.idle_add(lambda:(done(value),False)[1] if token==generation else False)
        threading.Thread(target=thread,daemon=True).start()
    def action(*args):
        message('Выполняется…')
        work(lambda:command(*args,limit=28),lambda _:refresh())
    def add(title,value):
        r=card(False);fill(r,label(title));r.add(label(value,'sub'));rows.add(r)
    def display():
        pin=ScreenPin(settings)
        def change(remove=False):
            configure_pin(body.get_toplevel(),pin,remove)
            refresh()
        rows.add(label('Экран блокировки','heading'))
        rows.add(button('Изменить PIN' if pin.enabled() else 'Задать PIN',change,'accent'))
        if pin.enabled():rows.add(button('Отключить PIN',lambda:change(True)))
        rows.add(label('PIN защищает экран FoxUI. Системный пароль Ubuntu не меняется.','sub'))
        def option(name,title):
            flag=settings/name
            def toggle():
                if flag.exists():flag.unlink()
                else:flag.touch()
                refresh()
            rows.add(button(title+('  ·  Выкл' if flag.exists() else '  ·  Вкл'),toggle))
        option('silent-unlock','Звук разблокировки')
        option('no-motion','Анимация разблокировки')
        rows.add(label('Физическая клавиатура','heading'))
        rows.add(label(('Подключена' if keyboards() else 'Не обнаружена')+'  ·  Alt + Shift    EN / RU / UA','sub'))
        option('keep-touch-keyboard','Скрывать экранную при подключении')
        dest=settings/'idle'
        selected=dest.read_text().strip() if dest.exists() else '300'
        rows.add(label('Блокировать экран при бездействии','heading'))
        def save(t):
            dest.write_text(str(t))
            pid=int((Path(os.environ['XDG_RUNTIME_DIR'])/'fox-guard.pid').read_text())
            if pid>1 and b'/framework/guard.py' in Path('/proc/%d/cmdline'%pid).read_bytes():os.kill(pid,signal.SIGHUP)
            refresh()
        for sec,text in [(30,'30 секунд'),(60,'1 минута'),(120,'2 минуты'),(300,'5 минут'),(600,'10 минут'),(1800,'30 минут'),(0,'Никогда')]:
            rows.add(button(text,lambda s=sec:save(s),'accent' if selected==str(sec) else ''))
    def bluetooth():
        def scan():
            message('Поиск устройств…')
            work(lambda:sp.run(['bluetoothctl','--timeout','7','scan','on'],timeout=12,capture_output=True),lambda _:refresh())
        def state():
            powered='Powered: yes' in command('bluetoothctl','show')
            return powered,command('bluetoothctl','devices'),command('bluetoothctl','devices','Connected') if powered else '',command('bluetoothctl','devices','Paired') if powered else ''
        def ready(data):
            enabled,devices,connected,paired=data
            r=box();rows.add(r)
            fill(r,button('Выключить Bluetooth' if enabled else 'Включить Bluetooth',lambda:action('bluetoothctl','power','off' if enabled else 'on'),'accent'))
            if enabled:fill(r,button('Найти устройства',scan))
            def connect(mac):
                if mac in connected:return action('bluetoothctl','disconnect',mac)
                def pair():
                    if mac not in paired:command('bluetoothctl','--timeout','20','pair',mac,limit=25)
                    return command('bluetoothctl','connect',mac,limit=20)
                message('Подключение…');work(pair,lambda _:refresh())
            for m in re.finditer(r'^Device ([0-9A-F:]{17}) (.+)$',devices,re.M):
                addr,name=m.groups()
                if not enabled:continue
                r=card(False);rows.add(r);fill(r,label(name))
                r.add(button('Отключить' if addr in connected else 'Подключить' if addr in paired else 'Сопряжение',lambda mac=addr:connect(mac)))
            render()
        work(state,ready)
    def audio():
        def show(raw):
            for line in raw.partition('Sinks:')[2].split('Sources:')[0].splitlines():
                m=re.search(r'(\*?)\s*(\d+)\. (.+?)(?:\s+\[vol:.*)?$',line)
                if not m:continue
                active,index,name=m.groups()
                rows.add(button(name,lambda i=index:action('wpctl','set-default',i),'accent' if active else '','audio-speakers'))
            if not rows.get_children():message('Нет доступных устройств')
            render()
        work(lambda:command('wpctl','status'),show)
    def battery():
        b=Path('/sys/class/power_supply/battery')
        for name,title,unit,ratio in [('capacity','Заряд','%',1),('cycle_count','Циклы','',1),('temp','Температура','°C',10),('current_now','Ток','мА',1000),('voltage_now','Напряжение','В',1000000),('charge_full','Полная ёмкость','мА·ч',1000),('charge_full_design','Проектная ёмкость','мА·ч',1000),('charge_counter','Оставшийся заряд','мА·ч',1000)]:
            try:add(title,('%g'%(int((b/name).read_text())/ratio))+' '+unit)
            except (OSError,ValueError):pass
    def networks():
        def ready(data):
            for line in data.splitlines():
                parts=line.split(':',2)
                if len(parts)!=3 or parts[1]!='802-11-wireless':continue
                uuid,_,name=parts
                r=card(False);rows.add(r);fill(r,label(name.replace('\\:',':')))
                r.add(button('Подключиться',lambda uid=uuid:action('nmcli','connection','up','uuid',uid)))
                def forget(uid=uuid):
                    dlg=Gtk.MessageDialog(transient_for=body.get_toplevel(),modal=True,text='Забыть сеть и удалить её пароль?')
                    dlg.add_buttons('Отмена',0,'Забыть',1);answer=dlg.run();dlg.destroy()
                    if answer:action('nmcli','connection','delete','uuid',uid)
                r.add(button('Забыть',forget))
            rows.add(button('Доступные сети',lambda:sp.Popen(['foxlaunch','fox-network']),'accent'))
            render()
        work(lambda:command('nmcli','-t','-f','UUID,TYPE,NAME','connection','show'),ready)
    def refresh(*args):
        nonlocal generation
        generation+=1;clear(rows);message('')
        [display,bluetooth,audio,battery,networks][selector.get_active()]()
        render()
    bar.add(button('Обновить',refresh));selector.connect('changed',refresh)
    selector.set_active({'bluetooth':1,'audio':2,'battery':3,'wifi':4}.get(sys.argv[2],0) if len(sys.argv)>2 else 0)
