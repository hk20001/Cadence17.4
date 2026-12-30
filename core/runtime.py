"""Package a small private interpreter from the local Python runtime. No pip or external packages."""
import sys,shutil,zipfile
from pathlib import Path
dest=Path(__file__).resolve().parents[2]/'runtime'
dest.mkdir(exist_ok=True)
src=Path(sys.base_prefix)
assert sys.version_info[:2]==(3,12)
for f in ['LICENSE.txt','python.exe','python312.dll','python3.dll','vcruntime140.dll','vcruntime140_1.dll']:
 shutil.copy2(src/f,dest/f)
for f in ['_ctypes.pyd','libffi-8.dll','pyexpat.pyd','_elementtree.pyd','_bz2.pyd','_lzma.pyd','_queue.pyd','_decimal.pyd','_socket.pyd','_overlapped.pyd','select.pyd','unicodedata.pyd','_uuid.pyd','_wmi.pyd']:
 if (src/'DLLs'/f).is_file():shutil.copy2(src/'DLLs'/f,dest/f)
with zipfile.ZipFile(dest/'python312.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for sub in ['','ctypes','ctypes/macholib','collections','encodings','importlib','importlib/metadata','importlib/resources','json','re','urllib','xml','xml/etree','xml/parsers','xml/sax','concurrent','concurrent/futures','logging','email','email/mime','html','zipfile','zipfile/_path','tomllib']:
  for f in (src/'Lib'/sub).glob('*.py'):z.write(f,f.relative_to(src/'Lib'))
(dest/'python312._pth').write_text('python312.zip\n.\n..\n',encoding='ascii')
print(dest,sum(f.stat().st_size for f in dest.iterdir()))
