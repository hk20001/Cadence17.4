"""Build and verify native OrCAD simulation and viewer XML, keeping the original XML layout."""
import re,sys,zipfile,json,html,psutil
from collections import Counter
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from pathlib import Path
here=Path(__file__).resolve().parent
home=here.parents[1]
sys.path.insert(0,str(home))
import manage as mg
originals=json.loads((here/'extra-xml.json').read_text('utf8'))
words=json.loads((here/'simulation-zh.json').read_text('utf8'))
content=re.compile(r'<(label|tooltip|statusMsg|altlabel)>([^<>]+)</\1>')
def convert(src,mode,viewer=None):
    def display(kind,s):
        if not s.strip():return s
        en=s.strip()
        if viewer is not None:
            result=viewer[kind,s]
        else:
            base=re.sub(' +',' ',en.replace('_','').strip('.'))
            zh=words[base]
            if kind=='label':
                key=re.findall(r'_(.)',en)
                zh+=(' ('+en.rstrip('.')+')' if mode=='bilingual' and zh!=base else ''.join(' (_'+k+')' for k in key))
                zh+=en[len(en.rstrip('.')):]
            result=zh
        if kind in ('label','altlabel'):
            assert re.findall(r'_(.)',s)==re.findall(r'_(.)',result),(s,result)
        result.encode('gbk')
        return result
    expected=ET.fromstring(src)
    stats=Counter()
    for node in expected.iter():
        if node.tag in ('label','tooltip','statusMsg','altlabel') and (node.text or '').strip():
            text=display(node.tag,node.text)
            if text!=node.text:stats[node.tag]+=1
            node.text=text
    def replace(m):
        tag=m[1]
        return '<'+tag+'>'+escape(display(tag,html.unescape(m[2])))+'</'+tag+'>'
    out=content.sub(replace,src.decode('utf8')).encode('utf8')
    assert ET.tostring(ET.fromstring(out))==ET.tostring(expected)
    return out,stats

def build(archive,temp):
    counts={}
    updates=[]
    with zipfile.ZipFile(archive) as z:
        manifest=json.loads(z.read('manifest.json'))
        cfg=manifest['versions']
        capture=cfg['174']['files']['share/orResources/OrCAD_Capture/XML/ENU/OrCAD_Capture.xml']
        extra={}
        def tree(mode):return ET.fromstring(z.read(capture[mode]))
        for path,digest in originals.items():
            p=Path(path)
            v=next(k for k,r in mg.ROOTS.items() if p.is_relative_to(r))
            rel=p.relative_to(mg.ROOTS[v]).as_posix()
            assert rel.startswith('share/orResources/') and rel.endswith('.xml')
            assert rel not in cfg[v]['files']
            assert mg.resource(mg.ROOTS[v],rel)==p
            src=p.read_bytes()
            assert mg.sha(src)==digest
            extra[digest]=src
            row={'before':digest,'en':digest}
            for mode in ['zh','bilingual']:
                mapping=None
                if 'Viewer' in rel:
                    mapping={}
                    for a,b in zip(tree('en').iter(),tree(mode).iter(),strict=True):
                        if a.tag in ('label','tooltip','statusMsg','altlabel') and (a.text or '').strip():
                            assert mapping.setdefault((a.tag,a.text),b.text)==b.text
                data,stats=convert(src,mode,mapping)
                row[mode]=mg.sha(data)
                extra[row[mode]]=data
                if mode=='zh':
                    updates.append((p,src,data))
                    counts[v+' '+p.parents[2].name]=dict(stats)
            cfg[v]['files'][rel]=row
        assert len(updates)==8
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as out:
            for name in z.namelist():
                if name!='manifest.json':out.writestr(name,z.read(name))
            for digest,data in extra.items():
                if digest not in z.namelist():out.writestr(digest,data)
            out.writestr('manifest.json',json.dumps(manifest,separators=(',',':')).encode('utf8'))
    print(counts)
    (here/'sim-stats.json').write_text(json.dumps(counts,indent=2),'utf8')
    with zipfile.ZipFile(temp) as check:
        assert check.testzip() is None
        for digest,blob in extra.items():assert check.read(digest)==blob
    return updates

def quiet():
    active=[p.pid for p in psutil.process_iter(['name']) if (p.info['name'] or '').lower() in ['pspice.exe','pspiceaa.exe','modeled.exe','capture.exe','captureviewer.exe']]
    assert not active,active

def deploy():
    with mg.lock():
        archive=home/'package.zip'
        check=home/'package.sha256'
        prev=archive.read_bytes()
        token=check.read_bytes()
        assert mg.sha(prev)==token.decode('ascii')
        mg.execute(archive,['174','166'])
        temp=here/'package-sim.zip'
        updates=build(archive,temp)
        if '--install' not in sys.argv:return
        old=here/'package-pre-sim.zip'
        if not old.exists():old.write_bytes(prev)
        assert old.read_bytes()==prev
        new=temp.read_bytes()
        updates.extend([(archive,prev,new),(check,token,mg.sha(new).encode('ascii'))])
        done=[]
        try:
            for p,a,b in updates:
                quiet()
                mg.atomic(p,a,b)
                done.append((p,a,b))
                assert p.read_bytes()==b
            mg.execute(archive,['174','166'])
        except BaseException:
            for p,a,b in reversed(done):mg.atomic(p,b,a)
            raise
if __name__=='__main__':deploy()
