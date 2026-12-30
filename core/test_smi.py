import os,sys,json,subprocess,psutil,hashlib
from pathlib import Path
core=Path(__file__).resolve().parent
home=core.parents[1]
sys.path.insert(0,str(home))
import manage as mg
base=core.parent/'legacy2'
def clear():
 for p in psutil.process_iter(['name','exe']):
  if (p.info['name'] or '').casefold() in ('allegro.exe','pad_designer.exe','consmgr.exe'):
   assert p.info['exe'] and not Path(p.info['exe']).is_relative_to(mg.ROOTS['166']),'16.6 busy'
with mg.lock():
 clear()
 updates=[]
 for item in json.loads((base/'manifest.json').read_text('utf8')):
  rel=item['path']
  if Path(rel).name not in {'spmhge.xml','spmhac.xml','spmhsl.xml'}: continue
  path=mg.resource(mg.ROOTS['166'],rel)
  original=path.read_bytes()
  translated=(base/'out/166'/rel).read_bytes()
  assert mg.sha(original)==item['sha256_before'] and mg.sha(translated)==item['sha256_after']
  updates.append((path,original,translated))
 assert len(updates)==3
 done=[]
 try:
  for p,a,b in updates:
   clear()
   mg.atomic(p,a,b)
   done.append((p,a,b))
  for cmd in sys.argv[1:]:
   clear()
   subprocess.run([sys.executable,'-B',str(core/'context_run.py'),'166',cmd,'pick','0','306','207'],check=True,timeout=60)
 finally:
  for p,a,b in reversed(done):
   mg.atomic(p,b,a)
   assert p.read_bytes()==a
  print('Restored originals')
