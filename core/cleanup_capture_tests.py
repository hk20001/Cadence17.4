from pathlib import Path
import psutil
if any((p.info['name'] or '').lower()=='capture.exe' for p in psutil.process_iter(['name'])):raise RuntimeError('Capture active, no cleanup.')
for p in psutil.process_iter(['name']):
 if (p.info['name'] or '').lower()!='pspiceexplorersrvr.exe':continue
 try:
  home=Path(p.environ().get('HOME',''))
  if home.parent.parent!=Path('C:/CadenceZH/work/tests') or not home.parent.name.startswith('capture-') or home.name!='profile':continue
  print('release private test server only',p.pid,home)
  p.terminate();p.wait(timeout=4)
 except psutil.NoSuchProcess:pass
