"""Isolated, serial acceptance test with a copy of Cadence's sample only."""
import sys,os,re,time,shutil,json,psutil,hashlib
from pathlib import Path
src=Path(__file__).with_name('bench.py').read_text('utf8')
exec(src[:src.index('base=Path')])
def idle():
 assert not any((p.info['name'] or '').lower()=='capture.exe' for p in psutil.process_iter(['name'])),'Existing Capture instance, leaving it untouched.'
idle()
v=sys.argv[1]; assert v in ['166','174']
ver=v[:2]+'.'+v[2]
root=Path("E:/cadence17.4/SPB_17.4" if v=='174' else "C:/Cadence/SPB_16.6")
exe=root/('tools/bin/Capture.exe' if v=='174' else 'tools/capture/Capture.exe')
srcdir=root/'tools/capture/samples'
name='ABC'
if v=='174':
 name='BENCH'
 srcdir=srcdir/'PCB-Layout/Bench'
if 'sheet' in sys.argv:
 name='CMOSCPU'
 if v=='174':srcdir=root/'tools/capture/samples/Schematic/CMOSCPU'
base=Path('C:/CadenceZH/work/tests')
r=base/('capture-'+v+'-'+str(os.getpid()))
r.mkdir()
os.chdir(r)
home=r/'profile'
setup=home/'cdssetup/OrCAD_Capture'/(ver+'.0')
for new in [setup,home/'pcbenv',r/'Temp',r/'appdata',r/'localappdata'] :new.mkdir(parents=True,exist_ok=True)
ini=setup/'Capture.ini'
ini.write_text('[Application]\nVersion='+('16.6.0.d001' if v=='166' else '17.4-2019')+'\n[Preferences]\nEnableStartPage=False\n',encoding='ascii')
(setup/'spinfo.ini').write_text('[Start Page]\nEnableStartPage=false\n',encoding='ascii')
for ext in ['opj','dsn']:shutil.copyfile(srcdir/(name+'.'+ext),r/(name+'.'+ext))
sample=r/(name+'.opj')
if name=='BENCH':shutil.copyfile(srcdir/'BENCHLIB.OLB',r/'BENCHLIB.OLB')
if name=='CMOSCPU':
 template=Path('E:/cadence17.4/SPB_17.4/tools/capture/samples/Schematic/CMOSCPU/CMOSCPU.OPJ').read_text('ascii')
 template=re.sub(r'"[A-Z]:[^"]*?CMOSCPU.DSN"',lambda m:'"'+str(r/'CMOSCPU.dsn')+'"',template)
 assert not 'D:' in template
 sample.write_text(template,encoding='ascii')
 
dirs=[exe.parent,root/'tools/bin',root/'tools/capture',root/'tools/pspice',root/'tools/pcb/bin',root/'openaccess/bin/win32/opt',root/'tools/specctra/bin',root/'tools/fet/bin',root/'tools/libutil/bin']
paths=[str(x) for x in dirs if x.exists()]+[x for x in os.environ['PATH'].split(';') if not re.search(r'(?i)SPB_|Cadence|OrCAD',x)]
os.environ.update(HOME=str(home),ALLEGRO_PCBENV=str(home/'pcbenv'),CDSROOT=str(root),PATH=';'.join(paths),CHDL_LIB_INST_DIR=str(root),CONCEPT_INST_DIR=str(root),OA_PLUGIN_PATH=str(root/'share/oaPlugIns'),TEMP=str(r/'Temp'),TMP=str(r/'Temp'),APPDATA=str(r/'appdata'),LOCALAPPDATA=str(r/'localappdata'))
for key in ['QT_SCALE_FACTOR','ALLEGRO_SITE','SIGRITY_EDA_DIR','CDS_SITE','CDS_USER_DIR','CDS_PROJECT','CDS_WORKAREA']:os.environ.pop(key,None)
if v=='174':os.environ['SIGRITY_EDA_DIR']=str(root)
info=SI();info.cb=C.sizeof(SI);info.desktop="winsta0\\"+desktop
pi=PI()
params=[str(exe),str(sample)]
idle()
start=time.monotonic()
exec(src[src.index('args=C.create_unicode_buffer'):src.index('try:\n    main=None')])
print('workspace',r,flush=True)
def owner(h):
 pid=W.DWORD()
 win(u,'GetWindowThreadProcessId',W.DWORD,P,P)(h,C.byref(pid))
 return pid.value==pi.pid and child.is_running()
def children(h):
 found=[]
 @CALL
 def sub(x,_):
  if not owner(x):return True
  cls=C.create_unicode_buffer(256)
  win(u,'GetClassNameW',C.c_int,P,W.LPWSTR,C.c_int)(x,cls,256)
  if not win(u,'IsWindowVisible',W.BOOL,P)(x):return True
  text=C.create_unicode_buffer(1024)
  win(u,'SendMessageTimeoutW',P,P,W.UINT,P,P,W.UINT,W.UINT,P)(x,13,1024,text,2,200,None)
  found.append((x,cls.value,text.value[:180],win(u,'GetDlgCtrlID',C.c_int,P)(x)))
  return True
 win(u,'EnumChildWindows',W.BOOL,P,CALL,P)(h,sub,0)
 return found
def menu(h):
 m=win(u,'GetMenu',P,P)(h)
 def names(m,level):
  if not m or level>6:return []
  items=[]
  for n in range(win(u,'GetMenuItemCount',C.c_int,P)(m)):
   t=C.create_unicode_buffer(512)
   win(u,'GetMenuStringW',C.c_int,P,C.c_uint,W.LPWSTR,C.c_int,C.c_uint)(m,n,t,512,1024)
   sub=win(u,'GetSubMenu',P,P,C.c_int)(m,n)
   items.append([t.value,names(sub,level+1)])
  return items
 return names(m,1)
def save(w,basename):
 out=[]
 for i,t in enumerate(w):
  if not owner(t[0]) or t[5]<60 or t[6]<40:continue
  controls=children(t[0])
  name=basename+'-'+str(i)
  try:snap(t,name)
  except Exception as e:print('draw failed',str(e))
  listing=menu(t[0])
  out.append({'name':name,'window':t,'controls':controls,'menus':listing})
  print(name,t[1][:90],len(controls),'menus',[s[0] for s in listing][:18],'titles',[(c[1],c[2][:64]) for c in controls if c[2]][:9],flush=True)
 (r/(basename+'.json')).write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
 return out
try:
 previous=None; saved=set()
 while time.monotonic()-start<86 and child.is_running():
  age=time.monotonic()-start
  wins=visible(windows())
  desc=[(t[1][:80],t[2],t[5:]) for t in wins]
  if desc!=previous:print(round(age,1),desc[:5],flush=True);previous=desc
  for t in wins:
   if t[1]=='17.4 CaptureCIS Product Choices' and owner(t[0]) and 'choice' not in saved:
    ctrls=children(t[0])
    buttons=[h for h,c,label,cid in ctrls if cid==1 and label=='OK']
    lst=next(h for h,c,label,cid in ctrls if c=='ListBox' and cid==60015)
    send=win(u,'SendMessageW',C.c_ssize_t,P,W.UINT,W.WPARAM,W.LPARAM)
    i=send(lst,0x188,0,0)
    assert i>=0 and send(lst,0x18A,i,0)<200
    buf=C.create_unicode_buffer(256)
    send(lst,0x189,i,C.addressof(buf))
    assert buf.value=='OrCAD Capture' and len(buttons)==1,(i,buf.value)
    print("default for this test session",buf.value,flush=True)
    win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(buttons[0],0xf5,0,0)
    saved.add('choice')
  if False:save(wins,'early');saved.add('early')
  def ready(t):
   return t[2]=='OrCaptureFrame' and win(u,'SendMessageTimeoutW',P,P,W.UINT,P,P,W.UINT,W.UINT,P)(t[0],0,0,0,2,400,None)
  if age>10 and not any(t[2]=='Button' for t in wins) and any(ready(t) for t in wins):
   data=save(wins,'main')
   if data and any(name.lower() in str(rec).lower() for rec in data):
    if 'sheet' in sys.argv:
     focus=None
     for rec in data:
      for x,cls,label,id in rec['controls']:
       if 'CMOSCPU.SCH' in label and owner(x) and cls.startswith('Afx:'):
        mdih=win(u,'GetParent',P,P)(x)
        if any(h==mdih and c=='MDIClient' for h,c,_,_ in rec['controls']) and owner(mdih):focus=(mdih,x)
     if focus:
      mdih,x=focus
      post=win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)
      post(mdih,0x222,x,0)
      post(mdih,0x225,x,0)
      if v=='174':
       time.sleep(7)
       assert owner(x) and owner(mdih) and win(u,'GetParent',P,P)(x)==mdih
       post(mdih,0x222,x,0)
      time.sleep(2)
      save(visible(windows()),'sheet')
    break
   if age>62:break
   time.sleep(2)
  if age>36 and wins and any(t[2]=='#32770' for t in wins):
   save(wins,'dialog');break
  time.sleep(.33)
 if not child.is_running():print('early exit',child.wait(),flush=True)
 else:
  print('private final',round(time.monotonic()-start,2),flush=True)
  if not (r/'main.json').is_file():save(visible(windows()),'end')
finally:
 if child.is_running():
  for t in visible(windows()):
   if owner(t[0]) and t[5]>600 and 'capture' in t[1].lower():
    win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(t[0],16,0,0)
    break
  try:child.wait(timeout=3)
  except psutil.TimeoutExpired:pass
 if child.is_running() and Path(child.exe()).samefile(exe) and child.environ().get('HOME')==str(home):
  child.terminate()
  child.wait(timeout=8)
 print('test stopped',not child.is_running(),flush=True)
