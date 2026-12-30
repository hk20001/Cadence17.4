"""Localize only display text of Capture tooltips, toolbar alt labels and status hints."""
from dialogs import ROOTS,HERE
from pathlib import Path
from hashlib import sha256
from xml.sax.saxutils import escape,unescape
import xml.etree.ElementTree as ET
import json,re,html
from collections import Counter
pattern=re.compile(r'<(statusMsg|tooltip|altlabel)>([^<>]+)</\1>')
def localize(xml,table):
    def trans(tag,t):
        t=t.strip()
        if not t:return t
        if re.search('[\u4e00-\u9fff]',t):return t
        zh=table[t]
        for key in re.findall(r'\b(?:ctrl[+-]|shift[+-]|F1\b)\w*',t,re.I):
            assert key in zh,(key,zh)
        if tag=='altlabel' and '_' in t:
            zh+=' (_'+t[t.index('_')+1]+')'
        zh.encode('gbk')
        return zh
    original=ET.fromstring(xml)
    expected=Counter()
    for n in original.iter():
        if n.tag in ('statusMsg','tooltip','altlabel') and (n.text or '').strip():
            n.text=trans(n.tag,n.text)
            expected[n.tag]+=1
    update=pattern.sub(lambda m:'<%s>%s</%s>'%(m[1],escape(trans(m[1],html.unescape(m[2]))),m[1]),xml.decode('utf-8')).encode('utf-8')
    after=ET.fromstring(update)
    assert ET.tostring(original)==ET.tostring(after)
    return update,dict(expected)
def generate():
    records=[]
    table=json.loads((HERE/'tips-zh.json').read_text('utf-8'))
    for v,r in ROOTS.items():
        for p in (r/'share/orResources').glob('OrCAD_Capture*/XML/ENU/OrCAD_Capture.xml'):
            if 'Viewer' in str(p):continue
            src=p.read_bytes()
            data,counts=localize(src,table)
            rel=p.relative_to(r)
            dest=HERE/'out'/v/rel
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(data)
            assert dest.read_bytes()==data and localize(data,table)[0]==data
            rec=dict(version=v,path=rel.as_posix(),sha256_before=sha256(src).hexdigest(),sha256_after=sha256(data).hexdigest(),counts=counts,candidate=False)
            records.append(rec)
            print(v,p.parent.parent.parent.name,counts)
    (HERE/'xml-manifest.json').write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding='utf-8')
    return records
if __name__=='__main__':generate()
