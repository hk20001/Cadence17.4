"""Keep separate native add-ons attached to Capture menu bar captions."""
from menu16 import *
from cm_windows import encode,checksum
from xml.etree import ElementTree as ET
import zipfile,json
from ctypes import wintypes as W
home=here.parents[1]
dst=here/'capture-fix'
dst.mkdir(exist_ok=True)
target=Path('C:/Cadence/SPB_16.6/tools/capture/orpicis.dll')
sha=lambda b:hashlib.sha256(b).hexdigest()
original='e3182ab688b8f88bd34fdfcd410dff26c252345e684873805f765dcaaa0b44e9'
extra=dict(line.split('|') for line in """Options|选项
View|视图
Tools|工具
Reports|报告
Place|放置
Edit|编辑
Help|帮助
About Allegro Design Entry CIS|关于 Allegro Design Entry CIS
About Capture|关于 Capture
About Capture CIS|关于 Capture CIS
About OrCAD Capture|关于 OrCAD Capture
About OrCAD Capture CIS|关于 OrCAD Capture CIS
Crystal Reports|水晶报表
Database Part|数据库元件
Design Rules Check|设计规则检查
Known Problems and Solutions|已知问题与解决方法
Learning Allegro Design Entry CIS|学习 Allegro Design Entry CIS
Learning Capture|学习 Capture
Learning Capture CIS|学习 Capture CIS
Learning OrCAD Capture|学习 OrCAD Capture
Learning OrCAD Capture CIS|学习 OrCAD Capture CIS
Open|打开
Part Manager|元件管理器
Standard|标准报表
Update|更新
Variant Report|变体报告
Wire|导线
Add Part(s) To Group|添加元件到组
Allegro Design Entry CIS Help|Allegro Design Entry CIS 帮助
Ascend Hierarchy|返回上层
CIS Bill of Materials|CIS 物料清单
CIS Configuration|CIS 配置
CIS Preferences|CIS 首选项
Derive Database Part|派生数据库元件
Descend Hierarchy|进入下层
Design Properties|设计属性
Extended CIS Linking|扩展 CIS 关联
Link Database Part|关联数据库元件
OrCAD Capture CIS Help|OrCAD Capture CIS 帮助
Part|元件
Place Database Part|放置数据库元件
Remove Part(s) From Group|从组中移除元件
Variant View Mode|变体视图模式
View Database Part|查看数据库元件""".splitlines())
def names(mode):
 with zipfile.ZipFile(home/'package.zip') as z:
  m=json.loads(z.read('manifest.json'))
  codes=m['versions']['166']['files']['share/orResources/OrCAD_Capture/XML/ENU/OrCAD_Capture.xml']
  def vals(k):return [(n.text or '').replace('_','&') for menu in ET.fromstring(z.read(codes[k])).findall('orPrmMenu') for n in menu.findall('.//menuItem/label')]
  return dict(zip(vals('en'),vals(mode),strict=True))
def make(mode,target=target,original=original,prefix='cis'):
 base=target.read_bytes()
 assert sha(base)==original
 off,start,end,signed=dialogs.pei(base)
 assert not signed
 mapping=names(mode)
 out=bytearray(base)
 expect=menus(target)
 total=0
 for key,raw in list(expect.items()):
  rows=parse(raw); update=[]
  for depth,flags,cmd,en in rows:
   label,tab,keys=en.partition('\t')
   zh=extra.get(clean(en))
   change=label
   if zh:
    if depth==0 and label in mapping:change=mapping[label]
    elif prefix=='spice' and label in mapping and clean(en) in ('New','Open','Copy','Cut','About Capture','Descend Hierarchy'):change=mapping[label]
    else:change=zh+''.join(' (&'+x+')' for x in build.hot(label))+('...' if label.rstrip().endswith('.') else '')
   if label=='&About Capture' and prefix=='spice':change='关于 (&A)'
   result=change+tab+keys
   assert build.hot(en)==build.hot(result) and result.partition('\t')[2]==en.partition('\t')[2]
   update.append((depth,flags,cmd,result))
  updated=encode(update)
  if len(updated)>len(raw):
   print('skip',key,len(updated),len(raw));continue
  if raw==updated:continue
  assert encode(rows).ljust(len(raw),b'\0')==raw
  fixed=updated.ljust(len(raw),b'\0')
  assert parse(fixed)==update
  handle=dialogs.P(dialogs.K.LoadLibraryExW(str(target),None,2))
  assert handle and handle.value&1
  try:
   ref=dialogs.P(dialogs.K.FindResourceExW(handle,dialogs.P(4),dialogs.P(key[0]),key[1]))
   addr=dialogs.K.LockResource(dialogs.P(dialogs.K.LoadResource(handle,ref)))
   ix=addr-(handle.value & ~3)
   assert ix>=start and ix+len(raw)<=end and base[ix:ix+len(raw)]==raw
   out[ix:ix+len(raw)]=fixed
  finally:dialogs.K.FreeLibrary(handle)
  expect[key]=fixed
  total+=sum(x!=y for x,y in zip(rows,update))
 dll=dst/(prefix+'-'+mode+'.dll')
 dll.write_bytes(out)
 if checksum(dll)[0]:
  struct.pack_into('<I',out,off,checksum(dll)[1])
  dll.write_bytes(out)
  assert checksum(dll)[0]==checksum(dll)[1]
 assert out[:off]==base[:off] and out[off+4:start]==base[off+4:start] and out[end:]==base[end:]
 assert menus(dll)==expect and dialogs.dialogs(dll)==dialogs.dialogs(target)
 print(mode,prefix,total,sha(out))
if __name__=='__main__':
 make('zh');make('bilingual')
