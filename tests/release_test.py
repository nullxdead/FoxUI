"""Run with /usr/bin/python3 on a GTK 3 host. No display or device needed."""
import hashlib,json,os,subprocess,sys,tempfile,unittest,runpy
from pathlib import Path
from unittest.mock import patch
import gi
gi.require_version('Gtk','3.0')
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'apps'))
from devices import ScreenPin

class Release(unittest.TestCase):
    def test_physical_keys(self):
        from devices import keyboards,send_pin
        from types import SimpleNamespace
        from gi.repository import Gdk
        typed=[]
        pad=SimpleNamespace(input_pin=lambda _,key:typed.append(key))
        for key in (Gdk.KEY_0,Gdk.KEY_KP_5,Gdk.KEY_BackSpace,Gdk.KEY_a,Gdk.KEY_Escape):
            send_pin(pad,Gdk.keyval_name(key))
        self.assertEqual(typed,['0','5','⌫','Назад'])
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)
            dev=base/'event12/device'
            (dev/'capabilities').mkdir(parents=True)
            (dev/'id').mkdir()
            (dev/'id/vendor').write_text('046d')
            (dev/'id/product').write_text('c31c')
            keys=dev/'capabilities/key'
            keys.write_text('8000 10000000000000 0')
            self.assertFalse(keyboards(base))
            keys.write_text('1 '+format(sum(1<<n for n in (30,44,28,57)),'x'))
            self.assertEqual(keyboards(base),{(0x046d,0xc31c)})
            keys.unlink()
            self.assertFalse(keyboards(base))

    def test_pin(self):
        with tempfile.TemporaryDirectory() as folder:
            pin=ScreenPin(Path(folder))
            self.assertFalse(pin.enabled())
            with self.assertRaises(ValueError):pin.save('12345')
            pin.save('012345')
            self.assertEqual(pin.path.stat().st_mode&0o777,0o600)
            self.assertTrue(pin.verify('012345'))
            for _ in range(5):self.assertFalse(pin.verify('000000'))
            self.assertFalse(ScreenPin(Path(folder)).verify('012345'))
            with patch('time.time',return_value=2**36):
                self.assertTrue(pin.verify('012345'))
                pin.save('654321')
                self.assertFalse(pin.verify('012345'))
                self.assertTrue(pin.verify('654321'))
                pin.path.write_bytes(b'incomplete')
                self.assertFalse(pin.verify('654321'))

    def test_setup(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder)
            apps=home/'.local/share/applications'
            apps.mkdir(parents=True)
            (apps/'vesktop.desktop').write_text('previous')
            (apps/'other.desktop').write_text('keep')
            mock=home/'flatpak'
            mock.write_text("""#!/bin/sh
case "$1" in
info) test -f "$HOME/installed";;
remote-add) exit 0;;
install) echo yes >>"$HOME/installed";;
*) exit 2;;
esac
""")
            mock.chmod(0o755)
            for _ in range(2):
                subprocess.run([root/'scripts/foxlaunch','--provision'],env=dict(HOME=folder,PATH=folder),check=True)
            self.assertEqual((home/'installed').read_text(),'yes\n')
            self.assertEqual((home/'.local/state/foxui/vesktop.desktop').read_text(),'previous')
            self.assertEqual((apps/'other.desktop').read_text(),'keep')
            self.assertEqual(len(list(apps.glob('foxui-*.desktop'))),2)

    def test_manifest(self):
        updater=runpy.run_path(str(root/'scripts/foxupdate'))
        m=json.loads((root/'version.json').read_text())
        self.assertEqual(m['version'],(root/'foxui-version').read_text().strip())
        self.assertEqual(set(m['files']),updater['ALLOWED'])
        for path,digest in m['files'].items():
            data=(root/path).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),digest,path)
            if path.endswith('.py') or data.startswith(b'#!/usr/bin/python3'):compile(data,path,'exec')

if __name__=='__main__':unittest.main()
