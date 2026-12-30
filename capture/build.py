"""Build in separate staging tree. Refuse any unrecognised source or signed module.
Only declared standard dialog captions change. Never execute Capture or load executable code.
"""
from dialogs import *
from terms import key,lex
from capture_xml import generate
from collections import defaultdict
DICT=lex()
DICT.update({'create or update pcb editor board (netrev)':'创建或更新 PCB 板文件 (Netrev)','ignore fixed property':'忽略 FIXED 属性','allow etch removal during eco':'ECO 时允许移除走线','shape':'形状','symbols':'符号','new project':'新建工程','format':'格式','line width':'线宽','absolute':'绝对','incremental':'增量','unconditional':'无条件','target':'目标','solid':'纯色','outline':'轮廓','power':'电源','reference':'位号','normal':'常规','convert':'转换','grid':'网格','netgroup':'网络组','drc markers':'DRC 标记','place changed components':'原位放置变更的元件','drawing type':'图纸类型','netlist files directory':'网表目录','filter':'过滤器','products':'产品','rotation':'旋转','save as':'另存为','part number':'料号'})
SKIP={'capture','edif','verilog','verilog hdl','vhdl','pspice','dxf','layout','spice','ohdl','xnf','fpga','pcb','edif 2 0 0','c','d','x','y','hiz'}
SPECIAL={1:(11,15,130,11),6:(13,75,75,12),9:(13,92,78,10),
 13:(14,131,74,12),16:(14,149,74,12),22:(14,194,110,11),
 23:(127,194,45,10),24:(175,194,65,10),25:(245,194,48,10),
 27:(26,216,137,10),28:(166,216,133,10),29:(26,228,137,10),30:(166,228,133,10),
 32:(166,240,134,13)}
SKIP_PAGE=re.compile(r'copyright|<About|about (?:dlg|prod)|licensed|license |lite mode|lite edition|product (configuration|choices)|IDD_DEMOMODE|version \?\?',re.I)
def hashof(b):return sha256(b).hexdigest()
def accel(s):return re.findall(r'&([^\s&])',s.replace('&&','').upper())
def tokens(s):return re.findall(r'%\d+|%\w|\bCtrl\b',s,re.I)
def translated(t):
    if not eligible(t):return None
    s=t.label;word=key(s)
    if not word or word in SKIP or len(word)<2:return None
    text=DICT.get(word)
    if not text:return None
    # Preserve all accelerators, placeholders, punctuation that indicates a subdialog.
    for a in accel(s):
        if not re.fullmatch('[A-Z0-9]',a):return None
        text+='(&'+a+')'
    if s.rstrip().endswith('...'):text+='…'
    elif s.rstrip().endswith(':'):text+='：'
    if tokens(s)!=tokens(text) or accel(s)!=accel(text):return None
    if text.encode('gbk').decode('gbk')!=text:return None
    return text
SHORT={
 'current directory':'当前目录','create dir':'建目录','output file':'输出','view output (.swp) file':'查看 .SWP 文件',
 'device/net/pin name char limit':'器件/网/引脚名长度上限',
 'check the design for the following: - duplicate references - cross schematic reuse annotations - inconsistent reuse annotations':'检查重复位号、跨图复用标注及复用标注不一致',
 'name':'名','report file':'报告','netlist file':'网表','netlist file 1':'网表 1','netlist file 2':'网表 2',
 'use default':'用默认值','part':'元件','edit':'编辑','line style':'线型','nettype':'网类型',
 'color':'颜色','power':'电源','any pspice model':'任意模型','check normal convert view sync':'检查常规与转换视图同步',
 'run electrical rules':'电气规则检查','run physical rules':'物理规则检查','use config file':'用配置文件',
 'report off-grid objects':'报告离网格对象','parts per pkg':'单元数','open in excel':'在 Excel 打开',
 'docking place part':'停靠元件窗','search toolbar':'搜索栏','fill text':'填充文字','add library':'添加库',
 'descend (hierarchical)':'进入下层','name only':'仅名称','value only':'仅值','find what':'查找',
 'color editor':'颜色编辑','net aliases':'网络别名','font':'字体','next tip':'下一条','previous tip':'上一条',
 'show tooltips':'显示提示','unconditional reference update':'重编全部位号','toolbar name':'工具栏名',
 'file name':'文件名','list files of type':'类型','change dir':'改目录','custom colors':'自定义色',
 'basic colors':'基本色','sat':'饱和','lum':'亮度','user property for case':'大小写属性','visible':'可见'
}
def width_ok(t,txt,rect):
    if t.idx==-1:return True
    w,h=rect[2:]
    if not w or not h:return False
    isbutton=t.cls in (128,'Button','BUTTON')
    pad=11 if isbutton and t.style&15 in (2,3,4,5,6,7,9) else (4 if isbutton else 0)
    n=sum(1 if ord(ch)<128 else 2 for ch in txt.replace('&',''))
    multiline=not isbutton and t.style&31 in (0,1,2) or isbutton and t.style&0x2000
    lines=max(1,h//9) if multiline else 1
    return n*4 <= (w-pad)*lines+2
def fit(t,txt,rect,nt):
    if nt:return txt
    # Small legacy dialogs measured with their own fonts on a private desktop.
    if t.label in ('Name:', 'Parent:', 'Family:', 'Toolbars:', 'Toolbar name:'):
        txt=txt.rstrip('：')
    if t.label in ('Print','Font','Path') and rect[2]<=15:return None
    if t.label=='Edit' and rect[3]<8:return None
    txt={'Master':'主','FlatNets':'展平网','Use Instance(Preferred)':'元件实例（首选）',
         'Match Case':'区分大小写',
         'Print all colors in black':'全部打印为黑色'}.get(t.label,txt)
    if t.label=='Match Case' and rect[2]<=50: return None
    opts=[txt,txt.rstrip('：')]
    word=key(t.label)
    if word in SHORT:
        opts.append(SHORT[word]+''.join('(&'+a+')' for a in accel(t.label))+('…' if t.label.rstrip().endswith('...') else ''))
    if word=='edit' and txt.endswith('…'):opts.append(txt[:-1])
    for opt in opts:
        if width_ok(t,opt,rect):return opt
    return None
def translate_dialog(b,nt=False):
    ts=list(parse(b))
    if SKIP_PAGE.search(' '.join(t.label for t in ts if isinstance(t.label,str))):return b,[],[]
    if nt:assert len(ts)==34 and ts[4].cid==1000 and ts[4].label=='&Create PCB Editor Netlist'
    mapping={};skips=[]
    for t in ts:
        zh=translated(t)
        if zh:
            rect=SPECIAL.get(t.idx,t.rect) if nt else t.rect
            short=fit(t,zh,rect,nt)
            if not short:
                skips.append((t.idx,t.label,zh,'width'))
                continue
            mapping[t.idx]=short
    def compose():
        val=bytearray()
        for t in ts:
            val+=bytes(-len(val)%4)
            head=bytearray(b[t.start:t.pos])
            if nt and t.idx in SPECIAL:struct.pack_into('<4h',head,12,*SPECIAL[t.idx])
            val+=head
            if t.idx in mapping:val+=(mapping[t.idx]+'\0').encode('utf-16le')
            else:val+=b[t.pos:t.end]
            val+=b[t.end:t.stop]
        return val
    out=compose()
    while len(out)>len(b) and mapping:
        skip=max(mapping,key=lambda i:len(mapping[i])-len(ts[i+1].label))
        skips.append((skip,ts[skip+1].label,mapping.pop(skip),'bytes'))
        out=compose()
    if not mapping:return b,[],skips
    if nt:assert len(mapping)==26, mapping
    data=bytes(out).ljust(len(b),b'\0')
    assert len(data)==len(b)
    new=list(parse(data))
    assert len(new)==len(ts)
    changes=[]
    for old,t in zip(ts,new):
        rect=SPECIAL.get(old.idx,old.rect) if nt else old.rect
        assert old[:4]==t[:4] and rect==t.rect
        assert t.label==mapping.get(old.idx,old.label)
        if old.idx in mapping:
            assert eligible(old) and accel(t.label)==accel(old.label) and tokens(t.label)==tokens(old.label)
            changes.append((old.idx,old.label,t.label))
        else:assert t.rect==old.rect
        assert b[old.end:old.stop]==data[t.end:t.stop]
    return data,changes,skips
def checksum(path):
    a,b=C.c_uint(),C.c_uint()
    if C.windll.imagehlp.MapFileAndCheckSumW(str(path.absolute()),C.byref(a),C.byref(b)):raise OSError('Checksum error')
    return a.value,b.value
def build(row):
    src=Path(row['path'])
    v=next(v for v,r in ROOTS.items() if src.is_relative_to(r))
    rel=src.relative_to(ROOTS[v])
    dest=HERE/'out'/v/rel
    assert row['status']=='NotSigned' and dest.is_relative_to(HERE)
    raw=src.read_bytes()
    assert hashof(raw)==row['sha256'].lower(),('Unexpected source',src)
    off,a,z,signed=pei(raw)
    assert not signed and 0<off<a<z<=len(raw)
    ds=dialogs(src); expected=dict(ds)
    data=bytearray(raw)
    patches={};details={};skips={}
    for (rid,lang),b in ds.items():
        if lang not in (0,1033) or rid=='MNTEXT':continue
        if src.name.lower()=='orpxllite.ocx' and rid==200:continue # pre-existing localized resource
        nt=src.name.lower()=='orpxllite64.ocx' and rid==200
        updated,changes,skipped=translate_dialog(b,nt)
        if skipped:skips[str(rid)]=skipped
        if not changes:continue
        pos=raw.find(b,a,z)
        if pos<0 or raw.find(b,pos+1,z)>=0:
            skips.setdefault(str(rid),[]).append('Repeated dialog, leaving intact')
            continue
        assert data[pos:pos+len(b)]==b
        data[pos:pos+len(b)]=updated
        patches[pos]=len(b);expected[(rid,lang)]=updated
        details[str(rid)]=changes
    if not details:raise ValueError('No verified dialogs: '+str(src))
    dest.parent.mkdir(exist_ok=True,parents=True)
    dest.write_bytes(data)
    header,calc=checksum(dest)
    if header:
        struct.pack_into('<I',data,off,calc)
        dest.write_bytes(data)
        assert checksum(dest)==(calc,calc)
    assert dialogs(dest)==expected
    assert dest.read_bytes()==data
    # A strict independent allowlist for every byte outside each changed dialog.
    restored=bytearray(dest.read_bytes())
    for p,n in patches.items():restored[p:p+n]=raw[p:p+n]
    restored[off:off+4]=raw[off:off+4]
    assert restored==raw
    result=dict(version=v,path=rel.as_posix(),sha256_before=hashof(raw),sha256_after=hashof(data),candidate=dest.suffix.lower()=='.exe',
        status='NotSigned',dialogs=len(details),replacements=sum(map(len,details.values())),controls_skipped=sum(map(len,skips.values())),dialog_ids=list(details))
    print(v,src.name,result['dialogs'],result['replacements'],result['controls_skipped'],flush=True)
    return result,details,skips
def main():
    manifests=generate()
    sources=json.loads((HERE/'signatures.json').read_text('utf-8-sig'))
    log={}
    for item in sources:
        rec,details,skips=build(item)
        manifests.append(rec)
        log[rec['path']]={'translated':details,'skipped':skips}
    (HERE/'manifest.json').write_text(json.dumps(manifests,indent=2,ensure_ascii=False),encoding='utf-8')
    (HERE/'changes.json').write_text(json.dumps(log,indent=1,ensure_ascii=False),encoding='utf-8')
if __name__=='__main__':main()
