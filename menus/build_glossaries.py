"""Rebuild display-only Qt glossaries. All paths below are local to the menu work area."""
from pathlib import Path
from build import HERE,ROOTS,NEW,BUNDLE,CAP,inputs,load,key,write
import re

def read(p):
    lines=p.read_text('utf-8-sig').splitlines()
    return dict(l.split('|',1) for l in lines if l and not l.startswith('//'))

def output(name,items):
    for k,v in items.items():
        if not k.strip() or not v.strip() or '\t' in k+v or '&' in k or not re.search('[\u3400-\u9fff]',v):raise ValueError((k,v))
    write(HERE/(name+'.tsv'),''.join(k+'\t'+items[k]+'\n' for k in sorted(items,key=lambda x:(x.lower(),x))).encode('utf-8'))
    print(name,len(items))

def main():
    words=load()
    pad=read(HERE/'pad.txt')
    popup=read(NEW/'pcb-context-terms.txt')
    if (HERE/'context.txt').exists():popup.update(read(HERE/'context.txt'))
    for version,root in reversed(list(ROOTS.items())):
        for name,b in inputs(version,root):
            if name not in (*BUNDLE,'padlayout.men','padlaystn.men'): continue
            table=pad if name.startswith('pad') else popup
            for label in CAP.findall(b.decode('ascii')):
                en=label.replace('&','').strip()
                table.setdefault(en,words[key(en)])
                if en.endswith('...'): table.setdefault(en[:-3],words[key(en)])
    for name,table in [('pad',pad),('popup',popup)]:
        for k,v in list(table.items()):
            if k.endswith(':'):table.setdefault(k[:-1],v.rstrip(':：'))
            if k.endswith('...'):table.setdefault(k[:-3].rstrip(),v.rstrip('.…'))
        output(name,table)
if __name__=='__main__':main()
