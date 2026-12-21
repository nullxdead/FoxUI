from pathlib import Path
from importlib.machinery import SourceFileLoader
from tempfile import TemporaryDirectory
import unittest
u=SourceFileLoader('updater',str(Path(__file__).resolve().parents[1]/'scripts/foxupdate')).load_module()
class Update(unittest.TestCase):
    def test_restore(self):
        with TemporaryDirectory() as d:
            u.ROOT=Path(d).resolve()
            u.STATE=u.ROOT/'state';u.STATE.mkdir()
            p=u.ROOT/'framework/status.py';p.parent.mkdir();p.write_text('old=True')
            u.smoke=lambda:1/0
            with self.assertRaises(ZeroDivisionError):u.install({'framework/status.py':b'old=False'},'3.1.0')
            self.assertEqual(p.read_text(),'old=True')
            with self.assertRaises(ValueError):u.install({'framework/status.py':b'old=False'},'3.1.0')
            u.blocked('3.1.0').unlink()
            u.smoke=lambda:None
            u.install({'framework/status.py':b'old=False'},'3.1.0')
            self.assertEqual(u.local(),'3.1.0')
            u.recover('previous')
            self.assertEqual(p.read_text(),'old=True')
            self.assertFalse((u.ROOT/'foxui-version').exists())
            with self.assertRaises(ValueError):u.path('../escape.py')
            p.unlink();p.symlink_to('/tmp')
            with self.assertRaises(ValueError):u.path('framework/status.py')
if __name__=='__main__':unittest.main()
