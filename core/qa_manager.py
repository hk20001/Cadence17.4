"""Verify switch, idempotence, rollback and conflict handling on a disposable local tree."""
from pathlib import Path
import json,sys,tempfile,zipfile
base=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(base))
import manage as manager
def go():
 with tempfile.TemporaryDirectory(prefix='cadence-language-qa-',dir=base/'work/tests') as folder:
  roots={v:Path(folder)/v for v in manager.ROOTS}
  pack=base/'package.zip'
  with zipfile.ZipFile(pack) as z:
   cfg=json.loads(z.read('manifest.json'))['versions']
   for v,r in roots.items():
    for rel,info in cfg[v]['files'].items():
     dest=r/rel
     dest.parent.mkdir(parents=True,exist_ok=True)
     if info['before']:dest.write_bytes(z.read(info['before']))
    for rel,token in cfg[v]['source'].items():
     dest=r/rel
     dest.parent.mkdir(parents=True,exist_ok=True)
     dest.write_bytes((manager.ROOTS[v]/rel).read_bytes())
  def run(mode,versions=['174','166']):
   manager.execute(pack,versions,mode,roots,False)
  def expect(mode,versions=['174','166']):
   for v in versions:
    for rel,info in cfg[v]['files'].items():
     assert manager.sha(manager.get(roots[v]/rel))==info[mode],rel
  old=manager.atomic
  left=[17]
  def fail(*args,**kwargs):
   left[0]-=1
   if not left[0]:raise OSError('test rollback')
   old(*args,**kwargs)
  manager.atomic=fail
  try:run('zh')
  except OSError as exc:assert str(exc)=='test rollback'
  else:raise AssertionError()
  manager.atomic=old
  expect('before')
  print('PASS rollback',flush=True)
  run('zh')
  expect('zh')
  run('zh')
  run('bilingual',['166'])
  expect('bilingual',['166'])
  expect('zh',['174'])
  probe=roots['174']/'share/local/pcb/skill/allegro.ilinit'
  previous=probe.read_bytes()
  probe.write_bytes(b'; user extension')
  try:run('en')
  except ValueError:pass
  else:raise AssertionError()
  assert probe.read_bytes()==b'; user extension'
  probe.write_bytes(previous)
  expect('bilingual',['166'])
  print('PASS conflict',flush=True)
  for mode in ['bilingual','en','before']:
   run(mode)
   expect(mode)
  print('PASS all 4 modes, version isolation, idempotence, and byte-accurate restore.',flush=True)
if __name__=='__main__':go()
