"""Compose unambiguous short, technical noun phrases. Unknown tokens fail closed."""
import re
ACRONYMS={x.lower():x for x in 'APD SIP SiP GDSII LEF DEF GDS RDL DRC DFM DFA ERC EMC EMI HDI PTH NC IC VRM DC AC RF SI PI PCB DML I/O IO IBIS HSPICE SPICE SPB DIE-I/O MCAD ECAD TSV SMT SMD BGA LGA IDF IPC CSV STEP XML ODB++ DXF PADS OLE DB PDF GND VDD VSS VCC RAM B/B DNP VIPPO GHz MHz kHz Hz USB HDMI PCIe PCI DCIR PDN FEA ESL ESR RLGC CPU CPUs OS FPC ZIF QFN DIP SPEF LVS SPF LSF OCA OCL SDR TVS FET LDO ODB GB ASCII PVS CPW 3D 2D HDL 3DX GDI APD+ XNet CML IBIS-AMI LSF GPIB SKILL PSpice AXI RLC RL DFT WLCSP LPI AGND PGND PCB SIwave'.split()}
ATOMS={
'limit':'限制','outer':'外部','solder':'焊料','lower':'下方','upper':'上方','min':'最小','max':'最大','maximum':'最大','minimum':'最小','ground':'接地',
'inner':'内部','default':'默认','board':'板','command':'命令','origin':'原点','routing':'布线','assembly':'装配','trace':'走线','pointer':'指针','multi':'多',
'back':'背面','pin':'引脚','die':'裸片','new':'新增','last':'末','first':'首个','second':'第二','initial':'初始','final':'最终','old':'原','center':'中心',
'component':'元件','components':'元件','row':'行','column':'列','increment':'增量','reference':'参考','current':'当前','start':'起始','end':'结束','input':'输入','output':'输出',
'conductor':'导体','top':'顶部','bottom':'底部','row count':'行数','space':'间距','horizontal':'水平','vertical':'垂直','alignment':'对齐','class':'类','body':'主体','class name':'类名',
'pin name':'引脚名','line':'线','net':'网络','signal':'信号','bond':'键合','total':'总','package':'封装','x':'X','y':'Y','z':'Z','x-axis':'X轴','y-axis':'Y轴','z-axis':'Z轴',
'from':'','to':'','setting':'设置','advanced':'高级','auto':'自动','all':'所有','no':'无','single':'单','selection':'选择','other':'其他','user':'用户','type':'类型',
'width':'宽度','height':'高度','xsection':'叠层','clearance':'净距','batch':'批量','icon':'图标','existing':'已有','same':'同一','allowed':'允许的','netlist':'网表',
'enter':'输入','drawing':'图纸','view':'视图','differential':'差分','on':'','off':'','line segment':'线段','line segments':'线段','corner':'拐角','control':'控制','line width':'线宽',
'thermal':'散热','thermal relief':'热焊盘','thermal pad':'热焊盘','bottom layer':'底层','top layer':'顶层','start layer':'起始层','end layer':'结束层',
'first layer':'首层','last layer':'末层','data rate':'数据速率','layer stack':'叠层','bond finger':'键合指','bond fingers':'键合指','bond wire':'键合线','bond wires':'键合线',
'coupled line':'耦合线','coupled lines':'耦合线','planning':'规划','schematic':'原理图','other':'其他','signal layer':'信号层','shape':'铜皮','shapes':'铜皮',
'design rules':'设计规则','design rule':'设计规则','ground net':'地网络','ground nets':'地网络','placement':'布局','breakout':'引出','grid':'网格','line lock':'方向锁定',
'plane':'平面','electrical':'电气','physical':'物理','device':'器件','clock':'时钟','cap':'端头','segment':'线段','etch':'布线','via':'过孔','package symbol':'封装符号',
'blind via':'盲孔','blind vias':'盲孔','buried via':'埋孔','buried vias':'埋孔','lead':'引线','tool':'工具','interface':'接口','micro via':'微孔','lead frame':'引线框架',
'backup':'备份','underpass':'下穿','stacked':'堆叠','fanout':'扇出','begin':'起始','thru':'通孔','shape fill':'铜皮填充','strip':'条带','fill':'填充','back drilling':'背钻',
'power':'电源','power integrity':'电源完整性','signal integrity':'信号完整性','wire':'线','point':'点','working':'工作','mounting':'安装','offset':'偏移','close':'关闭',
'subclass':'子类','object':'对象','test':'测试','maximum length':'最大长度','number':'编号','step size':'步长','constraint':'约束','constraints':'约束',
'pin pair':'引脚对','drc errors':'DRC 错误','global':'全局','application':'应用','loc':'位置','path':'路径','drill':'钻孔','via count':'过孔数','pad count':'焊盘数',
'phase':'相位','mode':'模式','usage':'用量','error':'错误','warning':'警告','status':'状态','value':'值','run':'运行','class':'类','check':'检查',
'pad shape':'焊盘形状','hole shape':'孔形','shape name':'铜皮名','chip':'芯片','stackup':'叠层','stripline':'带状线','oscillator':'振荡器',
'target':'目标','point':'点','marker':'标记','type':'类型','base':'基准','dielectrics':'介质','dielectric':'介质','area':'区域','manhattan':'曼哈顿',
'output directory':'输出目录','input directory':'输入目录','register':'寄存器','bump':'凸点','power plane':'电源平面','no.':'数量','distance':'距离',
'pair':'对','circuit':'电路','regions':'区域','pointer':'指针','logic':'逻辑','thermal relief':'热焊盘','board geometry':'板级图形','active':'当前','text':'文字',
'logic net':'逻辑网络','logic nets':'逻辑网络','pcb editor':'PCB 编辑器','unused':'未用','existing':'现有','spice':'SPICE','drill legend':'钻孔图例',
'escape':'引出','zones':'区域','stub':'残桩','package outline':'封装轮廓','conductor layer':'导体层','relative':'相对','mask':'掩膜','working layer':'工作层',
'preview':'预览','file':'文件','file name':'文件名','region':'区域','delay':'延迟','window':'窗口','gate':'门','type':'类型','constraint set':'约束集',
'pin group':'引脚组','model name':'模型名','class selection':'类选择','trace width':'线宽','buffer':'缓冲器','side':'侧面','transmission line':'传输线',
'minimum spacing':'最小间距','widths':'宽度','lengths':'长度','properties':'属性','runs':'运行','default value':'默认值','append':'追加','material':'材料',
'segment':'线段','card':'卡','document':'文档','signal name':'信号名','active layer':'当前层','auto':'自动','read':'读取','high speed':'高速',
'single ended':'单端','relief':'避让','test point':'测试点','test points':'测试点','reference designator':'位号','pulse':'脉冲','progress':'进度','temperature':'温度',
'no':'无','name':'名称','layout':'布局','input file':'输入文件','cutoff':'截止','pin count':'引脚数','file format':'文件格式','routing layer':'布线层',
'number of':'','current source':'电流源','copper':'铜','simulation':'仿真','defined':'定义','select':'选择','group':'组','order':'顺序','source':'源','set':'设置',
'and':'和','or':'或','only':'','value':'值','edge':'边缘','sheet':'图纸','tab':'选项卡','zone':'区域','enable':'启用','disable':'禁用',
}
BLOCKED={'it','is','on','of','for','and','by','in','to','at','or','if','not','from','with','the','as','no','all','only','any','can','should','shall','that','its','may','to','will','off','but','between','over','replace','fail'}
def build_terms(terms):
    atoms={k:v.rstrip('：:.') for k,v in terms.items() if re.fullmatch(r'[a-z][a-z0-9\-]*(?: [a-z][a-z0-9\-]*){0,2}', k) and len(v)<9 and (len(k)>2 or len(v)<4)}
    atoms.update(ATOMS)
    atoms.update(ACRONYMS)
    return atoms

def phrase(k,atoms):
    m=re.fullmatch(r'pin\s*([0-9]{1,3})( net)?',k)
    if m:return '引脚'+m[1]+('网络' if m[2] else '')
    m=re.fullmatch(r'(?:ground|gnd)\s*([0-9]{1,3})',k)
    if m:return '地'+m[1]
    m=re.fullmatch(r'(.+) at pin\s*([0-9]{1,2})',k)
    if m and m[1] in atoms:return '引脚'+m[2]+'处'+atoms[m[1]]
    extra=''
    suffix=re.fullmatch(r'(.+) \(([a-z]{1,2}\d?|[a-z]+/[a-z]+|[a-z]{3,5})\)',k)
    if suffix and suffix[2] in (*ACRONYMS,'x','y','z','s','v','w','h','l','d','e','t','r','a','b','c','mm','mil','mils','um','ns','ps','db','deg','ohm','ohms','kv','mv','ma'):
        unit=suffix[2]
        extra='('+ACRONYMS.get(unit,unit if len(unit)>1 else unit.upper())+')'
        k=suffix[1]
    qty=re.fullmatch(r'(?:number of|# of|no\. of) (.*)',k)
    if qty:k=qty[1];extra='数量'+extra
    elif k.endswith(' only'):k=k[:-5];extra='（仅限）'+extra
    elif k.startswith('list of '):k=k[8:];extra='列表'+extra
    elif k.startswith('type of '):k=k[8:];extra='类型'+extra
    elif k.startswith('all '):pass
    if len(k)>56 or not re.fullmatch(r'[a-z0-9]+(?: [a-z0-9]+){0,5}',k):return
    chunks=k.split()
    if len(chunks)==1 and not extra:return
    if not BLOCKED.isdisjoint(chunks):return
    a=0;words=[]
    while a<len(chunks):
        for n in range(min(3,len(chunks)-a),0,-1):
            t=' '.join(chunks[a:a+n])
            if t in atoms and atoms[t]:
                words.append(atoms[t]);a+=n;break
        else:
            if re.fullmatch(r'\d{1,3}',chunks[a]) or re.fullmatch(r'[xyz]\d',chunks[a]):
                words.append(chunks[a].upper());a+=1
            else:return
    if len(words)>4 or len(words)==1 and not extra:return
    s=''.join(words)+extra
    if re.search(r'([\u4e00-\u9fff]{2,})\1',s):return
    if not re.search(r'[\u4e00-\u9fff]',s):return
    if s.endswith('（仅限）'):s='仅'+s[:-4]
    return s
