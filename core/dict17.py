"""Generate extra native 17.4 Qt catalogs. Preserve proprietary context, source, mnemonic and placeholders."""
import sys, re, json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'menus'),str(here.parent/'padqa')]
import build as m, build_pad, qm
from collections import Counter
out=here.parent.parent/'resources'/'174'
def build():
 words=m.load()
 words.update({'component':'元件','components':'元件','device':'器件','room':'布局分区','padstack definition report':'焊盘栈定义报告','flowplan':'布局布线规划','view':'视图','shape':'铺铜','slide':'滑移','place':'放置','package symbol':'封装符号','pin':'引脚','via':'过孔','etch':'走线','unrats':'隐藏飞线','rats':'显示飞线','design parameters':'设计参数','route':'布线','find':'查找','color/visibility':'颜色与可见性','constraint manager':'约束管理器','cross section':'叠层管理','manufacture':'制造','gloss':'布线优化','logic':'逻辑','display':'显示','outline':'外形','autoplace':'自动布局','zoom world':'显示全图','element':'对象','new':'新建','add connect':'添加走线','done':'完成','cancel':'取消','move':'移动','copy':'复制','delete':'删除','drc':'设计规则检查','zoom fit':'适合窗口','design workflow':'设计流程'})
 rows=qm.read()
 for mode in ('zh','bilingual'):
  custom=build_pad.padEntries()
  for ctx,src,orig in rows:
   if not src or '%' in src or '\n' in src or not src.isascii() or len(src)>100 or '<' in src: continue
   if ctx in ('QMenu','QAction','RMBTopLevelMenu') or ctx.startswith(('RMBTopLevelMenu::','TopLevelMenu::')) or ctx=='TopLevelMenu':
    if m.key(src) in words and src==src.strip() and '&&' not in src:
     command={'TopLevelMenu::Setup::PolarGrid':'tbx polargrid shape','TopLevelMenu::Display':'show element','TopLevelMenu::Route::Structures':'replace via structure','TopLevelMenu::Tools::Padstack':'replace padstack','TopLevelMenu::Shape::ManualVoid':'shape void element'}.get(ctx,'')
     new=m.render(src,words,mode if ctx.startswith(('TopLevelMenu','QMenu')) else 'zh',command)
     if new!=orig and '#' not in src and m.hot(new)==m.hot(src):custom[ctx,src]=new
  for key,text in {'Last':'还原','Global visibility':'全局可见性','Layer Stackup':'叠层','On':'开启','Off':'关闭','Enable layer select mode':'启用图层选择模式'}.items():custom['CVPane',key]=text
  for key,text in {'Plan':'规划','Etch':'走线','Pin':'引脚','Via':'过孔','Drc':'DRC','All':'全部','Planes':'平面层','Conductors':'导体层','All Layers':'所有层'}.items():
   custom['CVPLayerGrid',key]=text
   custom['CVPLayerGrid','<u>'+key+'</u>']='<u>'+text+'</u>'
  for key,text in {'Start Page':'起始页','Design Workflow':'设计流程'}.items():custom['SPBMainWindow',key]=text
  for ctx,src,orig in rows:
   if ctx.startswith('TopLevelMenu') and (ctx,src) not in custom and not '%' in src and not '\n' in src:
    new=re.sub(r'\bComponent(s)?\b','元件',orig).replace('Device','器件')
    if new!=orig:custom[ctx,src]=new
  f=out/mode/'dict/customdict_zh.qm'
  qm.write(f,custom)
  assert {(a,b):c for a,b,c in qm.read(f)}==custom
  print(mode,len(custom),Counter(k[0] for k in custom).most_common(6))
  (f.parent.parent/'custom.tsv').write_text(''.join(a+'\t'+b+'\t'+c+'\n' for (a,b),c in sorted(custom.items())),encoding='utf8')
if __name__=='__main__':build()
