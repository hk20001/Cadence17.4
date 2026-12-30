from pathlib import Path
import zipfile,hashlib,sys,json
home=Path(__file__).resolve().parents[2]
def sha(b):return hashlib.sha256(b).hexdigest()
def items():
 for name in ['CadenceZH.exe','manage.py','faces.py','package.zip','package.sha256','report.html','使用说明.txt']:
  yield home/name
 for name in ['resources','runtime','evidence']:
  for p in sorted((home/name).rglob('*')):
   if p.is_file() and '__pycache__' not in p.parts:yield p
archive=home/'CadenceZH-17.4-16.6-本机恢复包.zip'
with zipfile.ZipFile(home/'package.zip') as z:
 assert sha((home/'package.zip').read_bytes())==(home/'package.sha256').read_text('ascii').strip()
 m=json.loads(z.read('manifest.json'))
 assert z.testzip() is None
 for k,cfg in m['versions'].items():
  assert all(sha((home/p).read_bytes())==h for p,h in cfg['dependencies'].items())
  for name,row in cfg['files'].items():
   for h in set(row.values())-{None}:assert sha(z.read(h))==h
 assert {v:len(cfg['files']) for v,cfg in m['versions'].items()}=={'174':1394,'166':1333}
with zipfile.ZipFile(archive.with_suffix('.tmp'),'w',zipfile.ZIP_DEFLATED,compresslevel=6) as out:
 for p in items():out.write(p,p.relative_to(home))
with zipfile.ZipFile(archive.with_suffix('.tmp')) as check:
 assert check.testzip() is None
 for name in check.namelist():
  assert (home/name).read_bytes()==check.read(name)
 print('archive contents verified',len(check.namelist()))
archive.with_suffix('.tmp').replace(archive)
archive.with_suffix('.sha256').write_text(sha(archive.read_bytes())+'  '+archive.name+'\n',encoding='utf8')
print(archive,archive.stat().st_size)
