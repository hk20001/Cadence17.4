"""Data-only readers for legacy Capture RT_DIALOG resources, both DIALOG and DIALOGEX."""
import ctypes as C
from collections import namedtuple,Counter
from pathlib import Path
from hashlib import sha256
import struct,re,json
from ctypes import wintypes as W
K=C.WinDLL('kernel32',use_last_error=True)
P=C.c_void_p
ROOTS={'166':Path('C:/Cadence/SPB_16.6'),'174':Path('E:/cadence17.4/SPB_17.4')}
BINS={'166':ROOTS['166']/'tools/capture','174':ROOTS['174']/'tools/bin'}
HERE=Path(__file__).absolute().parent
for f in (K.LoadLibraryExW,K.FindResourceExW,K.LoadResource,K.LockResource):f.restype=P
CB=C.WINFUNCTYPE(W.BOOL,P,P,P,P)
LANG=C.WINFUNCTYPE(W.BOOL,P,P,P,W.WORD,P)
def dialogs(path):
    """Use LOAD_LIBRARY_AS_DATAFILE. This never loads application code."""
    h=P(K.LoadLibraryExW(str(path.resolve()),None,2))
    if not h:raise C.WinError(C.get_last_error())
    result={}
    @LANG
    def get(h0,t,n,l,z):
        ref=P(K.FindResourceExW(h,P(t),P(n),l))
        if not ref:return 0
        addr=P(K.LockResource(P(K.LoadResource(h,ref))))
        size=K.SizeofResource(h,ref)
        if size and addr:result[(n if n<=65535 else C.wstring_at(n),l)]=C.string_at(addr,size)
        return 1
    @CB
    def names(h0,t,n,z):
        K.EnumResourceLanguagesW(h,P(t),P(n),get,0)
        return 1
    try:K.EnumResourceNamesW(h,5,names,0)
    finally:K.FreeLibrary(h)
    return result
def pei(data):
    off=struct.unpack_from('<I',data,60)[0]
    assert data[off:off+4]==b'PE\0\0'
    optional=off+24
    magic=struct.unpack_from('<H',data,optional)[0]
    assert magic in (267,523)
    info=optional+(96 if magic==267 else 112)
    auth=struct.unpack_from('<II',data,info+32)
    rva,size=struct.unpack_from('<II',data,info+16)
    n=struct.unpack_from('<H',data,off+6)[0]
    table=optional+struct.unpack_from('<H',data,off+20)[0]
    for i in range(n):
        name,vm,va,rawsz,raw=struct.unpack_from('<8s4I',data,table+40*i)
        if va<=rva<va+rawsz:
            assert size<=rawsz
            fo=raw+(rva-va)
            return optional+64,fo,fo+size,any(auth)
    raise ValueError('missing resource section')
Item=namedtuple('Item','idx cls cid style rect label start pos end stop')
def parse(b):
    def at(fmt,offset):return struct.unpack_from('<'+fmt,b,offset)
    def value(i):
        if at('H',i)[0]==65535:return at('H',i+2)[0],i+4
        start=i
        while at('H',i)[0]:i+=2
        return b[start:i].decode('utf-16le'),i+2
    isext=at('HH',0)==(1,65535)
    off=8 if isext else 0
    n=at('H',off+8)[0]
    style=at('I',12 if isext else 0)[0]
    i=off+18
    for _ in range(2):_,i=value(i)
    pos=i
    label,i=value(i)
    end=i
    if style&64:_,i=value(i+(6 if isext else 2))
    yield Item(-1,'dlg',None,style,at('4h',off+10),label,0,pos,end,i)
    for idx in range(n):
        start=(i+3)&~3
        if isext:
            _,_,style,x,y,w,h,cid=at('III4hI',start)
            i=start+24
        else:
            style,_,x,y,w,h,cid=at('II4hH',start)
            i=start+18
        cls,i=value(i)
        pos=i
        title,i=value(i)
        end=i
        extra=at('H',i)[0]
        i+=2+extra if isext or not extra else extra
        if i>len(b):raise ValueError('control data past end')
        yield Item(idx,cls,cid,style,(x,y,w,h),title,start,pos,end,i)
    if any(b[i:]):raise ValueError('extra data after controls')
def eligible(t):
    if not isinstance(t.label,str) or not t.label.strip() or t.label=='...':return False
    if t.cls=='dlg':return True
    if t.cls in (128,'Button','BUTTON'):return t.style&0xf in (0,1,2,3,4,5,6,7,9)
    if t.cls in (130,'Static','STATIC'):return t.style&31 in (0,1,2,11,12)
    return False
def inspect():
    for v,folder in BINS.items():
        records={}
        for path in sorted(folder.iterdir()):
            if path.suffix.lower() not in ('.exe','.dll','.ocx') or not path.name.lower().startswith(('or','cap','_or')):continue
            try:ds=dialogs(path)
            except Exception as e:print(path.name,e);continue
            if not ds:continue
            data=path.read_bytes()
            off,a,b,signed=pei(data)
            items={}
            errs=[]
            for (dn,ln),by in ds.items():
                if ln not in (0,1033):continue
                try:ts=list(parse(by))
                except Exception as e:errs.append((dn,str(e)));continue
                items[str(dn)]=[t.label for t in ts if eligible(t)]
            print(v,path.name,'signed' if signed else 'no',len(ds),len(items),sum(map(len,items.values())),errs[:1])
            records[path.name]={'signed':signed,'pages':items}
        (HERE/f'inventory{v}.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':inspect()
