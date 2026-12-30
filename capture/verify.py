"""Read only static resources and instantiate standard Windows controls on a private desktop.
No Capture or vendor executable starts. No calls to vendor code, user windows or interactive desktop.
"""
from build import *
from ctypes import wintypes as W
import os,sys
u=C.WinDLL('user32',use_last_error=True)
g=C.WinDLL('gdi32',use_last_error=True)
def win(lib,n,ret,*args):
    f=getattr(lib,n);f.restype=ret;f.argtypes=args;return f
d=win(u,'CreateDesktopW',P,W.LPCWSTR,P,P,W.DWORD,W.DWORD,P)('CapResCheck_'+str(os.getpid()),None,None,0,0x1FF,None)
assert d and win(u,'SetThreadDesktop',W.BOOL,P)(d)
C.windll.comctl32.InitCommonControls()
inst=win(K,'GetModuleHandleW',P,P)(None)
parent=win(u,'CreateWindowExW',P,W.DWORD,W.LPCWSTR,W.LPCWSTR,W.DWORD,C.c_int,C.c_int,C.c_int,C.c_int,P,P,P,P)(0,'Static','private',0x80000000,0,0,1600,1200,None,None,inst,None)
assert parent
CB=C.WINFUNCTYPE(C.c_ssize_t,P,W.UINT,P,P)
@CB
def proc(h,m,w,l):return 0
send=win(u,'SendMessageW',C.c_ssize_t,P,W.UINT,P,P)
getw=win(u,'GetWindow',P,P,W.UINT)
create=win(u,'CreateDialogIndirectParamW',P,P,P,P,CB,P)
destroy=win(u,'DestroyWindow',W.BOOL,P)
gettxt=win(u,'GetWindowTextW',C.c_int,P,P,C.c_int)
getdc=win(u,'GetDC',P,P)
release=win(u,'ReleaseDC',C.c_int,P,P)
getrect=win(u,'GetClientRect',W.BOOL,P,P)
select=win(g,'SelectObject',P,P,P)
draw=win(u,'DrawTextW',C.c_int,P,W.LPCWSTR,C.c_int,P,W.UINT)
def check_page(b,n):
    items=list(parse(b))
    # Only instantiate standard built-in controls, never registered vendor components.
    if not all(t.cls in (128,129,130,131,132,133,'msctls_updown32') for t in items[1:]):return 'custom-control',0,[]
    h=create(inst,b,parent,proc,None)
    if not h:return 'create-failure',0,[]
    try:
        hwnd=getw(h,5);checked=0;overflow=[]
        for t in items[1:]:
            if not hwnd:return 'child-count-mismatch',0,[]
            txt=t.label
            if eligible(t) and re.search('[\u4e00-\u9fff]',txt):
                r=C.create_unicode_buffer(1024)
                gettxt(hwnd,r,len(r))
                if r.value!=txt:return 'caption-mismatch',0,[(t.idx,txt,r.value)]
                checked+=1
                dc=getdc(hwnd)
                font=send(hwnd,49,None,None)
                if dc and font:
                    old=select(dc,font)
                    rect=W.RECT();getrect(hwnd,C.byref(rect))
                    pad=19 if t.cls==128 and t.style&15 in (2,3,4,5,6,7,9) else 0
                    c=W.RECT(0,0,rect.right-pad,0)
                    wrapped=t.cls==128 and t.style&0x2000 or t.cls==130 and t.style&31 in (0,1,2)
                    draw(dc,txt,-1,C.byref(c),0x400|(0x10 if wrapped else 0x20))
                    if c.right>rect.right-pad+1 or c.bottom>rect.bottom+2:
                        overflow.append([t.idx,txt,c.right+pad,c.bottom,rect.right,rect.bottom])
                    select(dc,old)
                if dc:release(hwnd,dc)
            hwnd=getw(hwnd,2)
        return 'ok',checked,overflow
    finally:destroy(h)
def run():
    manifest=json.loads((HERE/'manifest.json').read_text('utf8'))
    report={}
    for row in manifest:
        if 'dialogs' not in row:continue
        path=HERE/'out'/row['version']/row['path']
        assert hashof(path.read_bytes())==row['sha256_after']
        res={}
        for (rid,l),b in dialogs(path).items():
            if str(rid) not in row['dialog_ids']:continue
            status,count,flags=check_page(b,rid)
            res[str(rid)]=[status,count,flags]
        print(path.name,Counter(s[0] for s in res.values()),sum(s[1] for s in res.values()),sum(len(s[2]) for s in res.values()),flush=True)
        report[path.name]=res
    (HERE/'control-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for name,res in report.items():
        if '64.ocx' in name or 'pad_designer' in name:
            for rid,(_,_,flags) in res.items():
                if flags:print(name,rid,flags[:6])
    destroy(parent)
if __name__=='__main__':run()
