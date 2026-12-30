from pathlib import Path
import sys,re,json,hashlib
here=Path(__file__).resolve().parent
sys.path.insert(0,'C:/Cadence174ZH')
import constraint_display as cd
fontdir=here/'fonts'
fontdir.mkdir(exist_ok=True)
def read(file):
 return dict(row.split('\t',1) for row in (here.parent/'menus'/file).read_text('utf-8-sig').splitlines() if '\t' in row)
side=dict(x.split('|') for x in '''Options|选项
Visibility|可见性
Find|查找
Command|命令
Design Workflow|设计流程
Workflow|工作流程
Start Page|开始页
View|视图
Global visibility|全局可见性
Global Visibility|全局可见性
View:|视图:
Layer|层
Plan|平面
Etch|走线
Via|孔
Pin|脚
Drc|检查
All|全部
On|开
Off|关
Last|还原
Enable layer select mode|启用图层选择模式
Layer Stackup|叠层
Conductors|导体层
Planes|平面层
All Layers|所有层
Profile|轮廓
Setup|设置
Database Preparation|数据库准备
Design Preparation|设计准备
Placement|布局
Constraints|约束
Interconnect|互连布线
Manufacturing Preparation|生产准备
Manufacturing Deliverables|生产交付
Utilities|实用工具
Workspace Name:|工作区名称:
File|文件
Help|帮助
Edit|编辑
Tools|工具
Side|侧视
Front|正视
Start|开始
Drill|钻孔
Select padstack usage:|选择焊盘用途:
Select pad geometry:|选择焊盘形状:
Thru Pin|通孔引脚
SMD Pin|贴片引脚
BBVia|盲埋孔
Microvia|微孔
Drill Symbol|钻孔符号
Secondary Drill|二次钻孔
Drill Offset|钻孔偏移
Design Layers|设计层
Mask Layers|掩膜层
Summary|摘要
2D Top Padstack View|二维焊盘俯视图
2D Padstack Side Views|二维焊盘侧视图
Units:|单位:
Decimal places:|小数位数:
Mechanical|机械
Tooling|工艺
Mounting|安装
Hole|孔
Bond|键合
Finger|指
Rounded|圆角
Chamfered|倒角
Rectangle|矩形
n-Sided|正多边
Polygon|多边形'''.splitlines())
cm_extra=dict(x.split('|') for x in '''Constraint Manager|约束管理器
Worksheet Selector|工作表选择器
Worksheet|工作表
Filter|过滤器
Filter:|过滤器:
Analysis Modes|分析模式
Analysis Mode|分析模式
Design Rules|设计规则
Analyze|分析
Audit|审查
Physical Constraint Set|物理约束集
All Constraints|全部约束
Referenced CSet|引用约束集
Differential Pairs|差分对
Differential Pair|差分对
Match Group|等长组
Min Line Width|最小线宽
Max Line Width|最大线宽
Neck Width|颈缩线宽
Neck Max Length|颈缩最大长度
Net Class|网络类
Net Group|网络组
Bus|总线
Region|区域
Add|添加
Delete|删除
Create|创建
Apply|应用
Close|关闭
Cancel|取消
Clear|清除
Previous|上一个
Next|下一个
Expand All|全部展开
Collapse All|全部折叠
Select All|全选
Clear All|全部清除
Options|选项
Find|查找
Filter Objects|筛选对象
Show All|显示全部
Column Visibility|列可见性
Display Options|显示选项
Constraints|约束
Constraint Sets|约束集
Spacing Constraints|间距约束
Physical Constraints|物理约束
Object Type|对象类型
Design Name|设计名称
Set Level|设置级别
Report|报告
Reports|报告
Setup|设置
Display|显示
Update|更新
Refresh|刷新
DRC Errors|DRC 错误
Worksheet Options|工作表选项
Status|状态
Clear Results|清除结果
Override|覆盖
Ignore|忽略
Same Net Spacing|同网络间距
Manufacturing|制造
Electrical|电气约束
Physical|物理约束
Spacing|间距约束
Properties|属性
Relative Propagation Delay|相对传播延迟
Propagation Delay|传播延迟
Total Etch Length|走线总长'''.splitlines())
def clean(d):
 return {x:y for x,y in d.items() if x.isascii() and len(x.strip())>1 and all(32<=ord(k)<127 for k in x) and y!=x and '"' not in x and len(x)<96 and re.search('[一-鿿]',y)}
def generate():
 cm=cd.labels()
 for k,v in cm_extra.items():cm.setdefault(k,v)
 popup=read('popup.tsv')
 popup.update({k:v for k,v in cm_extra.items() if k not in popup})
 popup.update(dict(line.split('|') for line in Path('C:/Cadence174ZH/pcb-context-terms.txt').read_text('utf-8-sig').splitlines()))
 pad=read('pad.tsv')
 pad.update(side);pad['Via']='过孔'
 pad['Help   ']='帮助   '
 for k in ['Thru Pin','SMD Pin','Via','BBVia','Microvia','Bond Finger','Slot','Mechanical Hole','Mounting Hole','Fiducial','Tooling Hole','Die Pad']:
  pad[k+'  ']=pad[k]+'  '
 pane={k:v for k,v in side.items() if k in list(side)[:list(side).index('File')]}
 out={}
 for key,d in [('Popup',popup),('Pads',pad),('Pane',pane),('Cmgr',cm),('CmgrZH',{x:y.removesuffix(' ('+x+')') for x,y in cm.items()})]:
  dd=clean(d)
  sig=hashlib.sha256(json.dumps(dd,sort_keys=True).encode()).hexdigest()[:7]
  family='CZ '+key+' '+sig
  path=fontdir/(family.replace(' ','')+'.ttf')
  if not path.is_file():cd.build_label_font(dd,family,path,dynamic=('Snap Offset','Persistent snap') if key=='Popup' else ())
  out[key]={'file':path.name,'family':family,'captions':dd}
  print(key,len(dd),path.name,flush=True)
 (fontdir/'fonts.json').write_text(json.dumps(out,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':generate()
