"""Build the offline report from real menu dumps and local validation snapshots."""
import html,json,re,sys,shutil,zipfile,hashlib
from pathlib import Path
from xml.etree import ElementTree as ET
from collections import Counter
here=Path(__file__).resolve().parent
work=here.parent
home=work.parent
sys.path.insert(0,str(work/'menus'))
import qa
import context_report
media=home/'evidence'
media.mkdir(exist_ok=True)
photos=[
('174-cm','tests/174-live-cmphys/dialog0.png','17.4 约束管理器','样板实测'),
('166-cm','tests/166-live-cmphys/dialog0.png','16.6 约束管理器','样板实测'),
('174-connect','right2/174-connect-25992/main.png','17.4 布线选项','右侧参数实测'),
('166-connect','right2/166-connect-27960/main.png','16.6 布线选项和提示','右侧参数及左下角命令区'),
('174-slide','right2/174-slide-28648/main.png','17.4 滑移选项','右侧参数实测'),
('166-slide','right2/166-slide-36388/main.png','16.6 滑移选项和提示','右侧参数及左下角命令区'),
('174-popup-move','right2/174-move-26912/pop0.png','17.4 移动右键','安装后实测'),
('166-popup-move','right2/166-move-24696/pop0.png','16.6 移动右键','仍为英文'),
('174-popup-shape','right2/174-shape-37952/pop0.png','17.4 铺铜右键','安装后实测'),
('174-popup-slide','right2/174-slide-28648/key1-0.png','17.4 滑移右键选项','安装后实测'),
('174-delay','right2/174-delay-16944/main.png','17.4 延时调长','安装后实测'),
('166-smi-move','right2/166-move-24696/main.png','16.6 移动操作提示','左下角命令区'),
('174-capture-live','tests/capture-174-31216/sheet-0.png','17.4 Capture 原理图','CMOSCPU 样例实测'),
('166-capture-live','tests/capture-166-16652/sheet-0.png','16.6 Capture CIS 原理图','CMOSCPU 样例实测'),
('174-spice','tests/sim-174-pspice-4400/main-0.png','17.4 PSpice A/D','空白窗口实测'),
('166-spice','tests/sim-166-pspice-30440/main-0.png','16.6 PSpice A/D','空白窗口实测'),
('174-aa','tests/sim-174-pspiceaa-42268/main-0.png','17.4 PSpice 高级分析','空白窗口实测'),
('166-aa','tests/sim-166-pspiceaa-22548/main-0.png','16.6 PSpice 高级分析','空白窗口实测'),
('174-pad','tests/174-live-pad/main.png','17.4 焊盘栈编辑器','空白焊盘实测'),
('166-pad','tests/166-live-pad/main.png','16.6 焊盘设计器','空白焊盘实测'),
('174-prm','tests/174-live-prm/dialog0.png','17.4 设计参数','样板实测'),
('174-status','tests/174-live-status/dialog0.png','17.4 设计状态','样板实测'),
('174-cap','capture-probe/resource-174-pcb-netlist-zh.png','17.4 Capture 网表','资源模板预览'),
('166-cap','capture-probe/resource-166-archive-zh.png','16.6 Capture 归档工程','资源模板预览'),
('174-move','tests/174-live-move/main.png','17.4 移动与查找面板','私有桌面仅检查控件'),
('166-move','tests/166-live-move/main.png','16.6 移动与查找面板','私有桌面仅检查控件')]
cards=''
for key,source,title,kind in photos:
 f=work/source
 assert f.read_bytes().startswith(b'\x89PNG')
 shutil.copyfile(f,media/(key+'.png'))
 cards+=f'<a class="shot" href="evidence/{key}.png" target="_blank" rel="noopener"><div><b>{title}</b><small>{kind} ↗</small></div><img loading="lazy" src="evidence/{key}.png" alt="{title}"></a>'
def clean(x):
 return re.sub(r'^\&|\(&.\)|\.{3}$','',x).strip()
def original(x):
 en=qa.eng(x)[0]
 return (en if en!=x else x).replace('&','').rstrip('.').strip()
index=[]
for v,zdir,edir in [('16.6','166-final-zhQA-home',None),('17.4','174-final-zhCN-home','174-bi-final-biCN-home')]:
 orig,final=qa.pairs(work/'tests'/zdir)
 if edir:orig=qa.pairs(work/'tests'/edir)[1]
 assert len(final)==len(orig)
 for pos,z in final.items():
  if not z.caption or z.dynamic or z.command.startswith("opencd") or re.search(r'[a-zA-Z]:[/\\]',z.caption):continue
  e=orig[pos]
  assert z.kind==e.kind
  assert z.command==e.command or ('apply_setting' in z.command and 'apply_setting' in e.command)
  assert qa.ZH.search(z.caption),z.caption
  ch=' › '.join(map(clean,z.trail+(z.caption,)))
  en=' › '.join(original(x) for x in e.trail+(e.caption,))
  cmd=z.command if re.fullmatch(r'[a-zA-Z0-9_ .+-]{1,64}',z.command) else ''
  index.append((v,ch,en,cmd,'Allegro PCB'))
assert len(index)==1071,len(index)
def normalize(label):
 return re.sub(r'\s*\(_.\)$','',label.strip().rstrip('.')).replace('_','').strip()
def append_xml(v,app,zh,en,ch=(),eng=()):
 for a,b in zip(zh.findall('menuItem'),en.findall('menuItem'),strict=True):
  assert a.attrib==b.attrib and a.findtext('id')==b.findtext('id') and a.findtext('accel')==b.findtext('accel')
  if not b.findtext('label'):continue
  cn=ch+(normalize(a.findtext('label')),)
  orig=eng+(normalize(b.findtext('label')),)
  index.append((v,' › '.join(cn),' › '.join(orig),b.findtext('accel') or '',app))
  if b.find('children') is not None:append_xml(v,app,a.find('children'),b.find('children'),cn,orig)
with zipfile.ZipFile(home/'package.zip') as z:
 sets=json.loads(z.read('manifest.json'))['versions']
 assert {v:len(c['files']) for v,c in sets.items()}=={'174':1394,'166':1333}
 for ver,c in sets.items():
  v=ver[:2]+'.'+ver[2]
  for rel,choices in c['files'].items():
   if not rel.startswith('share/orResources/') or not rel.endswith('.xml'):continue
   app={'OrCAD_Capture':'Capture','OrCAD_PSpice':'PSpice','OrCAD_ModelEd':'Model Editor','OrCAD_PSpiceAA':'高级分析'}.get(Path(rel).parts[2])
   if not app:continue
   a,b=(ET.fromstring(z.read(choices[mode])) for mode in ['zh','en'])
   for menu in b.findall('orPrmMenu'):
    name=menu.attrib['name']
    zh=a.find('orPrmMenu[@name="'+name+'"]')
    x,y=(('扩展菜单',),('Extended',)) if name=='Extended' else ((),())
    append_xml(v,app,zh,menu,x,y)
assert len(index)==2775
index.extend(context_report.appendix())
print(Counter((row[0],row[4]) for row in index))
raw=json.dumps(index,ensure_ascii=False).replace('<','\\u003c')
page='''<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cadence 中文管理器 · 交付与验收</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f7f8;color:#193344;font:15px/1.75 "Microsoft YaHei UI","Microsoft YaHei",sans-serif}
main,header>div{max-width:1080px;margin:auto;padding:0 28px}header{background:#102f3c;color:white;padding:38px 0 34px;border-top:5px solid #46bbae}
header p{color:#d9f1ef;margin-bottom:0}h1{font-size:32px;letter-spacing:1px;line-height:1.24;margin:10px 0 16px}
h2{font-size:21px;margin:32px 0 12px}h3{font-size:17px}a{color:#006d69;text-decoration:none}a:hover{text-decoration:underline}
nav{display:flex;gap:20px;flex-wrap:wrap;padding:14px 0;border-bottom:1px solid #d1dfe5}
.box,.shot,.search{display:block;background:white;border:1px solid #dae3e8;padding:15px 20px;border-radius:12px}
table{width:100%;border-collapse:collapse;text-align:left;font-size:14px}th,td{padding:11px;border-bottom:1px solid #e1e9ea;vertical-align:top;overflow-wrap:anywhere}
tr:last-child td{border:0}th{color:#146660}th:first-child{min-width:85px}p{margin:8px 0}small,.sub{font-size:13px;color:#506b79}header small{color:#78e3d5;letter-spacing:2px}
.warn{border-left:4px solid #c7862b;padding:12px 18px;background:#fff6e6;color:#644418;margin:16px 0}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.shot{padding:13px;min-width:0}
.shot div{display:flex;justify-content:space-between;gap:4px;align-items:center;flex-wrap:wrap;margin:0 0 8px}
.shot img{display:block;width:100%;height:240px;object-fit:contain;object-position:top center;background:#eff3f4;border:1px solid #d9e2e6}
.shot:nth-child(-n+2) img{object-fit:cover;object-position:top left;height:170px}
.pathpics{display:flex;align-items:start;gap:24px;flex-wrap:wrap;margin:15px 0 8px}
.pathpics a{display:block;padding:0 6px}.pathpics img{display:block;margin-top:6px;max-width:100%}
.pathpics b{font-size:14px}.fine{border-left:4px solid #198579;background:#ebf8f5;padding:12px 16px}
input,select,button{border:1px solid #c2d2db;border-radius:7px;background:white;font:inherit;color:#193344;padding:7px 10px;min-width:0}
input{flex:1}button{cursor:pointer;color:#006b67}.row{display:flex;gap:9px;align-items:center;flex-wrap:wrap}
#matches{max-height:430px;overflow:auto}#matches th{position:sticky;top:0;background:#f5faf9}code{color:#31536b;word-break:break-all}
details{padding:14px 0}summary{font-weight:600;cursor:pointer}footer{font-size:13px;padding:28px 0 48px;color:#58727e}
@media(max-width:720px){main,header>div{padding:0 12px}.grid{grid-template-columns:1fr}.box,.search{padding:10px}input{flex-basis:100%}th,td{padding:7px 4px}h1{font-size:26px}}
</style>
<header><div><small>CADENCE · 17.4 / 16.6</small><h1>中文界面与菜单速查</h1><p>本机版 · 2026 年 12 月 30 日复测 · 默认中文优先</p></div></header>
<main>
<nav><a href="#context">右键和选项</a><a href="#use">使用方法</a><a href="#scope">适配范围</a><a href="#search">菜单速查</a><a href="#images">实测画面</a><a href="#verify">验证与恢复</a></nav>
<h2 id="context">17.4 交互布线的四层右键菜单</h2>
<div class="box"><p>运行“添加走线”后，在画布上右键打开“选项”，依次展开“布线偏移”和“角度”。下面四张图来自同一次实测。只展开菜单，没有执行“新建”。</p>
<div class="pathpics">POPUP_STEPS</div>
<p class="fine"><b>17.4</b> 已补充或修订 2,485 条词典记录，包括 138 条右键、318 条工具提示。51 条右侧选项中，31 条已在样板上看到中文。其余条目通过资源校验，未逐项触发。部分下拉值如 No available via 仍显示英文。</p>
<p><b>16.6</b> 已补充 742 条操作和错误提示、25 条约束管理器每日提示。实测布线、移动和滑移时，命令区显示了中文提示。内置右键和部分运行时参数仍然是英文。可在<a href="#search">下方速查</a>中选择“16.6”查看右键和选项对照。</p>
<p class="sub">两版均调整了 5 份命令表单，每版修改 16 处显示文字。网络名、层名、数值和下拉选项的内部返回值保持原样。资源条数不等于界面实测覆盖率。</p></div>
<h2 id="use">用原来的快捷方式打开</h2>
<div class="box"><p>先保存工程，正常退出再打开 Cadence。已经打开的窗口不会自动切换。平时不用打开管理器。</p>
<p>需要切换语言时，打开桌面的 <b>Cadence 中文管理器</b>，选择版本和语言，点击“应用”。“检查”会核对当前安装状态。每个版本都能单独切换。</p>
<p class="sub">中英双语主要用于主菜单，窄控件以中文为主。英文会切回英文资源。恢复安装前会找回原有汉化和旧表单。不要同时运行旧汉化工具。</p></div>
<h2 id="scope">这次改了哪些地方</h2>
<div class="box"><table><thead><tr><th>模块</th><th>17.4</th><th>16.6</th></tr></thead><tbody>
<tr><td>PCB 编辑器</td><td>启用随安装包提供的中文词典，补充菜单、右键、可见性与焊盘界面用语。新增 1,371 个表单，保留原有 6 个。</td><td>使用原生 SKILL 菜单接口，新加 1,294 个表单，保留原有状态表单。部分停靠栏标题仍为英文。</td></tr>
<tr><td>菜单层级</td><td>样板的一级到四级分别为 15、230、352、7 项，共 604 项含中文。</td><td>样板的一级到四级分别为 15、201、244、7 项，共 467 项含中文。</td></tr>
<tr><td>约束管理器</td><td>实测顶部菜单、工作表导航和物理约束表头。限定控件使用专用字体，底层文字及复制结果可能仍为英文。</td><td>菜单和表头已汉化，保留工作簿、工作表和左侧导航的内部英文名称。已打开物理和间距表格。</td></tr>
<tr><td>焊盘工具</td><td>用途、形状、页签、钻孔、图层和常用选项。部分摘要、示意图和底部动态状态仍为英文。</td><td>参数、图层和新建焊盘等对话框已汉化。File、Reports、Help 和动态钻孔直径提示保留英文。</td></tr>
<tr><td>Capture</td><td>常规版 535 个菜单标题、487 处提示和替代标签，另有网表、反向标注与复用模块的部分对话框。同步适配已安装的 TI 版和查看器的菜单与提示。</td><td>479 个菜单标题、461 处提示，补充归档、仿真、网表等模块对话框。CIS 和 PSpice 扩展分别更新 225、298 处菜单文字。原有中文网表页保留。</td></tr>
<tr><td>仿真工具</td><td>PSpice A/D、模型编辑器和高级分析分别更新 163、65、123 处菜单标题，共 365 处提示。TI 版另有 148 处菜单标题和 178 处提示。</td><td>PSpice A/D、模型编辑器和高级分析分别更新 156、64、119 处菜单标题，共 362 处提示。</td></tr>
</tbody></table><p class="sub">菜单统计来自 PCB 样板运行时导出，排除分隔线和最近文件路径。已对比菜单层级与命令标识，未逐项执行生产命令。表单数量按文件统计，动态数据和未匹配提示可能继续显示英文。</p></div>
<div class="warn"><b>验收限制</b><p>16.6 的“设计参数”和“状态”在本次隔离桌面测试中会使测试进程退出。切回安装前、使用原版表单也能复现。未在你的工作桌面测试，原因尚未确定。首次使用这两项前建议保存工程。</p>
<p>两个版本均已在独立测试环境打开原厂 CMOSCPU 工程副本并切到原理图。16.6 未再出现重复的英文顶层菜单。17.4 的扩展仍另列 File、Edit、Accessories 和 Help，右侧 Find 等面板仍有英文。保留已签名扩展及两版 Capture 主程序。</p>
<p>两版 PSpice A/D 和高级分析的空白窗口已实测，停靠面板等仍有英文。两版模型编辑器在隔离环境中启动后退出，换回原版菜单 XML 也一样，原因未明。模型编辑器、17.4 查看器和 TI 版只通过了资源检查。</p>
<p>只检查界面和资源。未打开用户工程，未执行设计保存、网表生成、反向标注或实际仿真。</p></div>
<h2 id="search">按菜单名称找位置</h2>
<div class="search"><div class="row"><input type="search" aria-label="菜单搜索" id="q" placeholder="输入选项名称、Slide 或快捷键"><select id="app" aria-label="选择模块"><option value="">全部模块</option><option>Allegro PCB</option><option>右键词条</option><option>侧栏词条</option><option>右键对照（英文）</option><option>选项对照（英文）</option><option>Capture</option><option>PSpice</option><option>Model Editor</option><option>高级分析</option></select><select id="ver" aria-label="选择版本"><option value="">两个版本</option><option>17.4</option><option>16.6</option></select><button id="clear">清空</button><small id="total"></small></div>
<p class="sub">“右键词条”和“侧栏词条”列出 17.4 的部分词典记录。“对照（英文）”供 16.6 英文控件查阅，未计入已汉化菜单。</p>
<div id="matches"><table><thead><tr><th>版本</th><th>模块</th><th>中文路径</th><th>英文路径</th><th>命令或快捷键</th></tr></thead><tbody id="result"></tbody></table></div><p class="sub">本机离线查询。PCB 的 1,071 项来自样板菜单导出，Capture 与仿真工具的 1,704 项来自标准版菜单资源。部分命令只在特定编辑模式、许可证或选中对象下显示。“扩展菜单”包含右键项。表中省略包含文件路径或参数的命令。</p></div>
<h2 id="images">实测画面与模板预览</h2>
<p class="sub">点开图片查看原始尺寸。隔离桌面的图形区可能留白或出现残影。Capture 原理图来自真实运行窗口，网表和归档对话框为单独渲染的资源模板。</p>
<div class="grid">CARDS_HERE</div>
<h2 id="verify">验证与恢复</h2><div class="box"><p>两个版本共管理 2,727 个文件位置，其中 17.4 有 1,394 项，16.6 有 1,333 项。文件校验包含对应内容或应当不存在的状态。管理器在副本上通过四种模式、分版切换、重复应用、冲突保护、模拟写入失败和逐字节恢复测试。</p>
<p>只在启动和菜单重建时按需处理菜单，不会在后台定时扫描窗口。不改系统缩放、鼠标坐标或工程文件。17.4 使用五个当前用户专用字体，样式限定在相关控件，保留原系统默认字体。</p>
<details><summary>查看安装与备份说明</summary>
<p>本机安装位置为 <code>C:\\CadenceZH</code>。管理器自带独立 Python 运行环境。保留整个目录，尤其是 <code>package.zip</code>、校验文件、<code>resources</code> 和 <code>runtime</code>。恢复时请先关闭所选版本的 Cadence，再选择“恢复安装前”。</p>
<p>资源包限定这台设备的安装版本，含原始资源备份。16.6 涉及约束管理器菜单资源、焊盘设计器对话框资源、Capture 部分 DLL 和 OCX。17.4 涉及 3 个未签名 OCX。两版均保留 PCB 编辑器和 Capture 主程序。仿真工具只改菜单 XML 内的显示文字。若安装补丁后提示冲突，请保留原文件，不要强制覆盖。</p>
<p>如需恢复管理器本身，将本机恢复包解压到 <code>C:\\CadenceZH</code> 后运行 <code>CadenceZH.exe</code>，先检查再选择模式。不要复制到其他电脑或对外分发。</p></details></div>
<footer>本机中文适配 · 非 Cadence 官方语言包 · 报告显示交付时的覆盖范围，当前语言以管理器检查结果为准。</footer></main>
<script>
const data=ROWS_HERE;
const el=id=>document.getElementById(id);
function filter(){
 const k=el('q').value.trim().toLowerCase().split(/\\s+/), v=el('ver').value;
 const app=el('app').value;
 const a=data.filter(r=>(!v||r[0]===v)&&(!app||r[4]===app)&&k.every(x=>r.join(' ').toLowerCase().includes(x)));
 el('total').textContent=a.length+' 项';
 const f=document.createDocumentFragment();
 for(const row of a){let tr=document.createElement('tr');for(const i of [0,4,1,2,3]){let td=document.createElement('td');td.textContent=row[i];tr.appendChild(td)}f.appendChild(tr)}
 el('result').replaceChildren(f);el('matches').scrollTop=0;}
el('q').oninput=filter;el('ver').onchange=el('app').onchange=filter;el('clear').onclick=()=>{el('q').value='';el('ver').value='';el('app').value='';filter()};filter()
</script></html>'''
(home/'report.html').write_text(page.replace('POPUP_STEPS',context_report.proof()).replace('CARDS_HERE',cards).replace('ROWS_HERE',raw),encoding='utf8')
print(len(index),'lookup rows',len(photos)+4,'verified images')
for x in index:
 if x[3] in ['cmgr','slide']:print(x)
