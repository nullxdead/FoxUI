from pathlib import Path
import hashlib
p=Path('/usr/local/sbin/tb330fu-touchd')
assert hashlib.sha256(p.read_bytes()).hexdigest()=='9a6137339b39425bae23f87d61f0a9325c91684aebd56f9062a62acf5ccb8909'
s=p.read_text().replace('["pgrep", "-x", "gnome-shell"]','["pgrep", "-u", "ubuntu", "-x", "gnome-shell|sway"]').replace('gnome-shell did not start','no compositor started')
compile(s,str(p),'exec')
print(s,end='')
