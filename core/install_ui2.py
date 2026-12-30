"""Apply localized resource update atomically, preserving prior backup modes."""
import sys,os,re,json,hashlib,psutil,zipfile,shutil,io
from pathlib import Path
from xml.etree import ElementTree as ET
core=Path(__file__).resolve().parent
work=core.parent
home=work.parent
sys.path[:0]=[str(home),str(work/'padqa')]
import manage as mg, qm
ui=work/'right2'
source=ui/'output'
back=ui/'previous'
def safe():
 busy=[(p.pid,p.info['name']) for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower() in {'allegro.exe','consmgr.exe','pad_designer.exe','padstack_editor.exe','cadencezh.exe','allegro_free_viewer.exe','apd.exe','allegro_sip.exe'}]
 assert not busy,('Open PCB application',busy)
def fields(l):
 return re.findall(r'%(?:[0-9.+\-*]*[hlL]*[a-zA-Z]|[0-9]+|%)',l)
def stage():
 prev=home/'package.zip'
 check=home/'package.sha256'
 old=prev.read_bytes()
 oldtoken=check.read_bytes()
 assert mg.sha(old)==oldtoken.decode('ascii').strip()=='16e46e9b80c9e79a6cec22dfff588e7c39412011e183205cace1cd062f0f49e5'
 back.mkdir(exist_ok=True)
 goal=[]
 added={}
 def raw(b):
  h=mg.sha(b)
  added[h]=b
  return h
 with zipfile.ZipFile(prev) as z:
  m=json.loads(z.read('manifest.json'))
  vers=m['versions']
  assert mg.plan(m,['174','166'],None,mg.ROOTS)[1]=={'174':'zh','166':'zh'}
  patches=json.loads((work/'options2/patch/manifest.json').read_text('utf8'))
  for version,group in patches.items():
   assert len(group)==5
   for f,rec in group.items():
    rel='share/local/pcb/forms/'+f
    dest=mg.resource(mg.ROOTS[version],rel)
    saved=vers[version]['files'][rel]
    orig=dest.read_bytes()
    data=(work/'options2/patch'/version/f).read_bytes()
    assert mg.sha(orig)==saved['zh']==saved['bilingual']==rec['original'] and raw(data)==rec['updated']
    test=bytearray(orig)
    for start,cmd,en,zh in sorted(rec['edits'],reverse=True):
     before=en.encode('gbk'); after=zh.encode('gbk')
     assert test[start:start+len(before)]==before and fields(en)==fields(zh)
     test[start:start+len(before)]=after
    assert bytes(test)==data
    saved['zh']=saved['bilingual']=raw(data)
    goal.append((dest,orig,data))
  small=work/'legacy2/extra'
  rows=json.loads((small/'manifest.json').read_text('utf8'))
  assert len(rows)==14 and sum(q['count'] for q in rows)==767
  for rec in rows:
   rel=rec['path']
   assert re.fullmatch('share/pcb/text/spmh[a-z0-9]+[.]xml|share/pcb/consmgr/consmgr[.]tip',rel)
   dest=mg.resource(mg.ROOTS['166'],rel)
   assert rel not in vers['166']['files']
   original=dest.read_bytes()
   data=(small/'out/166'/rel).read_bytes()
   assert raw(data)==rec['sha256_after'] and raw(original)==rec['sha256_before']
   if rel.endswith('.xml'):
    a=ET.fromstring(original)
    b=ET.fromstring(data)
    count=0
    for x,y in zip(a.iter('Desc'),b.iter('Desc'),strict=True):
     if x.text!=y.text:
      assert fields(x.text)==fields(y.text)
      count+=1
      y.text=x.text
    assert ET.tostring(a)==ET.tostring(b) and rec['count']==count
   else:assert len(data.decode('gbk').splitlines())==len(original.splitlines())==rec['count']
   vers['166']['files'][rel]={'zh':raw(data),'bilingual':raw(data),'before':raw(original),'en':raw(original)}
   goal.append((dest,original,data))
  for mode in ['zh','bilingual']:
   for fn in ['dict/customdict_zh.qm','custom.tsv']:
    rel='resources/174/'+mode+'/'+fn
    dest=mg.resource(home,rel)
    original=dest.read_bytes()
    data=(source/mode/fn).read_bytes()
    if fn.endswith('.qm'):
     d=vers['174']['dependencies']
     assert mg.sha(original)==d[rel]
     before={(a,b):c for a,b,c in qm.read(dest)}
     after={(a,b):c for a,b,c in qm.read(source/mode/fn)}
     assert before.keys()<=after.keys()
     delta=[(a,b,c) for (a,b),c in after.items() if before.get((a,b))!=c]
     assert len(delta)==len(json.loads((source/'new.json').read_text('utf8'))[mode])
     for a,b,c in delta:assert fields(b)==fields(c),(a,b,c)
     d[rel]=mg.sha(data)
    else:
     assert mg.sha(original)[:16] in {'95ea76e6dd777ae7','5ff053670e3ab4a4'}
    goal.append((dest,original,data))
  target=ui/'stage.zip'
  referenced=set(h for v in vers.values() for row in v['files'].values() for h in row.values() if h is not None)
  with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
   for h in sorted(referenced):
    b=added[h] if h in added else z.read(h)
    assert mg.sha(b)==h
    out.writestr(h,b)
   out.writestr('manifest.json',json.dumps(m,separators=(',',':')).encode('utf8'))
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None
  for v,c in vers.items():
   print(v,len(c['files']))
   assert len(c['files'])=={'174':1394,'166':1333}[v]
 new=target.read_bytes()
 goal.extend([(prev,old,new),(check,oldtoken,mg.sha(new).encode('ascii'))])
 audit=[]
 for i,(dest,a,b) in enumerate(goal):
  f=back/str(i)
  if not f.exists():f.write_bytes(a)
  assert f.read_bytes()==a
  audit.append([str(dest),mg.sha(a),mg.sha(b)])
 (back/'index.json').write_text(json.dumps(audit,indent=2),'utf8')
 recovery=next(home.glob('CadenceZH-17.4-16.6-*.zip'))
 oldrecovery=back/'before-recovery.zip'
 if not oldrecovery.exists():shutil.copyfile(recovery,oldrecovery)
 assert mg.sha(oldrecovery.read_bytes())==mg.sha(recovery.read_bytes())
 return goal
if __name__=='__main__':
 with mg.lock():
  updates=stage()
  print('Ready',len(updates),flush=True)
  if '--install' not in sys.argv:sys.exit()
  safe()
  done=[]
  try:
   for path,a,b in updates:
    safe()
    mg.atomic(path,a,b)
    done.append((path,a,b))
    assert path.read_bytes()==b
   mg.execute(home/'package.zip',['174','166'])
  except BaseException:
   for path,a,b in reversed(done):
    try:mg.atomic(path,b,a)
    except Exception as e:print('Rollback conflict',path,e)
   raise
  print('Installed and verified',len(done))
