"""Build the verified menu path, illustrated by the four real popup windows."""
from pathlib import Path
import html,shutil,json
here=Path(__file__).resolve().parent
work=here.parent
home=work.parent
media=home/'evidence'
def proof():
    root=work/'right2/174-connect-28912'
    sequence=[]
    for i,label in enumerate(['选项','布线偏移','角度','数值与新建'],1):
        path=root/('key5-'+str(4-i)+'.png')
        assert path.read_bytes().startswith(b'\x89PNG')
        name='174-route-level-'+str(i)+'.png'
        shutil.copyfile(path,media/name)
        sequence.append(f'<a href="evidence/{name}" target="_blank" rel="noopener"><b>{i} · {label}</b><img src="evidence/{name}" alt="17.4 交互布线右键第 {i} 层，{label}"></a>')
    return ''.join(sequence)
def appendix():
    extra=[]
    common="""Done|完成|F6
Oops|撤销上一步|F8
Cancel|取消|F9
Persistent select|持续选择
Select by Polygon|多边形选择
Select by Lasso|套索选择
Select on Path|沿路径选择
Temp Group|临时组
Reject|拒绝当前选择
Change Active Layer|切换当前层
Change Alternate Layer|切换备用层
Swap Layers|交换工作层
Multi-Line Route...|多线布线
Enhanced Pad Entry|增强焊盘引入
Design parameters...|设计参数
Options|选项
Snap pick to|吸附到
Alt Symbol|备用封装
Mirror Geometry|镜像几何图形
Mirror|镜像
Set Rotate Angle|设置旋转角度
Rotate|旋转
Cut|剪切"""
    for line in common.splitlines():
        en,cn,*keys=line.split('|')
        extra.append(('16.6',cn,en,keys[0] if keys else '','右键对照（英文）'))
    for line in ['Line lock|方向锁定','Line width|线宽','Route offset|布线偏移','Bubble|自动避让','Shove vias|推挤过孔','Gridless|无网格','Clip dangling clines|剪除悬空走线','Smooth|平滑','Extend Selection|扩展选择','Allow DRCs|允许 DRC 违规','Current grid|当前网格','No available via|无可用过孔','Null Net|未分配网络','1x width|一倍线宽','1x space|一倍间距','Line 45|45 度线段']:
        en,cn=line.split('|')
        extra.append(('16.6',cn,en,'','选项对照（英文）'))
    for line in (work/'options2/options174.tsv').read_text('utf-8-sig').splitlines():
        key,en,cn=line.split('\t')
        extra.append(('17.4',cn,en,'','侧栏词条'))
    delta=json.loads((work/'right2/output/new.json').read_text('utf8'))['zh']
    for ctx,en,cn in delta:
        if ctx=='RMBTopLevelMenu':extra.append(('17.4',cn,en,'','右键词条'))
    assert sum(1 for x in extra if x[4]=='右键词条')==138
    return extra
