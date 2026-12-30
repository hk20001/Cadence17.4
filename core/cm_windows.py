from menu16 import *
from ctypes import wintypes as W
from collections import Counter
terms=build.load()
terms.update({key.lower():zh for key,zh in (s.split('|') for s in """Across|横向
Active Script|当前脚本
Add Column|添加列
Add Column's Header|添加列标题
Add Layer Above|在上方添加层
Add Layer Below|在下方添加层
Add New Workbook|新建工作簿
Add New Worksheet|新建工作表
Add to|添加到
Alias property conflicts|别名属性冲突
Allow Docking|允许停靠
Always on Top|始终置顶
Analysis Mode|分析模式
Analysis Modes|分析模式
Analysis results|分析结果
Apply Configuration|应用配置
Apply tags to all objects|为所有对象应用标记
Apply tags to current object|为当前对象应用标记
Assembly CSet|装配约束集
Audit Electrical CSet|审查电气约束集
Audit Electrical CSets|审查电气约束集
Automatic Topology Update|自动更新拓扑
Calc|计算器
Calculate|计算
Calculate All|全部计算
Center in View|在视图中居中
Change all design unit attributes|更改全部设计单元属性
Class|类
Class-Class|类间
Clear all XNet renames|清除全部 XNet 重命名
Clear and Restore|清除并恢复
Close All|全部关闭
Collapse|折叠
Collapse All Rows|折叠所有行
Column|列
Compare|比较
Constraint Set References|约束集引用
Copy Constraints from|复制约束自
Customize Shortcut Keys|自定义快捷键
Customize Toolbars|自定义工具栏
Customize Worksheet|自定义工作表
Delay redraw|延迟重绘
Delete All Markers|删除所有标记
Delete Column|删除列
Delete Column's Header|删除列标题
Delete Workbook|删除工作簿
Delete Worksheet|删除工作表
Delete all User-Defined Columns|删除所有自定义列
Delete all User-Defined Workbooks|删除所有自定义工作簿
Delete all User-Defined Worksheets|删除所有自定义工作表
Dependencies|依赖关系
Deselect|取消选择
Design Precision|设计精度
Dock Left|停靠左侧
Dock Right|停靠右侧
Down|向下
Driver|驱动端
Driver After|后置驱动端
Driver Before|前置驱动端
Electrical CSet|电气约束集
Electrical CSets|电气约束集
Event Bar|事件栏
Expand|展开
Expand All|全部展开
Expand All Rows|展开所有行
Filter|过滤器
Filters re-apply|重新应用过滤器
Find Next|查找下一个
Find Previous|查找上一个
Formula|公式
Go to CSet|转到约束集
Go to source|转到来源
Group members|组成员
Height|高度
Hide Column|隐藏列
Hide Covered Columns|隐藏被覆盖列
Interface Editor|接口编辑器
Interface Mapping|接口映射
Interfaces|接口
Invalid Objects|无效对象
Large Icon|大图标
Layer Set|层集
Layout Bar|布局栏
Match Group|等长组
Merge|合并
Net Group|网络组
Net Interface|网络接口
Net Interfaces|网络接口
Next Bookmark|下一个书签
Next Recent View|后一视图
Next Worksheet Tab|下一工作表
Obsolete Objects|过期对象
Page Setup|页面设置
Paste Special|选择性粘贴
Physical CSet|物理约束集
Pin Pair|引脚对
Playback Script|回放脚本
Power Integrity CSet|电源完整性约束集
Power Integrity CSets|电源完整性约束集
Power Rail|电源轨
Precision|精度
Previous Bookmark|上一个书签
Previous Recent View|前一视图
Previous Worksheet Tab|上一工作表
Ratsnest Bundle|飞线束
Ratsnests Bundle|飞线束
Ravel File|Ravel 文件
Recent File|最近文件
Record Script|录制脚本
Redistribute Objects on Edge|在边线上重新分布对象
Region-Class|区域与类
Region-Class-Class|区域内类间
Remove|移除
Rename Column|重命名列
Rename Column's Header|重命名列标题
Rename Workbook|重命名工作簿
Rename Worksheet|重命名工作表
Rename XNets to highest level in hierarchy|按最高层级重命名 XNet
Report-only|仅报告
Reset Column filter|重置列过滤器
Reset all filters|重置全部过滤器
Restore From Definition|从定义恢复
Restore and Report|恢复并报告
SI Setup|信号完整性设置
Same Net Spacing CSet|同网络间距约束集
Schematic constraints|原理图约束
Select and Show Element|选择并显示对象
Set as target|设为目标
Show All Columns|显示全部列
Show Worst-case|显示最差情况
Simulations|仿真
Slide Clockwise on Edge|沿边顺时针滑动
Slide Counter-Clockwise on Edge|沿边逆时针滑动
Small Icon|小图标
Sort|排序
Spacing CSet|间距约束集
Status message|状态信息
Stay Synchronized|保持同步
Stop Recording|停止录制
Tabs On Bottom|标签置底
Tabs On Left|标签靠左
Tabs On Right|标签靠右
Tabs On Top|标签置顶
Technology File|工艺文件
Tile|平铺
Toggle Bookmark|切换书签
Tool Bar|工具栏
Tool Box|工具箱
Topology Templates|拓扑模板
Tree|树状图
Tree State|树状态
Update topology|更新拓扑
Uprev topology|升级拓扑版本
Use Pin Delay|使用引脚延时
User-Defined Measurements|自定义测量项
User-Defined Predicates|自定义条件
View Topology|查看拓扑
View Waveform|查看波形
Visible|可见
Voltage Definition|电压定义
Worksheet Customization|工作表定制
Worksheet File|工作表文件
Width|宽度
Audit|审查""".splitlines())})
def rename(title):
 label,tab,keys=title.partition('\t')
 if '_' in label or '&&' in label or not label:return title
 s=terms.get(clean(title).lower())
 if not s:return title
 mnemonic=''.join('(&'+k+')' for k in build.hot(label))
 return s+mnemonic+('...' if label.rstrip().endswith('...') else '')+tab+keys
def encode(rows):
 return b'\0'*4+b''.join(struct.pack('<H',flags)+(b'' if cmd is None else struct.pack('<H',cmd))+title.encode('utf-16le')+b'\0\0' for d,flags,cmd,title in rows)
def checksum(path):
 a,b=W.DWORD(),W.DWORD()
 if C.windll.imagehlp.MapFileAndCheckSumW(str(path.absolute()),C.byref(a),C.byref(b)):raise OSError('Checksum error')
 return a.value,b.value
def generate():
 source=src.read_bytes()
 assert hashlib.sha256(source).hexdigest()=='103b88e6ce01c1e3c82c40714cf6bdf4f935ff2f0ffa42d0f0a1cea2b8ec2a2c'
 off,start,end,signed=dialogs.pei(source)
 assert not signed
 orig=menus(src)
 expect=orig.copy()
 data=bytearray(source)
 total=Counter()
 for key,raw in orig.items():
  if key[0] not in {105,124,125,126,127,128,129,130,149,150,151,159,167,168,173,174,180,221,253,267,268,293,294,295,296,297,328,336,387,398}:continue
  rows=parse(raw)
  debug=False
  new=[]
  for depth,opt,cmd,name in rows:
   if depth==0:debug=name=='Debug'
   text=rename(name) if not debug else name
   if clean(name).lower()=='tile' and depth>1:text=name
   assert build.hot(text)==build.hot(name)
   assert text.partition('\t')[2]==name.partition('\t')[2]
   new.append((depth,opt,cmd,text))
  packed=encode(new)
  if len(packed)>len(raw):continue
  packed=packed.ljust(len(raw),b'\0')
  assert parse(packed)==new
  assert encode(rows).ljust(len(raw),b'\0')==raw
  if packed==raw:continue
  pos=source.find(raw,start,end)
  if pos<0 or source.count(raw,start,end)!=1 or data[pos:pos+len(raw)]!=raw:continue
  data[pos:pos+len(raw)]=packed
  expect[key]=packed
  total[key[0]]=sum(a!=b for a,b in zip(rows,new))
 assert total[129]>100
 dest=here/'cm16-out/consmgr.dll'
 dest.parent.mkdir(exist_ok=True)
 dest.write_bytes(data)
 if checksum(dest)[0]:
  struct.pack_into('<I',data,off,checksum(dest)[1])
  dest.write_bytes(data)
  assert checksum(dest)[0]==checksum(dest)[1]
 assert menus(dest)==expect and dialogs.dialogs(src)==dialogs.dialogs(dest)
 assert data[:off]==source[:off] and data[off+4:start]==source[off+4:start] and source[end:]==data[end:]
 print(total,len(total),sum(total.values()),hashlib.sha256(data).hexdigest())
if __name__=='__main__':generate()
