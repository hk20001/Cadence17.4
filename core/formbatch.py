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
desktop='PCB174DpiTest_'+str(os.getpid())
d=win(u,'CreateDesktopW',P,W.LPCWSTR,P,P,W.DWORD,W.DWORD,P)(desktop,None,None,0,0x1ff,None)
assert d and win(u,'SetThreadDesktop',W.BOOL,P)(d)
import sys, shutil, re
base=Path("C:/CadenceZH/work")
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
if mode!='live' and mode!='bare' and not mode.startswith('prod'):
 site=r/'site'
 for folder in ['forms','menus','skill']:(site/folder).mkdir(exist_ok=True,parents=True)
 for f in (base/'forms/qa/out'/v).glob('*.form'):
  if f.name.startswith(("vf_vis","cvf_","ntl_","vf_")) or f.name in ('mini.form','findwin.form','find.form','visibility.form','prmedit.form','status.form','netout.form','shape.form','xsection.form','ntl_mini.form','padedit.form','pad.form','colorview_create.form','findname.form'):shutil.copyfile(f,site/'forms'/f.name)
 ms=base/'menus'/('17.4' if v=='174' else '16.6')/mode/'menus'
 if mode.startswith('skill'):
  ms=ms.parent.parent/mode[5:]
  (site/'skill/allegro.ilinit').write_text('load("'+(ms/('skill/ascii.il' if v=='166' else 'skill/menu.il')).as_posix()+'")\n')
  if v=='166':
   for f in Path('C:/Cadence166ZH/原版备份').glob('*.men'):shutil.copyfile(f,site/'menus'/f.name)
 elif mode.startswith('utf'):
  for f in (ms.parent.parent/mode[3:]/'menus').glob('*.men'):(site/'menus'/f.name).write_bytes(f.read_bytes().decode('gbk').encode('utf8'))
 else:
  for f in ms.glob('*.men'):shutil.copyfile(f,site/'menus'/f.name)
 os.environ['ALLEGRO_SITE']=site.as_posix()
 print('testing forms/menus',len(list((site/'forms').glob('*'))),len(list((site/'menus').glob('*'))),flush=True)
if v=='166' and target.startswith('cm') and mode.startswith('grid'):
 (site/'site.env').write_text('source $TELENV\nset CM_MCF_FILE = cz'+mode[4:]+'.mcf\n')
if v=='166' and mode.startswith('prod') and len(mode)>4:
 (r/'pcbenv'/'env').write_text('source $TELENV\nset CM_MCF_FILE = cz'+mode[4:]+'.mcf\n')
if mode.endswith(('zhCN','biCN','zhQA')):
 if mode.endswith('CN'):(site/'site.env').write_text('set intl_enabled = zh\n')
 for f in (base/'menus'/('17.4' if v=='174' else '16.6')/('bilingual' if mode.startswith('bi') else 'zh')/'skill').glob('*.il'):
  if f.name==('menu.il' if v=='174' else 'ascii.il'):
   buf=f.read_bytes().replace(b'when(axlUIMenuDump(path)', b'axlUIMenuDump("'+(r/'menusrc.txt').as_posix().encode()+b'") when(axlUIMenuDump(path)').replace(b'when(path && isFile(path)', b'axlUIMenuDump("'+(r/'menu.txt').as_posix().encode()+b'") when(path && isFile(path)')
   f=site/'skill/q.il'
   f.write_bytes(buf)
   (site/'skill/allegro.ilinit').write_text('load("'+f.as_posix()+'")\n')
if mode.endswith('CN'):
 mo='bilingual' if mode.startswith('bi') else 'zh'
 (site/'site.env').write_text('set intl_enabled = zh\nset intl_customdict_path = C:/CadenceZH/resources/174/'+mo+'\nset allegro_theme_qss_dir = C:/CadenceZH/work/core/private-'+mo+'\n')
if mode.startswith('isol'):
 site=r/'clear'
 for name in ['forms','menus','skill']:(site/name).mkdir(exist_ok=True,parents=True)
 if 'form' in mode:
  for name in ('status.form','prmedit.form'):shutil.copyfile(root/'share/local/pcb/forms'/name,site/'forms'/name)
 if 'menu' in mode:
  shutil.copyfile(root/'share/local/pcb/skill/allegro.ilinit',site/'skill/allegro.ilinit')
 os.environ['ALLEGRO_SITE']=site.as_posix()
if 'soft' in mode:(r/'pcbenv/env').write_text('source $TELENV\nset disable_opengl\n')
if os.getenv('ZHEXE'):exe=Path(os.environ['ZHEXE'])
info=SI();info.cb=C.sizeof(SI);info.desktop="winsta0\\"+desktop
pi=PI()
sample=r/('test'+str(os.getpid())+'.brd')
shutil.copyfile((root/'share/pcb/examples/board_design/cds_routed.brd' if 'cds' in mode else Path('C:/Users/EDY/AppData/Local/CadenceZH-rollback/17.4-dpi-20261215-1555/test/layout.brd') if v=='174' else root/'tools/capture/samples/pxl-lite/Fault-Detector/allegro/fault-detector_allegro_routed.brd'),sample)
script=''
script+=dict(cm='cmgr\n',cmphys='cmgr_phys\n',cmsp='cmgr_spac\n',prm='prmed\n',status='status\n',board='show allpanes\n',move='move\n',xsection='xsection\n',place='place manual\n',pad='',net='netin\n').get(target,'')
(r/'probe.scr').write_text(script,encoding='ascii')
params=[str(exe),'-product','Allegro_performance',sample.name,'-s','probe.scr'] if target!='pad' else [str(exe)]
if target!='pad' and (mode=='bare' or not script):params=params[:-2]
if 'late' in mode:
 params=params[:-2]
 hook=(site/'skill/allegro.ilinit')
 with hook.open('a') as f:
  f.write('\nprocedure(czqOpen(win timer elapsed) axlShell("'+script.strip()+'"))\n')
  f.write('czqTimer = axlUIWTimerAdd(nil 8500 t \'czqOpen)\n')
if mode.startswith('probe'):
 params=params[:-2]
 site=r/'uiprobe'
 (site/'skill').mkdir(exist_ok=True,parents=True)
 if 'local' in mode:siteforms=root/'share/local/pcb/forms'
 else:siteforms=root/'share/pcb/text/forms'
 os.environ['ALLEGRO_SITE']=site.as_posix()
 form=siteforms/('prmedit.form' if target=='prm' else 'status.form')
 names='status prmedit film_control film_edit film_domain find findname findwin colorview_create netout niparams padedit shape_copylyr shape xsection viaarray'.split()
 names=[(siteforms/(name+'.form')).as_posix() for name in names if (siteforms/(name+'.form')).exists()]
 text='''procedure(czqOpen(win timer elapsed)
  let((port result)
    port=outfile("readback.log")
    foreach(name list('''+' '.join('"'+x+'"' for x in names)+''')
      result=errset(axlFormCreate(gensym() name nil nil t) t)
      fprintf(port "%s %L\\n" name result)
      drain(port)
    )
    close(port)
  )
)
czqTimer = axlUIWTimerAdd(nil 5200 t 'czqOpen)
'''
 (site/'skill/allegro.ilinit').write_text(text)
if 'soft' in mode:params.insert(1,'-noopengl')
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
    start=time.time()
    for n in range(62):
        w=visible(windows())
        main=next((t for t in w if sample.name.lower() in t[1].lower() or (target=='pad' and t[5]>520)),None)
        if v=='166' and n>=6 and not main:
            for t in w:
                if t[2]!='#32770' or t[5:7]!=(480,201):continue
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
            for turn in range(22):
                if not child.is_running(): print('Early quit',child.wait(),flush=True);break
                if turn in (3,8,12,16,20,24,27):
                    pairs=visible(windows())
                    print(turn,pairs,flush=True)
                    for i,x in enumerate([]):
                        if x[0]!=main[0]:
                            try:snap(x,'progress'+str(turn)+'_'+str(i))
                            except Exception:pass
                time.sleep(0.5)
            w=visible(windows())
            print('private',round(time.time()-start,2),w,flush=True)
            for i,t in enumerate(w):
                snap(t,'main' if t[0]==main[0] else 'dialog'+str(i))
            done=True
            break
        if n in [35,70,125,165]:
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
            for i,t in enumerate(w):snap(t,'wait'+str(i))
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
