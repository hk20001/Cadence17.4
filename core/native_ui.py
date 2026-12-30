"""17.4 Cadence local catalogs. Translate only native caption keys."""
from pathlib import Path
import sys,zipfile,hashlib,json,re,collections
core=Path(__file__).resolve().parent
work=core.parent
home=work.parent
out=work/'right2/output'
sys.path.insert(0,str(work/'padqa'))
import qm
ctx='RMBTopLevelMenu'
parts=dict(x.split('|') for x in '''Persistent select|持续选择
Persistent Select|持续选择
Persistent off|关闭持续选择
Persistent Snap|持续吸附
Persistent snap|持续吸附
Persistent Snap Off|关闭持续吸附
Snap to|吸附到
Snap To|吸附到
Enhanced Pad Entry|增强焊盘引入
Change Active Layer|切换当前层
Change Alternate Layer|切换备用层
Working Layers...|工作层...
Working Layers|工作层
Swap Layers|交换工作层
Alt Symbol|备用封装
Alternate symbol|备用封装
Flip Dynamics|翻转预览方向
Segment|线段
Segment Type|线段类型
Segment Vertex|线段端点
Segment Midpoint|线段中点
New Segment Angle|新线段角度
Move segment(s)|移动线段
Slide conductor (prototype)|滑移导体（试用）
Quick Utilities|常用工具
Complete|完成当前操作
RF Component to shape...|射频元件转铜皮...
RF Shape to component|铜皮转射频元件
Enhanced Arc Editing|增强圆弧编辑
Via In Pad|盘中孔
Change Shape Type|更改铜皮类型
Bond Wire Vertex|键合线端点
Bond Wire Midpoint|键合线中点
Arc/Circle Center|圆弧或圆的圆心
Snap Rat T|吸附到飞线 T 接点
Select by Polygon|多边形选择
Select by Lasso|套索选择
Select on Path|沿路径选择
Select Shape|选择铜皮
Select shape|选择铜皮
Select Connected Etch Objects|选择相连的走线对象
Select symbol|选择封装
Select window region|框选区域
Quick Utilities|常用工具
Application Mode|应用模式
Application mode|应用模式
Selection set|选择集
Add Shape|添加铜皮
Change Shape Type to Dynamic|转为动态铜皮
Change Shape Type to Static|转为静态铜皮
Raise Shape Priority|提高铜皮优先级
Lower Shape Priority|降低铜皮优先级
Retain net of shapes|保留铜皮网络
Update Shape|更新铜皮
Close Shape|闭合铜皮
Defer Dynamic Fill|推迟动态填充
Global Shape Parameters|全局铜皮参数
Layer Shape Parameters|本层铜皮参数
Enable Shape Selection through Shape Fill|允许点选铜皮填充区
Shape Center|铜皮中心
Shape Edge Midpoint|铜皮边线中点
Shape Edge Vertex|铜皮边界顶点
Shape Operations|铜皮操作
Add void|添加挖空
Delete All Voids|删除所有挖空
Delete Island Voids|删除孤岛挖空
Void All|全部挖空
Bubble|自动避让
Line Types|线段类型
Line width|线宽
Add Via (on Pick)|单击添加过孔
Add Via and Advance (single-click)|添加过孔并继续（单击）
Add Via and Finish (dbl-click)|添加过孔并结束（双击）
Slide segment|滑移线段
Slide etch (prototype)|滑移走线（试用）
Ripup Existing Etch|拆除现有走线
Assign Net|分配网络
Edit Boundary|编辑边界
Edit boundary|编辑边界
Max 45 Length|最大 45° 线段长度
Min Arc Radius|最小圆弧半径
Min Corner Size|最小拐角尺寸
Shove vias|推挤过孔
Clip dangling clines|剪除悬空走线
Trim corner|修剪拐角
Figure|图形
Show|显示
Solid|实心
Show Rats|显示飞线
Show Unplanned Rats|显示未规划的飞线
Show all destination on component|显示元件上所有目标
Swap components|交换元件
Align components|对齐元件
Display Rats of Selected Components|显示所选元件的飞线
Copy Fanout to same device types|复制扇出到同类器件
Symbol Rotation Pad Entry|随封装旋转角引入焊盘
Symbol Pin Number|封装引脚编号
Move symbol origin|移动封装原点
Rename symbol|重命名封装
Refresh symbol instance|更新封装实例
Refresh symbol...|更新封装...
Free Floating Via (or Ctrl)|自由放置过孔（或按 Ctrl）
Neck Mode|缩颈模式
Route Mode|布线模式
Optimize in channel|通道内优化
Trombone|长号形
Accordion|手风琴形
Sawtooth|锯齿形
Assign Region|指定区域
Toggle|切换
Multi-Line Route...|多线布线...
Temp Group|临时组
Set Rotation Angle|设置旋转角度
Cut|剪切
Rotate|旋转
Snap Offset|吸附偏移
Next|下一个
Oops|撤销上一步
Done|完成
Finish|结束绘制
Cancel|取消'''.splitlines())
def mappings():
 official={(a,s):t for a,s,t in qm.read()}
 data=json.loads((work/'messages2/messages.json').read_text('utf8'))
 assert len(data)==2429
 terms={}
 for a,b,c in data:
  assert (a,b) in official and c and (a,b) not in terms
  # Never change report headings/data, scripting functions or command lines.
  if a in ('Reports','APD_SKILL') or '|' in b or a.endswith('_Reader') or '\x00' in b: continue
  if len(c)>640:continue
  terms[a,b]=c
 for name in ['verified.tsv','supplement.tsv','phase_verified.tsv']:
  for l in (work/'options2'/name).read_text('utf-8-sig').splitlines():
   a,b,c=l.split('\t')
   assert a in ['mini','dynshape_msm','acon_mini','sld_mini','dptune_mini']
   terms[a,b]=c
 for a in ('mini','acon_mini','sld_mini'):
  terms[a,'No available via']='无可用过孔'
  terms[a,'No available vias']='无可用过孔'
 for a,s in official:
  if a=='RMBTopLevelMenu':continue
  if a not in ('Interactive_Commands','Slide','Add_Connect','Find','Allegro1','Allegro2'):continue
  if s in ('Select element(s) to move.','Pick element to slide.','Pick first element.','Select the element(s) to copy.'):
   terms[a,s]={'Select element(s) to move.':'请选择要移动的对象。','Pick element to slide.':'请选择要滑移的对象。','Pick first element.':'请选择第一个对象。','Select the element(s) to copy.':'请选择要复制的对象。'}[s]
 for (a,s),t in official.items():
  if a!=ctx:continue
  zh=t
  for word,tr in [('Components?','元件'),('Symbol','封装'),('Devices?','器件'),('Room','布局分区'),('鼠线','飞线'),('焊盘层叠','焊盘栈'),('蚀刻','走线'),('栅格','网格')]:
   zh=re.sub(word,tr,zh)
  if zh!=t: terms[a,s]=zh
 for s,t in parts.items():
  if official.get((ctx,s))!=t:terms[ctx,s]=t
 return terms
def build():
 entries=mappings()
 sources={}
 for mode in ['zh','bilingual']:
  p=home/'resources/174'/mode/'dict/customdict_zh.qm'
  orig={(a,b):c for a,b,c in qm.read(p)}
  result=dict(orig)
  for k,t in entries.items():
   if k in result and k[0]!=ctx and result[k]!=t:print('skip prior',k);continue
   result[k]=t
  changed={k:t for k,t in result.items() if orig.get(k)!=t}
  rows=[(a,b,t) for (a,b),t in sorted(result.items())]
  dest=out/mode/'dict/customdict_zh.qm'
  qm.write(dest,result)
  assert qm.read(dest)==rows
  def escaped(s):return s.replace('\r',r'\r').replace('\n',r'\n').replace('\t',r'\t')
  (dest.parents[1]/'custom.tsv').write_bytes(''.join('\t'.join(map(escaped,row))+'\n' for row in rows).encode('utf8'))
  print(mode,len(result),len(changed),collections.Counter(k[0].partition('::')[0] for k in changed).most_common(12))
  sources[mode]=[[a,b,c] for (a,b),c in changed.items()]
 (out/'new.json').write_text(json.dumps(sources,ensure_ascii=False,indent=1),'utf8')
if __name__=='__main__': build()
