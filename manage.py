"""Local CadenceZH language manager for these two installed builds only."""
from pathlib import Path
import sys,os,hashlib,json,zipfile,argparse,tempfile,msvcrt,ctypes as C,stat
from contextlib import contextmanager
import faces
ROOT=Path(__file__).resolve().parent
ROOTS={'174':Path('E:/cadence17.4/SPB_17.4'),'166':Path('C:/Cadence/SPB_16.6')}
MODES={'zh':'中文优先','bilingual':'中英双语','en':'英文','before':'安装前'}
def sha(b):return hashlib.sha256(b).hexdigest() if b is not None else None
def get(path):
 try:return path.read_bytes()
 except FileNotFoundError:return None
def verify(path,token):
 if sha(get(path))!=token:raise ValueError('校验不一致，请保留现场检查 '+str(path))
def atomic(path,previous,target,*,previous_hash=None,target_hash=None):
 """Replace one managed file while checking the current file and staged data.

 The optional hashes let the caller reuse the manifest and plan results.  The
 default path keeps the original three-argument API used by the QA helpers.
 """
 if target==previous:return
 if previous_hash is None:previous_hash=sha(previous)
 if target is not None and target_hash is None:target_hash=sha(target)
 stage=None
 try:
  if target is not None:
   with tempfile.NamedTemporaryFile(dir=path.parent,prefix='.czh-',delete=False) as fp:
    stage=Path(fp.name)
    fp.write(target)
    fp.flush()
   verify(stage,target_hash)
  verify(path,previous_hash)
  if target is None:path.unlink()
  elif previous is None:os.rename(stage,path)
  else:os.replace(stage,path)
 finally:
  if stage:stage.unlink(missing_ok=True)
@contextmanager
def lock():
 with (ROOT/'apply.lock').open('a+b') as fp:
  fp.seek(0)
  try:msvcrt.locking(fp.fileno(),msvcrt.LK_NBLCK,1)
  except OSError:raise RuntimeError('另一项语言操作仍在执行，请稍后再试。')
  try:yield
  finally:
   fp.seek(0)
   msvcrt.locking(fp.fileno(),msvcrt.LK_UNLCK,1)
def resource(root,rel,checked=None):
 p=root/rel
 if '..' in Path(rel).parts or Path(rel).is_absolute() or not p.is_relative_to(root):raise ValueError(rel)
 # Check every component through the trusted root.  A junction higher than the
 # immediate parent can otherwise redirect an apparently safe write elsewhere.
 if checked is None:checked=set()
 f=p
 while True:
  key=str(f).casefold()
  if key not in checked:
   try:s=f.lstat()
   except FileNotFoundError:pass
   else:
    if s.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:raise ValueError('保留链接，停止覆盖 '+str(f))
   checked.add(key)
  if f==root:break
  parent=f.parent
  if parent==f:break
  f=parent
 return p
def plan(cat,selected,target,roots):
 changes=[];errors=[];modes={};checked=set()
 for v in selected:
  cfg=cat['versions'][v]
  root=roots[v]
  if not root.is_dir() or Path(cfg['root'])!=ROOTS[v]:raise ValueError('找不到受支持的安装目录 '+str(root))
  if target not in ('before','en'):
   for base,kind in [(ROOT,'dependencies'),(root,'source')]:
    for f,h in cfg[kind].items():
     path=resource(base,f,checked)
     if sha(get(path))!=h:errors.append(str(path))
  possible=set(MODES)
  for rel,entries in cfg['files'].items():
   path=resource(root,rel,checked)
   current=sha(get(path))
   choices={k for k,t in entries.items() if current==t}
   if not choices:errors.append(str(path))
   possible &= choices
   if target and entries[target]!=current:
    changes.append((path,current,entries[target]))
  mode=next(iter(possible)) if len(possible)==1 else None
  modes[v]=mode
  print(v[:2]+'.'+v[2]+'  ·  '+MODES.get(mode,'部分资源未同步')+'  ·  已核对 '+str(len(cfg['files']))+' 项')
 if errors:raise ValueError('有 '+str(len(errors))+' 项文件发生外部变化，已停止，未覆盖。\n'+'\n'.join(errors[:4]))
 if target is None and not all(modes.values()):raise ValueError('检测到不同语言的文件，请重新应用所需模式。')
 # Process binary resources first, activate the menu entry last.
 changes.sort(key=lambda row:0 if row[0].suffix.lower() in ('.ocx','.exe','.dll') else (2 if row[0].suffix in ('.ilinit','.env') else 1))
 return changes,modes
def fontops(cat,op):
 for entry in cat['fonts']:
  rel='resources/fonts/'+entry['file']
  faces.action(ROOT/rel,entry['family'],op,cat['versions']['174']['dependencies'][rel])
def execute(archive,selected,mode=None,roots=ROOTS,manage_fonts=True):
 with zipfile.ZipFile(archive) as z:
  cat=json.loads(z.read('manifest.json'))
  if cat['format']!=1:raise ValueError('语言包格式不兼容')
  updates,current=plan(cat,selected,mode,roots)
  usefonts=manage_fonts and '174' in selected
  if not mode:
   if usefonts and current['174'] in ('zh','bilingual'):fontops(cat,'check')
   print('检查通过。已打开的窗口不会随设置改变。')
   return
  changed=[]
  blobs={}
  validated=set()
  def blob(name):
   if name not in blobs:blobs[name]=z.read(name)
   return blobs[name]
  try:
   if usefonts and mode in ('zh','bilingual'):fontops(cat,'apply')
   for path,h,required in updates:
    prev=get(path)
    if sha(prev)!=h:raise ValueError('操作期间文件发生变化 '+str(path))
    data=blob(required) if required else None
    if required not in validated:
     if sha(data)!=required:raise ValueError('语言包数据损坏 '+str(path))
     validated.add(required)
    atomic(path,prev,data,previous_hash=h,target_hash=required)
    changed.append((path,prev,data))
    verify(path,required)
   if usefonts and mode in ('before','en'):fontops(cat,'before')
   if usefonts and mode in ('zh','bilingual'):fontops(cat,'check')
  except BaseException:
   for path,prev,data in reversed(changed):
    try:
     if sha(get(path))!=sha(data):raise ValueError('文件已改变')
     atomic(path,data,prev)
     verify(path,sha(prev))
    except Exception as e:print('未能自动还原 '+str(path)+' '+str(e))
   if usefonts:
    try:
     if current.get('174') in ('zh','bilingual'):fontops(cat,'apply')
     elif current.get('174') in ('before','en'):fontops(cat,'before')
    except Exception as e:print('字体状态需复核 '+str(e))
   raise
  print('已应用「'+MODES[mode]+'」，变更 '+str(len(changed))+' 项，写入后校验通过。请从原入口重新打开软件。')
def main():
 if hasattr(sys.stdout,'reconfigure'):sys.stdout.reconfigure(encoding='utf-8')
 p=argparse.ArgumentParser()
 p.add_argument('action',choices=['check','apply'])
 p.add_argument('--version',choices=['174','166','both'],default='both')
 p.add_argument('--mode',choices=MODES)
 args=p.parse_args()
 if (args.action=='apply')!=bool(args.mode):p.error('请指定正确的操作和语言模式')
 archive=ROOT/'package.zip'
 verify(archive,(ROOT/'package.sha256').read_text('ascii').strip())
 with lock():execute(archive,list(ROOTS) if args.version=='both' else [args.version],args.mode)
if __name__=='__main__':
 try:main()
 except PermissionError as e:
  print('文件正在使用或没有写入权限，请保存并退出所选版本后重试。\n'+str(e));sys.exit(2)
 except Exception as e:print('操作未完成。'+str(e));sys.exit(1)
