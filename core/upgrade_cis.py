"""Upgrade current 16.6 add-on menu resources without disturbing any other installed resources."""
from spice166 import *
import psutil,shutil
sys.path.insert(0,str(home))
import manage
def idle():
 assert not any((p.info['name'] or '').casefold()=='capture.exe' for p in psutil.process_iter(['name'])),'Capture is open. Not changing binaries.'
idle()
with manage.lock():
 archive=home/'package.zip'
 check=home/'package.sha256'
 old=archive.read_bytes()
 oldhash=check.read_bytes()
 assert sha(old)==oldhash.decode('ascii')
 previous=dst/'package-v2.zip'
 if not previous.exists():previous.write_bytes(old)
 assert previous.read_bytes()==old
 temp=dst/'package-cis.zip'
 with zipfile.ZipFile(archive) as z:
  m=json.loads(z.read('manifest.json'))
  cfg=m['versions']['166']['files']
  assert sha(target.read_bytes())==original and sha(spice.read_bytes())==cfg[rel]['zh']
  assert 'tools/capture/orpicis.dll' not in cfg
  new={original:target.read_bytes()}
  cfg['tools/capture/orpicis.dll']={'before':original,'en':original}
  for mode in ['zh','bilingual']:
   for prefix,name in [('cis','tools/capture/orpicis.dll'),('spice',rel)]:
    f=dst/(prefix+'-'+mode+'.dll')
    b=f.read_bytes()
    new[sha(b)]=b
    cfg[name][mode]=sha(b)
  with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as out:
   for key in z.namelist():
    if key!='manifest.json':out.writestr(key,z.read(key))
   out.writestr('manifest.json',json.dumps(m,separators=(',',':')).encode())
   for k,b in new.items():out.writestr(k,b)
 with zipfile.ZipFile(temp) as test:assert test.testzip() is None
 fresh=temp.read_bytes()
 src1,src2=target.read_bytes(),spice.read_bytes()
 dst1,dst2=(dst/'cis-zh.dll').read_bytes(),(dst/'spice-zh.dll').read_bytes()
 done=[]
 try:
  idle()
  for path,olddata,data in [(target,src1,dst1),(spice,src2,dst2),(archive,old,fresh),(check,oldhash,sha(fresh).encode('ascii'))]:
   manage.atomic(path,olddata,data)
   done.append((path,olddata,data))
   assert path.read_bytes()==data
  manage.execute(archive,['166','174'])
 except BaseException:
  for path,a,b in reversed(done):manage.atomic(path,b,a)
  raise
