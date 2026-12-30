"""Build site form overrides without writing to Cadence's installed folders."""
import argparse,hashlib,shutil,sys,tempfile,time
from extract import *
from compose import build_terms, phrase
SHA=lambda b:hashlib.sha256(b).hexdigest()
LITERALS = set('cadence|scald|bga|mda|barco dpf|gerber 4x00|gerber 6x00|gerber rs274x|pcb|drc|ac|dc|mil|mils|mm|cm|khz|mhz|ghz|hz|pf|nf|uf|ma|mv|ua|na|pa|ms|us|ns|ps|ohm|db|nm|rf|si|em|emi|dc|ac|ic|via1|io|wl|nc|x|y|xy|xyz|mcm|hdmi|usb|mil(s)|dummy|placeholder|padshape|tbd|test123|na|n/a|cpu|html|xml|pdf|vhdl|verilog|csv|excel|hfss|ansys|ipc|dxf|step|iges'.split('|'))
EXISTING={'174':{'film_control.form','netout.form','niparams.form','prmedit.form','status.form','xsection.form'},'166':{'status.form'}}
def get_terms():
    terms=json.loads((BASE/'reference.json').read_text('utf8'))
    for p in sorted(BASE.glob('*dict*.txt')):
        for line in p.read_text('utf-8-sig').splitlines():
            if not line or line.startswith('#'):continue
            for row in line.split('|'):
                if not row: continue
                eng,zh=row.split('=',1)
                if '"' in zh or not zh.strip() or '\\' in zh: raise ValueError(row)
                zh.encode('gbk')
                for x in eng.split('~'):terms[key(x)]=zh
    atoms=build_terms(terms)
    for row in (BASE/'phrases.tsv').read_text('utf8').splitlines():
        k=row.split('\t')[1]
        if k not in terms:
            candidate=phrase(k,atoms)
            if candidate:terms[k]=candidate
    return terms

def label_key(raw):
    s=raw.strip()
    if not selected(s) or '_' in s and s not in {'Diag_Pos','Diag_Neg','Diag_Both','Hori_Vert','Inner_Plane','Inner_Signal'}:return ''
    k=key(re.sub(r'&(?=[A-Za-z])','',s))
    if k in LITERALS:return ''
    return k

def translate(k,terms,filename,kind):
    if filename=='mini.form' and kind=='POP' and k in ('class','subclass'):return
    if filename=='mini.form' and kind=='POP' and k=='solid':return '实线'
    return terms.get(k)

def render(raw,text,kind,mode,width):
    s=raw.strip()
    zh=text.rstrip('：: .。')
    if not zh or '"' in zh or '\\' in zh or '%' in zh or '\n' in zh:return None
    acc=re.findall(r'&([A-Za-z])',s)
    if len(acc)>1 or '&&' in s:return None
    if acc:zh+='(&'+acc[0].upper()+')'
    if s.endswith(':'):zh+=':'
    if s.endswith('...') and kind!='HEADER':zh+='...'
    try:
        raw_len=len(raw)
        size=len(zh.encode('gbk'))
        if mode=='mixed' and not acc:
            dual=zh.rstrip(':.')+' ('+s.rstrip('.')+')'
            if (kind=='HEADER' and len(dual.encode('gbk'))<=92) or (kind in ('GROUP','TEXT','CHECKLIST','MENUBUTTON') and width and len(dual.encode('gbk'))+2<=width):
                zh=dual
        count=len(zh.encode('gbk'))
        if kind in ('HEADER','HELPTIP'):
            if count>max(96,raw_len):return None
        elif kind=='MENUBUTTON' and width and width>=3 and count>max(width,raw_len):
            zh=zh.rstrip('.')
            if len(zh.encode('gbk'))>max(width+1,raw_len+1):return None
        elif count>max(6,raw_len+3):return None
        if kind not in ('HEADER','HELPTIP') and width and width>=4 and len(zh.encode('gbk'))>max(width+1,raw_len+1):return None
        left=len(raw)-len(raw.lstrip())
        right=len(raw)-len(raw.rstrip())
        out=raw[:left]+zh+(raw[-right:] if right else '')
        return out.encode('gbk')
    except UnicodeError:return None

def edit(b,f,terms,mode):
    entries=sorted(captions(b)); end=0;chunks=[];record=[];missing=[]
    count=Counter()
    for i,j,kind,label in entries:
        assert i>=end and b[i:j]==label.encode('ascii') and b[i-1]==b[j]==34
        k=label_key(label)
        if not k:continue
        count['eligible']+=1
        text=translate(k,terms,f,kind)
        if not text:
            missing.append((k,'term'));continue
        width=0
        if kind=='MENUBUTTON':
            w=re.match(rb'"\s+(\d+)\s+\d+',b[j:j+24])
            if w:width=int(w[1])
        if kind=='GROUP':
            m=re.search(rb'\bGSIZE[ \t]+(\d+)',b[j:j+140].split(b'ENDGROUP',1)[0])
            if m:width=int(m[1])
        val=render(label,text,kind,mode,width)
        if val is None:
            missing.append((k,'fit'));continue
        if val==b[i:j]:continue
        chunks.extend((b[end:i],val)); end=j
        count['changed']+=1;count[kind]+=1
        record.append((i,j,kind,label,val))
    out=b''.join(chunks+[b[end:]])
    if record:
        offset=0; rebuilt=bytearray()
        for i,j,kind,label,val in record:
            p=i-(len(rebuilt)-offset)
            assert out[p:p+len(val)]==val
            assert out[p-1]==out[p+len(val)]==34 and b'"' not in val and b'\n' not in val
            assert val.decode('gbk').encode('gbk')==val
            rebuilt.extend(out[offset:p]); rebuilt.extend(label.encode('ascii'))
            offset=p+len(val)
        rebuilt.extend(out[offset:])
        assert bytes(rebuilt)==b
        # Check all command syntax outside quoted strings independently.
        normal=lambda x: re.sub(rb'"[^"\r\n]*"',b'""',x)
        assert normal(out)==normal(b)
        for old,new in zip(b.splitlines(),out.splitlines()):
            if len(new)>max(1023,len(old)):raise ValueError('oversize line: '+f)
    return out,count,missing,record

def run(mode='zh',folder='out'):
    terms=get_terms()
    root=BASE/folder
    root.mkdir(exist_ok=True)
    reports={}
    for ver in ROOTS:
        src=read_vendor(ver)
        dest=root/ver;dest.mkdir(exist_ok=True)
        details={};stats=Counter();missing=Counter();miss_f={};pairs=set();changes=defaultdict(list)
        for f,b in src.items():
            keep=f in EXISTING[ver]
            if keep:
                base=BASE/'preserved'/ver/f
                if not base.exists():
                    base.parent.mkdir(parents=True,exist_ok=True)
                    shutil.copyfile(ROOTS[ver]/'share/local/pcb/forms'/f,base)
                out=base.read_bytes()
                counts={'prior':sum(bool(re.search('[\u4e00-\u9fff]',line)) for line in out.decode('gbk').splitlines())}
            else:
                out,counts,left,record=edit(b,f,terms,mode)
                for k,r in left:
                    missing[(k,r)]+=1;miss_f.setdefault((k,r),f)
                for i,j,kind,raw,val in record:
                    pairs.add((raw,val))
                    changes[f].append([i,kind,raw,val.decode('gbk')])
            stats.update(counts)
            if out==b:continue
            dst=dest/f
            if not dst.exists() or dst.read_bytes()!=out:
                tmp=dst.with_suffix('.building')
                tmp.write_bytes(out)
                tmp.replace(dst)
            assert dst.read_bytes()==out
            details[f]={'source':SHA(b),'output':SHA(out),**counts}
        for f in dest.glob('*.form'):
            if f.name not in details:raise ValueError('Stale output: '+f.name)
        summary={'vendor':len(src),'published':len(details),'preserved':len(EXISTING[ver]),'distinct':len(pairs),**stats}
        print(ver,summary,flush=True)
        reports[ver]={'summary':summary,'files':details}
        (root/(ver+'-review.tsv')).write_text(''.join(f'{n}\t{why}\t{k}\t{miss_f[(k,why)]}\n' for (k,why),n in missing.most_common()),encoding='utf-8-sig')
        (root/(ver+'-captions.json')).write_text(json.dumps(changes,ensure_ascii=False),encoding='utf8')
    (root/'manifest.json').write_text(json.dumps(reports,indent=1,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    arg=argparse.ArgumentParser()
    arg.add_argument('--mode',choices=['zh','mixed'],default='zh')
    arg.add_argument('--out',choices=['out','mixed'],default='out')
    args=arg.parse_args()
    run(args.mode,args.out)

