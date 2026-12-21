from pathlib import Path
import ast
root=Path(__file__).resolve().parent
names=ast.literal_eval(next(line[5:] for line in (root/'native.py').read_text().splitlines() if line.startswith('APPS=')))
for app,title in names.items():
    (root/('fox-'+app+'.desktop')).write_text(f"""[Desktop Entry]
Name={title}
Type=Application
Exec=/home/ubuntu/FoxOS/scripts/foxapp {app}
Icon=/home/ubuntu/FoxOS/icons/{app}.svg
Terminal=false
Categories=Utility;
""")
