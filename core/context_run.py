"""Session-limited integration check for Allegro context menus. No system keyboard or cursor input."""
from pathlib import Path
import os,sys,psutil,json,time,re,shutil
core=Path(__file__).resolve().parent
src=(core/'bench.py').read_text('utf8')
cap=(core/'capture_run.py').read_text('utf8')
exec(src[:src.index('base=Path')])
v,cmd=sys.argv[1:3]
assert v in ['174','166']
opts={'idle':'','move':'move','connect':'add connect','slide':'slide','shape':'shape add','delay':'delay tune','copy':'copy','delete':'delete'}
script=opts[cmd]
root=Path("E:/cadence17.4/SPB_17.4" if v=='174' else "C:/Cadence/SPB_16.6")
exe=root/('tools/bin/allegro.exe' if v=='174' else 'tools/pcb/bin/allegro.exe')
base=core.parent/'right2'
r=base/(v+'-'+cmd+'-'+str(os.getpid()))
r.mkdir(parents=True)
os.chdir(r)
home=r/'profile'
for new in [home/'pcbenv',home/'cdssetup',r/'appdata',r/'localappdata',r/'Temp']:new.mkdir(parents=True,exist_ok=True)
sample=r/('ctx'+str(os.getpid())+'.brd')
shutil.copyfile(root/'share/pcb/examples/board_design'/('Cadence_Demo.brd' if v=='174' else 'cds_routed.brd'),sample)
exec(cap[cap.index('dirs=['):cap.index('params=[')])
os.environ['PATH']=str(root/'tools/Qt/v5/64bit/bin')+';'+os.environ['PATH']
if os.getenv('TRIAL') and v=='174':
 trial=Path(os.environ['TRIAL']).resolve()
 assert trial.is_relative_to(core.parent)
 (home/'pcbenv/env').write_text('source $TELENV\nset intl_enabled = zh\nset intl_customdict_path = '+trial.as_posix()+'\n')
params=[str(exe),'-product','Allegro_performance',sample.name]
if script:
 (r/'probe.scr').write_text(script+'\n',encoding='ascii')
 params+=['-s','probe.scr']
exec(src[src.index('args=C.create_unicode_buffer'):src.index('try:\n    main=None')])
exec(cap[cap.index('def owner('):cap.index('def children(')])
print(r,flush=True)
def children_rect(h):
 results=[]
 @CALL
 def handle(x,_):
  if not owner(x) or not win(u,'IsWindowVisible',W.BOOL,P)(x):return True
  cl=C.create_unicode_buffer(256)
  win(u,'GetClassNameW',C.c_int,P,W.LPWSTR,C.c_int)(x,cl,256)
  rc=W.RECT()
  win(u,'GetWindowRect',W.BOOL,P,P)(x,C.byref(rc))
  if rc.right-rc.left>=200 and rc.bottom-rc.top>=115:
   results.append([x,cl.value,rc.left,rc.top,rc.right-rc.left,rc.bottom-rc.top])
  return True
 win(u,'EnumChildWindows',W.BOOL,P,CALL,P)(h,handle,None)
 return results
def popup(h,x,y):
 assert owner(h)
 post=win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)
 point=x+(y<<16)
 for msg,m in [(512,0),(516,2),(517,0)]:
  assert owner(h)
  post(h,msg,m,point)
  time.sleep(.13)
 time.sleep(1)
def inspect():
 accepted=False
 for i in range(70):
  wins=visible(windows())
  main=next((t for t in wins if sample.name.casefold() in t[1].casefold()),None)
  if main:break
  if not child.is_running():print('stopped',child.wait());return
  if v=='174' and not accepted and i>=9:
   for t in wins:
    if t[1]!='Allegro PCB Designer' or t[2]!='Qt5QWindowIcon' or t[5:7]!=(516,143):continue
    assert owner(t[0]) and sample.parent==r and sample.name.startswith('ctx')
    snap(t,'version')
    reference=base/'174-connect-1792/diag0.png'
    assert Image.open(reference).crop((45,37,490,92)).tobytes()==Image.open(r/'version.png').crop((45,37,490,92)).tobytes()
    point=332+(81<<16)
    for msg,mask in [(512,0),(513,1),(514,0)]:
     assert owner(t[0])
     win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(t[0],msg,mask,point)
     time.sleep(.08)
    accepted=True
  if v=='166' and not accepted and i>=6:
   for t in wins:
    if t[2]!='#32770' or t[5:7]!=(480,201):continue
    labels=[]
    @CALL
    def label(h,_):
     if owner(h):
      s=C.create_unicode_buffer(1024)
      win(u,'SendMessageW',C.c_ssize_t,P,W.UINT,P,P)(h,13,1024,s)
      labels.append(s.value)
     return True
    win(u,'EnumChildWindows',W.BOOL,P,CALL,P)(t[0],label,0)
    if any('Design created using' in msg and 'will be updated' in msg for msg in labels):
     assert sample.parent==r and sample.name.startswith("ctx") and owner(t[0])
     win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(t[0],273,6,0)
     accepted=True
  time.sleep(.36)
 if not main:
  print('not ready',wins)
  for j,t in enumerate(wins):
   if owner(t[0]):snap(t,'diag'+str(j))
  return
 time.sleep(5)
 if not owner(main[0]):print('closed');return
 main=next(t for t in visible(windows()) if t[0]==main[0])
 rows=children_rect(main[0])
 print('main',main[1],flush=True)
 snap(main,'main')
 if 'tips' in sys.argv:
  for x in [128,176,235]:
   for j in [x-5,x-2,x]:
    assert owner(main[0])
    win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(main[0],512,0,j+(40<<16))
    time.sleep(.10)
   time.sleep(1.2)
   for t in visible(windows()):
    if t[0]!=main[0] and owner(t[0]):
     print('tip',t,flush=True)
     if t[5]>20 and t[6]>12:
      screenshot(t[0])
      (r/'private.png').replace(r/('tip'+str(x)+'.png'))
 if 'pick' in sys.argv:
  num,px,py=map(int,sys.argv[sys.argv.index('pick')+1:sys.argv.index('pick')+4])
  h=main[0] if num==-1 else rows[num][0]
  popup(h,px,py)
  wins=visible(windows())
  print('popup',wins,flush=True)
  for j,t in enumerate(wins):
   if owner(t[0]) and t[5]>55 and t[6]>38:snap(t,'pop'+str(j))
  if v=='174' and 'keys' in sys.argv:
   menu=next((t for t in wins if 'Popup' in t[2]),None)
   if not menu:return
   for step,key in enumerate(sys.argv[sys.argv.index('keys')+1:]):
    target=next((t for t in visible(windows()) if 'Popup' in t[2]),None)
    if not target:break
    for keycode in ([38]*int(key[1:]) if key[0]=='u' else [40]*int(key[1:]) if key[0]=='d' else [39] if key=='r' else [37]):
     for m in (256,257):
      assert owner(target[0])
      win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(target[0],m,keycode,1 if m==256 else 0xc0000001)
     time.sleep(.095)
    time.sleep(.55)
    for j,t in enumerate(visible(windows())):
     if 'Popup' in t[2] and owner(t[0]) and t[5]>30 and t[6]>10:
      screenshot(t[0])
      (r/'private.png').replace(r/('key'+str(step)+'-'+str(j)+'.png'))
  if v=='174' and 'hover' in sys.argv:
   menu=next((t for t in wins if 'Popup' in t[2]),None)
   if not menu:return
   for step,y in enumerate(map(int,sys.argv[sys.argv.index('hover')+1:])):
    if not (owner(menu[0]) and 0<y<menu[6]):break
    for x in (30,58,92):
     win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(menu[0],512,0,x+(y<<16))
     time.sleep(.09)
    time.sleep(.85)
    for j,t in enumerate(visible(windows())):
     if t[0]!=menu[0] and 'Popup' in t[2] and owner(t[0]):
      print('submenu',y,t)
      snap(t,'sub'+str(step)+'-'+str(j))
try:
 inspect()
finally:
 if child.is_running() and Path(child.exe()).samefile(exe) and Path(child.environ().get('HOME',''))==home:
  child.terminate()
  child.wait(timeout=6)
 print('test ended',not child.is_running(),flush=True)
 time.sleep(.65)
 for p in psutil.process_iter(['name']):
  try:
   if (p.info['name'] or '').lower() not in {'productserver.exe','cdsmsgserver.exe','cdsqtwebengineprocess.exe'}:continue
   if Path(p.environ().get('HOME',''))!=home or not Path(p.exe()).is_relative_to(root):continue
   if p.parent() is not None or any(c.status=='ESTABLISHED' for c in p.net_connections(kind='inet')):continue
   p.terminate()
   p.wait(timeout=4)
  except (psutil.NoSuchProcess,psutil.AccessDenied,psutil.TimeoutExpired):pass
