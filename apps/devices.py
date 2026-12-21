"""Touch controls for the current user's hardware and display policy."""
import sys,os,subprocess as sp,signal,re,json,threading
from pathlib import Path
from gi.repository import Gtk,GLib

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
        dest=settings/'idle'
        selected=dest.read_text().strip() if dest.exists() else '300'
        rows.add(label('Выключать экран при бездействии','heading'))
        def save(t):
            dest.write_text(str(t))
            pid=int((Path(os.environ['XDG_RUNTIME_DIR'])/'fox-guard.pid').read_text())
            if pid>1 and b'/framework/guard.py' in Path('/proc/%d/cmdline'%pid).read_bytes():os.kill(pid,signal.SIGHUP)
            refresh()
        for sec,text in [(30,'30 секунд'),(60,'1 минута'),(120,'2 минуты'),(300,'5 минут'),(600,'10 минут'),(1800,'30 минут'),(0,'Никогда')]:
            rows.add(button(text,lambda s=sec:save(s),'accent' if selected==str(sec) else ''))
        rows.add(label('Кнопка питания включает экран. Свайп вверх открывает сеанс без пароля.','sub'))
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
