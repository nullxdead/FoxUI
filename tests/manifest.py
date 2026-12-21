"""Create the public data-only manifest after building the target runtime."""
import hashlib, json, runpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
allowed=runpy.run_path(str(root/'scripts/foxupdate'))['ALLOWED']
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
manifest={'version':(root/'foxui-version').read_text().strip(),
'history':['3.3.2  ·  Физическая клавиатура, Alt+Shift (EN/RU/UA), ввод PIN и индикатор языка. Перезапустите сеанс FoxUI.','3.3.1  ·  Автоперезапуск оболочки после обновления и сбоя. При первой установке перезапустите сеанс FoxUI.','3.3.0  ·  PIN, анимация и звук разблокировки. Встроенный FoxBoot, автоустановка Vesktop с Vencord и новые ярлыки.','3.1.0  ·  Единая клавиатура, фиксированная навигация, свайп для разблокировки, FoxBoot и управление устройствами.','3.0  ·  Предварительная сборка FoxUI для FoxOS Pad.'],
'runtime':{f:sha('bin/'+f) for f in ('foxshell','foxim','foxidle','foxkeys')},
'files':{p:sha(p) for p in sorted(allowed)}}
(root/'version.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
