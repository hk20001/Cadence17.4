from pathlib import Path
import hashlib,os,zipfile,json,shutil
here=Path(__file__).resolve().parent
home=here.parents[1]
archive=home/'package.zip'
def sha(b):return hashlib.sha256(b).hexdigest()
tmp=home/'v2.tmp'
rel='tools/pcb/bin/consmgr.dll'
before=(Path('C:/Cadence/SPB_16.6')/rel).read_bytes()
assert sha(before)=='103b88e6ce01c1e3c82c40714cf6bdf4f935ff2f0ffa42d0f0a1cea2b8ec2a2c'
after=(here/'cm16-out/consmgr.dll').read_bytes()
assert sha(after)=='1ce7ecac5450ac04c428d36c4502c93d41a39ddabbf0104dc3589c25b5719a6a'
assert sha(archive.read_bytes())==(home/'package.sha256').read_text('ascii')
with zipfile.ZipFile(archive) as orig,zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as out:
 manifest=json.loads(orig.read('manifest.json'))
 cfg=manifest['versions']['166']['files']
 assert rel not in cfg
 for name in orig.namelist():
  if name!='manifest.json':out.writestr(name,orig.read(name))
 out.writestr(sha(before),before)
 out.writestr(sha(after),after)
 cfg[rel]={'zh':sha(after),'bilingual':sha(after),'en':sha(before),'before':sha(before)}
 out.writestr('manifest.json',json.dumps(manifest,separators=(',',':')).encode('utf8'))
with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
shutil.copy2(archive,here/'v1.zip')
os.replace(tmp,archive)
(home/'package.sha256').write_text(sha(archive.read_bytes()),encoding='ascii')
print('ready')
