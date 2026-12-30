"""Only a new, idle application on an isolated desktop. No commands or user design."""
import os,sys,re,psutil,json,shutil,time
from pathlib import Path
here=Path(__file__).resolve().parent
src=(here/'bench.py').read_text('utf8')
cap=(here/'capture_run.py').read_text('utf8')
exec(src[:src.index('base=Path')])
v,app=sys.argv[1:3]
assert v in ['174','166'] and app in ['pspice','modeled','pspiceaa']
root=Path('E:/cadence17.4/SPB_17.4' if v=='174' else 'C:/Cadence/SPB_16.6')
exe=root/('tools/bin' if v=='174' else 'tools/pspice')/('ModelEd.exe' if app=='modeled' else app+'.exe')
def idle():
 assert not any((p.info['name'] or '').lower() in ['pspice.exe','modeled.exe','pspiceaa.exe','capture.exe'] for p in psutil.process_iter(['name']))
idle()
r=here.parent/'tests'/('sim-'+v+'-'+app+'-'+str(os.getpid()))
r.mkdir()
home=r/'profile'
for new in [home/'pcbenv',home/'cdssetup',r/'appdata',r/'localappdata',r/'Temp']:new.mkdir(parents=True,exist_ok=True)
os.chdir(r)
exec(cap[cap.index('dirs=['):cap.index('params=[')])
params=[str(exe)]
if app=='modeled' and 'sample' in sys.argv:
 source=root/'tools/pspice/library/analog.lib'
 shutil.copyfile(source,r/'sample.lib')
 params.append(str(r/'sample.lib'))
if app=='modeled' and 'ini' in sys.argv:
 seed=here.parent/'tests'/('sim-174-pspice-4400' if v=='174' else 'sim-166-pspice-30440')/'profile'
 seedfile=next(seed.rglob('PSpice.ini'))
 profile=home/seedfile.relative_to(seed)
 profile.parent.mkdir(parents=True,exist_ok=True)
 profile.write_bytes(seedfile.read_bytes().replace(str(seed).encode(),str(home).encode()))
idle()
start=time.monotonic()
exec(src[src.index('args=C.create_unicode_buffer'):src.index('try:\n    main=None')])
exec(cap[cap.index('def owner('):cap.index('try:\n previous=None')])
print('session',r,flush=True)
prev=None
choice=set()
ready=6
try:
 while time.monotonic()-start<21 and child.is_running():
  wins=visible(windows())
  significant=[t for t in wins if t[5]>240 and t[6]>90 and 'Shadow' not in t[2]]
  if significant!=prev:print(round(time.monotonic()-start,2),significant[:5],flush=True);prev=significant
  for t in significant:
   if t[0] not in choice and len(choice)<2 and t[1].endswith('Product Choices') and t[2]=='#32770' and owner(t[0]):
    controls={i:(h,c,s) for h,c,s,i in children(t[0])}
    if not set([1,60015,60016]).issubset(controls):continue
    send=win(u,'SendMessageW',C.c_ssize_t,P,W.UINT,W.WPARAM,W.LPARAM)
    lst=controls[60015][0]
    if controls[60015][1]!='ListBox' or controls[1][2]!='OK':continue
    i=send(lst,0x188,0,0)
    if i<0 or not 0<send(lst,0x18a,i,0)<200:continue
    buf=C.create_unicode_buffer(256)
    send(lst,0x189,i,C.addressof(buf))
    print('test session default only',buf.value,flush=True)
    assert controls[60016][2]=='Use as default' and send(controls[60016][0],0xf0,0,0)==0
    assert 'spice' in buf.value.lower() or 'orcad' in buf.value.lower()
    win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(controls[1][0],0xf5,0,0)
    choice.add(t[0])
    ready=time.monotonic()-start+6
  if time.monotonic()-start>ready and significant:
   if any(t[5]>600 or t[2]=='#32770' for t in significant) or time.monotonic()-start>18:
    save(significant,'main');break
  time.sleep(.4)
finally:
 if not child.is_running():print('exit',child.wait())
 if child.is_running() and Path(child.exe()).samefile(exe) and child.environ().get('HOME')==str(home):
  for t in visible(windows()):
   if owner(t[0]) and t[5]>600 and 'Shadow' not in t[2] and t[6]>380:
    win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(t[0],16,0,0)
    break
  try:child.wait(timeout=3)
  except psutil.TimeoutExpired:pass
  if child.is_running():
   child.terminate()
   child.wait(timeout=8)
 print('test stopped',not child.is_running(),flush=True)
