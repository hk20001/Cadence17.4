"""Read vendor form bytes directly; no text decoding outside explicit caption spans."""
from pathlib import Path
from collections import Counter,defaultdict
import json, re, unicodedata
BASE=Path(__file__).resolve().parent
ROOTS={'174':Path('E:/cadence17.4/SPB_17.4'),'166':Path('C:/Cadence/SPB_16.6')}
CAP=re.compile(rb'^[ \t]*(HEADER|GROUP|TAB|TEXT|CHECKLIST|MENUBUTTON|HELPTIP)[ \t]+"([^"\r\n]*)"(?=[ \t\r\n]|$)',re.I|re.M)
POP=re.compile(rb'^[ \t]*POPUP[ \t]+<[^>\r\n]+>((?:[^\r\n]*\\\r?\n)*[^\r\n]*)',re.I|re.M)
PAIR=re.compile(rb'[ \t]*"([^"\r\n]*)"[ \t]*"([^"\r\n]*)"[ \t]*')
def captions(b):
    for m in CAP.finditer(b):
        name=m[1].decode().upper()
        label=m[2]
        if b'\\' in label or not label.isascii(): continue
        yield m.start(2),m.end(2),name,label.decode()
    for p in POP.finditer(b):
        text=p[1]
        i=0; taken=[]
        while i<len(text):
            m=PAIR.match(text,i)
            if m is None:break
            label=m[1]
            if b'\\' not in label and label.isascii() and m[2].strip():
                taken.append((p.start(1)+m.start(1),p.start(1)+m.end(1),'POP',label.decode()))
            i=m.end()
            sep=re.match(rb',[ \t]*(?:\\\r?\n[ \t]*)?',text[i:])
            if not sep:break
            i+=sep.end()
        if text[i:].strip() in (b'.',b''):yield from taken

def key(s):
    return ' '.join(s.casefold().strip().rstrip(' .:…：').split())

def vocabulary():
    f17=Path("C:/Cadence174ZH")
    f16=Path("C:/Cadence166ZH")
    terms={}
    source=[*sorted(f16.glob('*.tsv')),f17/'dictionary.tsv',*sorted(f17.glob('*-terms.txt')),f17/'form-terms.tsv']
    for f in source:
        for line in f.read_text('utf-8-sig').splitlines():
            pair=line.split('|' if f.suffix=='.txt' else '\t')
            if len(pair)<2: continue
            en,zh=pair[-2:]
            if re.search(r'[\u4e00-\u9fff]',zh) and len(key(en))>1:terms[key(en)]=zh.strip()
    return terms

def read_vendor(v):
    return {path.name:path.read_bytes() for path in sorted((ROOTS[v]/'share/pcb/text/forms').glob('*.form'))}

def selected(s):
    return bool(re.search('[a-zA-Z]{2,}',s)) and '%' not in s and '|' not in s and '\\' not in s

def inventory():
    terms=vocabulary()
    (BASE/'reference.json').write_text(json.dumps(terms,ensure_ascii=False,indent=1),encoding='utf8')
    total=Counter();files={};place=defaultdict(list);counts=Counter()
    refs=Counter();percol=Counter()
    for v in ROOTS:
        count=Counter()
        for f,b in read_vendor(v).items():
            refs.update(c.decode('ascii','replace').upper() for c in re.findall(rb'^[ \t]*([a-zA-Z_]+)[ \t]+"',b,re.M))
            for i,j,kind,raw in captions(b):
                if not selected(raw):continue
                k=key(raw);total[k]+=1; count[k]+=1
                counts[kind]+=1
                place[k].append(f)
                files.setdefault(f,{}).setdefault(k,raw.strip())
        print(v,sum(count.values()),len(count),'known',sum(cnt for k,cnt in count.items() if k in terms))
    print(refs.most_common(20));print(counts)
    print('all',len(total),sum(total.values()),'known',len(set(total)&set(terms)))
    (BASE/'inventory.json').write_text(json.dumps(files,ensure_ascii=False,indent=1),encoding='utf8')
    (BASE/'phrases.tsv').write_text(''.join(f'{n}\t{k}\t{terms.get(k,"")}\t{place[k][0]}\n' for k,n in total.most_common()),encoding='utf8')
if __name__=='__main__':inventory()

