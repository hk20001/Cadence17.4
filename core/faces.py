import ctypes as C, winreg, os, json, hashlib
from pathlib import Path
from ctypes import wintypes as W
FOLDER=Path(os.environ['LOCALAPPDATA'])/'Microsoft/Windows/Fonts'
KEY=r'Software\Microsoft\Windows NT\CurrentVersion\Fonts'
G=C.WinDLL("gdi32",use_last_error=True)
def api(name,result,*args):
 f=getattr(G,name);f.restype=result;f.argtypes=args;return f
def seen(family):
 dc=api('CreateCompatibleDC',W.HDC,W.HDC)(None)
 face=api('CreateFontW',W.HFONT,*([C.c_int]*13+[W.LPCWSTR]))(-14,0,0,0,400,0,0,0,1,0,0,0,0,family)
 sel=api('SelectObject',W.HANDLE,W.HDC,W.HANDLE)
 old=sel(dc,face)
 buf=C.create_unicode_buffer(128)
 api('GetTextFaceW',C.c_int,W.HDC,C.c_int,W.LPWSTR)(dc,128,buf)
 sel(dc,old)
 api('DeleteObject',W.BOOL,W.HANDLE)(face)
 api('DeleteDC',W.BOOL,W.HDC)(dc)
 return buf.value==family
def action(path,family,mode,expected=None):
 dest=FOLDER/path.name
 keyname=family+' (TrueType)'
 data=None if mode=='before' and expected else path.read_bytes()
 if not expected:expected=hashlib.sha256(data).hexdigest()
 if data is not None and hashlib.sha256(data).hexdigest()!=expected:raise ValueError('字体文件校验失败 '+path.name)
 with winreg.OpenKey(winreg.HKEY_CURRENT_USER,KEY,0,winreg.KEY_READ|(0 if mode=='check' else winreg.KEY_SET_VALUE)) as k:
  try: val=winreg.QueryValueEx(k,keyname)[0]
  except FileNotFoundError: val=None
  if (val and Path(val)!=dest) or (dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest()!=expected):raise ValueError('本机存在其他同名字体 '+str(dest))
  if mode=='before':
   if val:winreg.DeleteValue(k,keyname)
   if dest.exists():
    if seen(family):G.RemoveFontResourceExW(str(dest),0,None)
    try:dest.unlink()
    except PermissionError:print('字体缓存仍在使用，可在退出 CAD 后再次恢复。',path.name)
   return
  if mode=='apply':
   if not dest.exists():
    with dest.open('xb') as h:h.write(data)
   if not val:winreg.SetValueEx(k,keyname,0,winreg.REG_SZ,str(dest))
   if not seen(family):
    if not G.AddFontResourceExW(str(dest),0,None):raise C.WinError(C.get_last_error())
  if not dest.exists() or winreg.QueryValueEx(k,keyname)[0]!=str(dest) or not seen(family):
   raise ValueError('请重新应用以载入字体 '+family)
if __name__=='__main__' and (Path(__file__).resolve().parent/'fonts/fonts.json').exists():
 for key,meta in json.loads(Path('fonts/fonts.json').read_text('utf8')).items():
  print(key,seen(meta['family']))
  action(Path('fonts')/meta['file'],meta['family'],'apply')
  print('registered',seen(meta['family']))
