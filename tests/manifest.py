"""Regenerate user payload hashes. Retain pinned runtime hashes on source-only hosts."""
import hashlib,json,runpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
allowed=runpy.run_path(str(root/'scripts/foxupdate'))['ALLOWED']
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
path=root/'version.json'
m=json.loads(path.read_text())
m['version']=(root/'foxui-version').read_text().strip()
if (root/'bin').is_dir():
    m['runtime']={f:sha('bin/'+f) for f in ('foxshell','foxim','foxidle','foxkeys')}
m['files']={p:sha(p) for p in sorted(allowed)}
icons={str(p.relative_to(root)) for p in (root/'icons').rglob('*.svg')}
m['extra_files']={p:sha(p) for p in sorted(icons-allowed)}
path.write_text(json.dumps(m,indent=2,ensure_ascii=False)+'\n')
