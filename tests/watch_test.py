"""Exercise the real watcher with a temporary shell and a simulated Sway socket."""
import os,fcntl,signal,shutil,sys,subprocess,tempfile,time,unittest
from pathlib import Path

class Watch(unittest.TestCase):
    def test_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            ipc=home/'sway.sock'
            ipc.touch()
            (home/'scripts').mkdir()
            (home/'bin').mkdir()
            script=home/'scripts/foxdesk'
            shutil.copy(Path(__file__).resolve().parents[1]/'scripts/foxdesk',script)
            shell=home/'bin/foxshell'
            shell.write_text('#!/bin/sh\necho $$ >> "$HOME/starts"\nexec sleep 60\n')
            shell.chmod(0o755)
            version=home/'foxui-version'
            version.write_text('3.3.1')
            env=dict(os.environ,HOME=tmp,XDG_RUNTIME_DIR=tmp,SWAYSOCK=str(ipc))
            def starts():
                log=home/'starts'
                return log.read_text().splitlines() if log.exists() else []
            def expect(count):
                for _ in range(60):
                    if len(starts())>=count:break
                    time.sleep(.05)
                self.assertEqual(len(starts()),count)
            command=[sys.executable,"-c","import sys,runpy,pathlib; pathlib.Path.is_socket=pathlib.Path.exists; sys.argv.pop(0); runpy.run_path(sys.argv[0])",str(script),"watch"]
            proc=subprocess.Popen(command,env=env)
            try:
                expect(1)
                subprocess.run(command,env=env,timeout=2,check=True)
                state=home/'.local/state/foxui'
                with (state/'lock').open('a') as lock:
                    fcntl.flock(lock,fcntl.LOCK_EX)
                    version.write_text('3.3.2')
                    time.sleep(1.2)
                    expect(1)
                    (state/'pending').touch()
                time.sleep(1.2)
                expect(1)
                (state/'pending').unlink()
                expect(2)
                os.kill(int(starts()[-1]),signal.SIGTERM)
                expect(3)
                version.write_text('3.3.1')
                expect(4)
            finally:
                ipc.unlink()
                self.assertEqual(proc.wait(timeout=5),0)

if __name__=='__main__':unittest.main()
