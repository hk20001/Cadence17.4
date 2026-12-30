"""Display-only Windows menu translations. Check both language and control ids."""
import sys,re,struct,ctypes as C,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'menus'),str(here.parent/'capture')]
import dialogs,build
src=Path('C:/Cadence/SPB_16.6/tools/pcb/bin/consmgr.dll')
def menus(path):
 h=dialogs.P(dialogs.K.LoadLibraryExW(str(path.resolve()),None,2))
 if not h:raise C.WinError(C.get_last_error())
 result={}
 @dialogs.LANG
 def get(h0,t,n,l,z):
  ref=dialogs.P(dialogs.K.FindResourceExW(h,dialogs.P(t),dialogs.P(n),l))
  if not ref:return 0
  addr=dialogs.P(dialogs.K.LockResource(dialogs.P(dialogs.K.LoadResource(h,ref))))
  size=dialogs.K.SizeofResource(h,ref)
  if size and addr:result[(n if n<=65535 else C.wstring_at(n),l)]=C.string_at(addr,size)
  return 1
 @dialogs.CB
 def names(h0,t,n,z):
  dialogs.K.EnumResourceLanguagesW(h,dialogs.P(t),dialogs.P(n),get,0)
  return 1
 try:dialogs.K.EnumResourceNamesW(h,4,names,0)
 finally:dialogs.K.FreeLibrary(h)
 return result
def parse(buf):
 assert buf[:4]==b'\0'*4
 result=[];pos=4
 def val():
  nonlocal pos
  v=struct.unpack_from('<H',buf,pos)[0]
  pos+=2
  return v
 def group(depth):
  nonlocal pos
  while True:
   opt=val()
   cmd=None if opt&16 else val()
   ix=pos
   while val():pass
   name=buf[ix:pos-2].decode('utf-16le')
   result.append((depth,opt,cmd,name))
   if opt&16:group(depth+1)
   if opt&128:break
 group(0)
 assert not any(buf[pos:])
 return result
def clean(label):return label.partition('\t')[0].strip().replace('&','').rstrip('… .')
if __name__=='__main__':
 data=menus(src)
 words=build.load()
 lst=set()
 for key,b in data.items():
  if b[:4]!=b'\0'*4:print('ext',key);continue
  rows=parse(b)
  lst.update(clean(x[-1]) for x in rows if x[-1] and '_' not in x[-1])
  if key[0]==105:print([x[-1] for x in rows if x[0]<=1][:60])
 print(len(data),len(lst),len([a for a in lst if a.lower() not in words]))
 print(' | '.join(sorted(a for a in lst if a.lower() not in words))[:2600])
 print('digest',hashlib.sha256(src.read_bytes()).hexdigest(),src.stat().st_size)
