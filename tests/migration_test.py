"""Offline tests. Only a temporary tree is modified. ARM64 binaries are simulated."""
from importlib.machinery import SourceFileLoader
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json, subprocess, unittest, os, sys

ROOT=Path(__file__).resolve().parents[1]

class Migration(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest=Path(tmp.name)/'FoxOS'
        self.dest.mkdir()
        self.u=u=SourceFileLoader('migration_updater',str(ROOT/'scripts/foxupdate')).load_module()
        u.ROOT=self.dest
        u.STATE=self.dest.parent/'state'
        u.STATE.mkdir()
        self.m=json.loads((ROOT/'version.json').read_text())
        (self.dest/'bin').mkdir()
        for name in self.m['runtime']:
            f=self.dest/'bin'/name
            f.write_bytes(b'#!/bin/sh\ntest "$1" = --test\n')
            f.chmod(0o755)
            self.m['runtime'][name]=u.digest(f.read_bytes())
        (self.dest/'foxui-version').write_text('3.3.3\n')

    def apply(self):
        self.u.apply_manifest(json.dumps(self.m).encode(),lambda name:(ROOT/name).read_bytes())

    def test_manifest(self):
        for n,h in {**self.m['files'],**self.m['extra_files']}.items():
            self.assertEqual(self.u.digest((ROOT/n).read_bytes()),h,n)
        self.assertIn('scripts/foxdirect',self.m['files'])
        self.assertIn('scripts/foxupdate',self.m['files'])

    def test_corrupt(self):
        self.m['extra_files']['icons/web.svg']='0'*64
        with self.assertRaises(ValueError):self.apply()
        self.assertEqual(self.u.local(),'3.3.3')
        self.assertFalse(self.u.snapshots())

    def test_migration(self):
        if subprocess.run(['git','cat-file','-e','3953912^{commit}'],cwd=ROOT,stderr=subprocess.DEVNULL).returncode:
            self.skipTest('requires FoxUI git history')
        archive=subprocess.check_output(['git','archive','3953912'],cwd=ROOT)
        subprocess.run(['tar','-x','-C',self.dest],input=archive,check=True)
        def tree():
            return {p.relative_to(self.dest):(p.read_bytes(),p.stat().st_mode) for p in self.dest.rglob('*') if p.is_file()}
        before=tree()
        u=self.u
        with self.assertRaises(ValueError):u.require_offline()
        self.apply()
        self.assertEqual(u.local(),'3.6.1')
        for name in (*self.m['files'],*self.m['extra_files']):
            self.assertEqual((self.dest/name).read_bytes(),(ROOT/name).read_bytes())
        self.m['version']='3.6.2'
        del self.m['extra_files']['icons/web.svg']
        self.m['removed']=['icons/web.svg']
        self.apply()
        self.assertFalse((self.dest/'icons/web.svg').exists())
        u.rollback('3.6.1')
        self.assertTrue((self.dest/'icons/web.svg').exists())
        with patch.object(u,'require_offline'):
            u.rollback('3.3.3')
        self.assertEqual(tree(),before)
        self.assertTrue(u.blocked('3.6.1').exists())

    def test_interrupted(self):
        u=self.u
        dest=u.backup(['icons/web.svg','foxui-version'])
        (dest/'target').write_text('3.6.1')
        (u.STATE/'pending').write_text(dest.name)
        (self.dest/'icons').mkdir()
        (self.dest/'icons/web.svg').write_text('partial')
        u.recover('pending')
        self.assertFalse((self.dest/'icons/web.svg').exists())
        self.assertTrue(u.blocked('3.6.1').exists())
