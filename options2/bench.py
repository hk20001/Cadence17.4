import ctypes as C, os, time, subprocess
from ctypes import wintypes as W
from pathlib import Path
from PIL import Image

r=Path(__file__).parent
os.chdir(r)
u,k,g=C.windll.user32,C.windll.kernel32,C.windll.gdi32
P=C.c_void_p
def win(lib, name, ret, *args):
    f=getattr(lib,name); f.restype=ret;f.argtypes=args;return f
class SI(C.Structure):
    _fields_=[('cb',W.DWORD),('reserved',W.LPWSTR),('desktop',W.LPWSTR),('title',W.LPWSTR)]+[(x,W.DWORD) for x in ('x','y','cx','cy','cxchar','cychar','fill','flags')]+[('show',W.WORD),('res2',W.WORD),('reserved2',P),('stdin',P),('stdout',P),('stderr',P)]
class PI(C.Structure):
    _fields_=[('process',P),('thread',P),('pid',W.DWORD),('tid',W.DWORD)]
desktop='CZOptionTest_'+str(os.getpid())
d=win(u,'CreateDesktopW',P,W.LPCWSTR,P,P,W.DWORD,W.DWORD,P)(desktop,None,None,0,0x1ff,None)
assert d and win(u,'SetThreadDesktop',W.BOOL,P)(d)
import sys, shutil, re
base=Path(__file__).resolve().parent
v=sys.argv[1]
mode=sys.argv[2]
target=sys.argv[3]
assert v in ('166','174')
root=Path("E:/cadence17.4/SPB_17.4" if v=='174' else "C:/Cadence/SPB_16.6")
r=base/'tests'/(v+'-'+mode+'-'+target)
r.mkdir(exist_ok=True,parents=True)
os.chdir(r)
(r/'pcbenv').mkdir(exist_ok=True)
exe=root/('tools/bin/allegro.exe' if v=='174' else 'tools/pcb/bin/allegro.exe')
if target=='pad':exe=root/('tools/bin/padstack_editor.exe' if v=='174' else 'tools/pcb/bin/pad_designer.exe')
ep=[str(root/x) for x in ('tools/bin','tools/pcb/bin','tools/capture','tools/pspice','openaccess/bin/win32/opt','tools/Qt/v5/64bit/bin','tools/specctra/bin','tools/fet/bin','tools/libutil/bin')]
ep+= [x for x in os.environ['PATH'].split(';') if 'cadence' not in x.lower()]
os.environ.update(HOME=str(r),ALLEGRO_PCBENV=str(r/'pcbenv'),CDSROOT=str(root),PATH=';'.join(ep),CHDL_LIB_INST_DIR=str(root),CONCEPT_INST_DIR=str(root),OA_PLUGIN_PATH=str(root/'share/oaPlugIns'))
os.environ.pop('SIGRITY_EDA_DIR',None)
os.environ.pop('QT_SCALE_FACTOR',None)
os.environ.pop('ALLEGRO_SITE',None)
import psutil
for proc in psutil.process_iter(['pid','name','exe']):
    if proc.info['name'] and proc.info['name'].lower()=='allegro.exe':
        image_path=proc.info['exe']
        if not image_path or Path(image_path).resolve().is_relative_to(root.resolve()):
            try:
                if Path(proc.cwd()).resolve().is_relative_to((base.parent/"right2").resolve()):continue
            except (OSError,psutil.Error):pass
            print('Busy, no test for',v,flush=True)
            sys.exit(52)
for name in ("appdata","localappdata","temp"):(r/name).mkdir(exist_ok=True)
os.environ.update(TEMP=str(r/"temp"),TMP=str(r/"temp"),APPDATA=str(r/"appdata"),LOCALAPPDATA=str(r/"localappdata"))
(r/"pcbenv/env").write_text("source $TELENV\n",encoding="ascii")
if mode in ('probe','final','phase2'):
    (r/'pcbenv/env').write_text('source $TELENV\nset intl_enabled = zh\nset intl_customdict_path = '+(base/mode).as_posix()+'\n',encoding='ascii')
if mode=='trial':
    site=base/('site'+v)
    assert site.is_dir()
    os.environ["ALLEGRO_SITE"]=site.as_posix()
info=SI();info.cb=C.sizeof(SI);info.desktop="winsta0\\"+desktop
pi=PI()
sample=r/('test'+str(os.getpid())+'.brd')
sample_base=root/'tools/capture/samples'/('PCB-Layout' if v=='174' else 'pxl-lite')/'Fault-Detector/allegro/fault-detector_allegro_routed.brd'
if v=="174":sample_base=root/"share/pcb/examples/board_design/Cadence_Demo.brd"
shutil.copyfile(sample_base,sample)
script='show allpanes\n'+dict(connect='add connect',slide='slide',tune='delay tune',shape='shape add',phase='phase_tune',aidt='aidt',aipt='aipt',detune='detune',fanout='fanout',rect='shape add rect',move='move',via='add via',group='group',copy='copy',delete='delete',text='add text')[target]+'\n'
(r/'probe.scr').write_text(script,encoding='ascii')
params=[str(exe),'-product','Allegro_performance',sample.name,'-s','probe.scr'] if target!='pad' else [str(exe)]
if target!='pad' and (mode=='bare' or not script):params=params[:-2]
args=C.create_unicode_buffer(subprocess.list2cmdline(params))
ok=win(k,'CreateProcessW',W.BOOL,W.LPCWSTR,W.LPWSTR,P,P,W.BOOL,W.DWORD,P,W.LPCWSTR,P,P)(str(exe),args,None,None,False,0,None,str(r),C.byref(info),C.byref(pi))
assert ok,C.GetLastError()
print("Private test pid",pi.pid,flush=True)
CALL=C.WINFUNCTYPE(W.BOOL,P,P)
def screenshot(h):
    rect=W.RECT()
    win(u,'GetWindowRect',W.BOOL,P,P)(h,C.byref(rect))
    width,height=rect.right-rect.left,rect.bottom-rect.top
    dc=win(u,'GetWindowDC',P,P)(h)
    mem=win(g,'CreateCompatibleDC',P,P)(dc)
    bm=win(g,'CreateCompatibleBitmap',P,P,C.c_int,C.c_int)(dc,width,height)
    old=win(g,'SelectObject',P,P,P)(mem,bm)
    status=win(u,'PrintWindow',W.BOOL,P,P,W.UINT)(h,mem,2)
    win(g,'SelectObject',P,P,P)(mem,old)
    class Head(C.Structure):
        _fields_=[('size',W.DWORD),('width',W.LONG),('height',W.LONG),('planes',W.WORD),('bits',W.WORD)]+[(s,W.DWORD) for s in ('compression','image','x','y','colors','important')]
    head=Head();head.size=C.sizeof(head);head.width=width;head.height=-height;head.planes=1;head.bits=32
    buf=C.create_string_buffer(width*height*4)
    assert win(g,'GetDIBits',C.c_int,P,P,W.UINT,W.UINT,P,P,W.UINT)(mem,bm,0,height,buf,C.byref(head),0)
    img=Image.frombytes('RGB',(width,height),buf.raw,'raw','BGRX')
    img.save(r/'private.png')
    print("Private capture",status,img.size,flush=True)
import psutil
child=psutil.Process(pi.pid)
assert Path(child.exe()).samefile(exe)
def windows():
    found=[]
    @CALL
    def visit(h,_):
        pid=W.DWORD()
        win(u,'GetWindowThreadProcessId',W.DWORD,P,P)(h,C.byref(pid))
        if pid.value!=pi.pid or not win(u,'IsWindowVisible',W.BOOL,P)(h):return True
        text=C.create_unicode_buffer(256)
        win(u,'GetWindowTextW',C.c_int,P,W.LPWSTR,C.c_int)(h,text,256)
        cls=C.create_unicode_buffer(256)
        win(u,'GetClassNameW',C.c_int,P,W.LPWSTR,C.c_int)(h,cls,256)
        rect=W.RECT()
        win(u,'GetWindowRect',W.BOOL,P,P)(h,C.byref(rect))
        found.append((h,text.value,cls.value,rect.left,rect.top,rect.right-rect.left,rect.bottom-rect.top))
        return True
    win(u,'EnumDesktopWindows',W.BOOL,P,CALL,P)(d,visit,None)
    return found
def visible(w):
    return [t for t in w if 'InputIndicator' not in t[2] and 'Input Indicator' not in t[2]]
def snap(t,name):
    h=t[0]
    if t[5]<80 or t[6]<50:return
    screenshot(h)
    (r/'private.png').replace(r/(name+'.png'))
try:
    main=None
    done=False
    accepted=False
    start=time.time()
    for n in range(62):
        w=visible(windows())
        main=next((t for t in w if sample.name.lower() in t[1].lower() or (target=='pad' and t[5]>520)),None)
        if v=="174" and not accepted and n>=9 and not main:
            for t in w:
                if t[1]!='Allegro PCB Designer' or t[2]!='Qt5QWindowIcon' or t[5:7]!=(516,143):continue
                assert sample.parent==r and sample.name.startswith("test")
                snap(t,'version')
                reference=base.parent/'right2/174-connect-1792/diag0.png'
                assert Image.open(reference).crop((45,37,490,92)).tobytes()==Image.open(r/'version.png').crop((45,37,490,92)).tobytes()
                point=332+(81<<16)
                for msg,mask in [(512,0),(513,1),(514,0)]:
                    assert t[0] in [row[0]for row in windows()]
                    win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(t[0],msg,mask,point)
                    time.sleep(.08)
                accepted=True
        if v=="166" and n>=5 and not main:
            for t in w:
                if t[2]!='#32770':continue
                labels=[]
                @CALL
                def label(h,_):
                    s=C.create_unicode_buffer(1024)
                    win(u,'SendMessageW',C.c_ssize_t,P,W.UINT,P,P)(h,13,1024,s)
                    labels.append(s.value)
                    return True
                win(u,'EnumChildWindows',W.BOOL,P,CALL,P)(t[0],label,0)
                if n%6==0:print('labels',labels,flush=True)
                if any('Design created using' in msg and 'will be updated' in msg for msg in labels):
                    assert sample.parent==r and sample.name.startswith("test")
                    win(u,'PostMessageW',W.BOOL,P,W.UINT,P,P)(t[0],273,6,0)
                    print('accepted version conversion for private sample')
        if main:
            time.sleep(3.8)
            w=visible(windows())
            print('private',round(time.time()-start,2),w,flush=True)
            for i,t in enumerate(w):
                snap(t,'main' if t[0]==main[0] else 'dialog'+str(i))
            widgets=[]
            combos=[]
            @CALL
            def childlabel(h,_):
                pid=W.DWORD()
                win(u,'GetWindowThreadProcessId',W.DWORD,P,P)(h,C.byref(pid))
                if pid.value!=pi.pid or not win(u,'IsWindowVisible',W.BOOL,P)(h):return True
                cls=C.create_unicode_buffer(256)
                win(u,'GetClassNameW',C.c_int,P,W.LPWSTR,C.c_int)(h,cls,256)
                s=C.create_unicode_buffer(512)
                win(u,'SendMessageW',C.c_ssize_t,P,W.UINT,P,P)(h,13,512,s)
                rect=W.RECT()
                win(u,'GetWindowRect',W.BOOL,P,P)(h,C.byref(rect))
                if v=='166' and cls.value=='ComboBox' and rect.left>1188 and rect.top<605:
                    send=win(u,'SendMessageW',C.c_ssize_t,P,W.UINT,P,P)
                    count=send(h,0x146,0,0)
                    flag=win(u,'GetWindowLongW',C.c_int,P,C.c_int)(h,-16)
                    if (not flag&48 or flag&512) and 0<count<60:
                        labels=[]
                        for j in range(count):
                            count2=send(h,0x149,j,0)
                            if 0<count2<255:
                                label2=C.create_unicode_buffer(1024)
                                send(h,0x148,j,label2)
                                labels.append(label2.value)
                        combos.append([rect.left,rect.top,s.value,labels])
                if s.value or cls.value=='ComboBox':
                    widgets.append((cls.value,rect.left,rect.top,rect.right-rect.left,rect.bottom-rect.top,s.value))
                return True
            win(u,'EnumChildWindows',W.BOOL,P,CALL,P)(main[0],childlabel,0)
            (r/'combos.txt').write_text('\n'.join(map(str,combos)),'utf8')
            (r/'controls.txt').write_text('\n'.join(str(x)for x in widgets),'utf8')
            done=True
            break
        if n in [25,48]:
            pass
            print(w,child.cpu_times()[:2],[(x.name(),x.pid) for x in child.children(recursive=True)],flush=True)
            @CALL
            def diag(winid,_):
                winpid=W.DWORD()
                win(u,'GetWindowThreadProcessId',W.DWORD,P,P)(winid,C.byref(winpid))
                text=C.create_unicode_buffer(256)
                win(u,'GetWindowTextW',C.c_int,P,W.LPWSTR,C.c_int)(winid,text,256)
                if text.value:print('private dialog',winpid.value,text.value,flush=True)
                return True
            win(u,'EnumDesktopWindows',W.BOOL,P,CALL,P)(d,diag,None)
            for i,t in enumerate(w):
                if "Qt5QWindowIcon" in t[2]:snap(t,'wait'+str(i))
        if not child.is_running(): break
        time.sleep(.4)
    if not done:print('NO MAIN',visible(windows()))
finally:
    kids=child.children(recursive=True) if child.is_running() else []
    if child.is_running():
        win(k,'TerminateProcess',W.BOOL,P,W.UINT)(pi.process,0)
        win(k,'WaitForSingleObject',W.DWORD,P,W.DWORD)(pi.process,6000)
    for p in kids:
        try:
            if p.is_running() and p.name().lower()=='cdsqtwebengineprocess.exe' and Path(p.exe()).parent==exe.parent:p.terminate()
        except psutil.NoSuchProcess:pass
print('dump', (r/'menu.txt').read_bytes()[:120] if (r/'menu.txt').exists() else None)
