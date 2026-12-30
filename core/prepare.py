"""Build version-locked, reversible local language snapshots. Run before deployment."""
import hashlib, sys, re, json, shutil, zipfile, os
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from html import unescape
from themes import sheets,fonts
import dict17
here=Path(__file__).resolve().parent
work=here.parent
home=work.parent
sys.path.insert(0,str(work/'forms/qa'))
from install_plan import audit,ROOTS
root16=Path('C:/Cadence166ZH')
root17=Path('C:/Cadence174ZH')
ref=home/'baseline'
initial=json.loads((ref/'snapshot.json').read_text('utf-8-sig'))
old16={Path(x['rel']).name:x for x in json.loads((root16/'原版备份/manifest.json').read_text('utf-8-sig'))['files']}
old17=json.loads((root17/'capture-originals/manifest.json').read_text('utf8'))
cap=json.loads((work/'capture/manifest.json').read_text('utf8'))
meta=json.loads((work/'forms/qa/out/manifest.json').read_text('utf8'))
def digest(data):
 return hashlib.sha256(data).hexdigest() if data!=None else None
def checked(path,h):
 raw=path.read_bytes()
 if digest(raw)!=h.lower():raise ValueError('hash changed: '+str(path))
 return raw
def backup(v,rel):
 path=ref/v/rel
 live=ROOTS[v]/rel
 data=checked(path,initial[str(live)])
 assert data==live.read_bytes(),live
 return data
def menu_xml(data,eng,expect):
 labels=lambda t:[n for sec in t.findall('orPrmMenu') for n in sec.findall('.//menuItem/label')]
 a=ET.fromstring(data)
 b=ET.fromstring(eng)
 pairs={}
 count=0
 for n,src in zip(labels(a),labels(b),strict=True):
  if n.text==src.text:continue
  suffix=' ('+src.text+')'
  assert n.text.endswith(suffix),(n.text,src.text)
  title=n.text[:-len(suffix)]
  if '_' in src.text:title+=' (_'+src.text.split('_',1)[1][0]+')'
  if src.text.endswith('...') and not title.endswith('...'):title+='...'
  pairs[n.text]=title
  count+=1
  n.text=title
 assert count==expect,(expect,count)
 def replace(m):
  key=unescape(m[1])
  return '<label>'+escape(pairs[key])+'</label>' if key in pairs else m[0]
 result=re.sub(r'<label>([^<]*)</label>',replace,data.decode('utf8')).encode('utf8')
 assert ET.tostring(a)==ET.tostring(ET.fromstring(result))
 return result
def build():
 dict17.build()
 cat={'format':1,'versions':{},'fonts':[]}
 blob={}
 def pack(data):
  token=digest(data)
  if token:blob[token]=data
  return token
 for v,root in ROOTS.items():
  ver=v[:2]+'.'+v[2]
  cfg=cat['versions'][v]={'root':str(root),'files':{},'dependencies':{},'source':{}}
  def add(rel,before,en,zh,bi=None):
   path=root/rel
   assert path.is_relative_to(root) and rel not in cfg['files']
   assert (path.read_bytes() if path.exists() else None)==before,path
   cfg['files'][rel]={'before':pack(before),'en':pack(en),'zh':pack(zh),'bilingual':pack(zh if bi==None else bi)}
  def dep(path):
   cfg['dependencies'][path.relative_to(home).as_posix()]=digest(path.read_bytes())
  # Add missing site forms, preserve pre-existing site overlays byte for byte for both Chinese modes.
  planned,stats=audit(v)
  assert len(planned)==stats['new'] and stats['already_current']==0 and not stats['preserved_changed_or_removed_since_build']
  for src,path in planned.items():
   rel=path.relative_to(root).as_posix()
   add(rel,None,None,src.read_bytes())
   cfg['source']['share/pcb/text/forms/'+src.name]=meta[v]['files'][src.name]['source']
  for name in stats['preserve']:
   rel='share/local/pcb/forms/'+name
   previous=backup(v,rel)
   en=(root17/'form-originals/niparams.form').read_bytes() if name=='niparams.form' else None
   add(rel,previous,en,previous)
  for mode in ('zh','bilingual'):
   src=work/'menus'/ver/mode/'skill'/('ascii.il' if v=='166' else 'menu.il')
   dest=home/'resources'/v/mode/'menu.il'
   dest.parent.mkdir(exist_ok=True,parents=True)
   shutil.copy2(src,dest)
   dep(dest)
   if v=='174':dep(dest.parent/'dict/customdict_zh.qm')
  init='share/local/pcb/skill/allegro.ilinit'
  def hook(mode):
   name=(home/'resources'/v/mode/'menu.il').as_posix()
   return ('; CadenceZH '+ver+' - menu rebuild only\r\nwhen(axlVersion(\'version) == '+ver+' && isFile("'+name+'")\r\n  errset(load("'+name+'") t)\r\n)\r\n').encode('ascii')
  add(init,backup(v,init),None,hook('zh'),hook('bilingual'))
  if v=='166':
   for name,row in old16.items():
    if not name.endswith('.men'):continue
    rel=Path(row['rel']).as_posix()
    original=checked(root16/'原版备份'/name,row['original'])
    add(rel,backup(v,rel),original,original)
   if (here/'cm-final.mcf').is_file():
    rel='share/pcb/consmgr/consmgr.mcf'
    base=backup(v,rel)
    data=(here/'cm-final.mcf').read_bytes()
    split=lambda s:re.sub(rb'^([ \t]*\((?:ColumnHeader|Column)\s+)"[^"\r\n]*"',rb'\1""',s,flags=re.M)
    assert split(base)==split(data) and base!=data
    add(rel,base,base,data)
  else:
   for rel,plain,styled in sheets('zh'):
    first=backup(v,rel)
    original=root17/('form-originals/allegro.qss' if rel.endswith('allegro.qss') else 'constraint-originals/'+(Path(rel).parent.name+'-' if rel.endswith('cmgr.qss') else '')+Path(rel).name)
    assert plain==original.read_bytes(),(rel,len(plain),original.stat().st_size)
    dual=next(y for k,x,y in sheets('bilingual') if k==rel)
    add(rel,first,plain,styled,dual)
   def site(mode):
    return ('# CadenceZH 17.4 UI translation\r\nset intl_enabled = zh\r\nset intl_customdict_path = '+(home/'resources'/v/mode).as_posix()+'\r\n').encode('ascii')
   add('share/local/pcb/site.env',None,None,site('zh'),site('bilingual'))
   cfg['source']['share/i18n/dict/allegrodict_zh.qm']=digest((root/'share/i18n/dict/allegrodict_zh.qm').read_bytes())
   for key,info in fonts.items():
    file=info['file']
    font=here/'fonts'/file
    dest=home/'resources/fonts'/file
    dest.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(font,dest)
    dep(dest)
    cat['fonts'].append({'family':info['family'],'file':file})
  for rec in cap:
   rel=rec['path']
   if rec['version']!=v or rel.lower().endswith('capture.exe'):continue
   first=checked(root/rel,rec['sha256_before'])
   new=checked(work/'capture/out'/v/rel,rec['sha256_after'])
   eng=first
   if rel.endswith('.xml'):
    assert first==backup(v,rel)
    if v=='174':
     variant=rel.split('/')[2]
     eng=checked(root17/'capture-originals'/(variant+'.xml'),old17[variant]['original'])
     ct=old17[variant]['captions']
    else:
     eng=checked(root16/'原版备份/OrCAD_Capture.xml',old16['OrCAD_Capture.xml']['original'])
     ct=479
    add(rel,first,eng,menu_xml(new,eng,ct),new)
   else:
    assert rec['status']=='NotSigned'
    if rel.endswith('/orpxllite.ocx'):eng=checked(root16/'CaptureNetlist166/original/orpxllite.ocx','a6b5dda17b6a4e727e0747385dec47aa7037eceda785b8338ba706b03eda29fd')
    add(rel,first,eng,new)
  print(v,len(cfg['files']),len(cfg['dependencies']),len(cfg['source']),flush=True)
 tmp=home/'package.new'
 with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
  z.writestr('manifest.json',json.dumps(cat,ensure_ascii=False,separators=(',',':')).encode())
  for h,data in blob.items():z.writestr(h,data)
 with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
 print('package',tmp.stat().st_size,'bytes',len(blob),'resources')
 os.replace(tmp,home/'package.zip')
 (home/'package.sha256').write_text(digest((home/'package.zip').read_bytes()),encoding='ascii')
 shutil.copyfile(here/'faces.py',home/'faces.py')
if __name__=='__main__':build()
