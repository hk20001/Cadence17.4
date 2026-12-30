import psutil
from pathlib import Path
roots=[Path('C:/CadenceZH/work/tests'),Path('C:/CadenceZH/work/cmqa/tests')]
ended=[]
for p in psutil.process_iter(['name']):
 if (p.info['name'] or '').lower()!='productserver.exe':continue
 try:
  env=p.environ()
  home=Path(env.get('HOME','')).resolve()
  if home.parent not in roots or not (home/'probe.scr').exists() or Path(env.get('ALLEGRO_PCBENV',''))!=home/'pcbenv':continue
  if Path(p.exe()).resolve().parent not in (Path('C:/Cadence/SPB_16.6/tools/pcb/bin'),Path('E:/cadence17.4/SPB_17.4/tools/bin')):continue
  if p.parent() is not None:continue
  p.terminate()
  ended.append(p)
 except psutil.NoSuchProcess:pass
print('isolated probes only',len(ended),'remaining',len(psutil.wait_procs(ended,timeout=4)[1]))
