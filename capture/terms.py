from dialogs import *
from collections import Counter
def key(s):
    s=re.sub(r'\s+',' ',s.replace('&&','~~').replace('&','').replace('~~','&'))
    return s.strip().rstrip(': .').strip().casefold()
def lex():
    d={}
    for p in ('C:/Cadence174ZH/dictionary.tsv','C:/Cadence166ZH/capture166.tsv'):
        for row in Path(p).read_text('utf-8-sig').splitlines():
            en,zh=row.split('\t')[-2:]
            if key(en) and len(zh)<19:d[key(en)]=zh.rstrip('：:… .')
    for row in (HERE/'terms.tsv').read_text('utf-8').splitlines() if (HERE/'terms.tsv').exists() else []:
        en,zh=row.split('\t')
        d[key(en)]=zh
    return d
def load_all():
    items={}
    for v in ('166','174'):
        data=json.loads((HERE/f'inventory{v}.json').read_text('utf-8'))
        for name,r in data.items():
            if r['signed'] or name in ('orDb_Dll.dll','orGenLib.dll','orApConCtl.dll','orTCLShellDll.dll','orWidge32.dll','orSrcVw.dll'):continue
            items[name]=[s for arr in r['pages'].values() for s in arr]
    items['pad_designer.exe']=[s for arr in json.loads((HERE/'pad.json').read_text('utf-8')).values() for s in arr]
    return items
def todo(fs):
    d=lex()
    items=load_all()
    remain=Counter(key(s) for f in fs for s in items[f] if key(s) not in d and re.search(r'[a-zA-Z]',s) and not re.search('[\u4e00-\u9fff]',s))
    return remain
if __name__=='__main__':
    data=load_all()
    for n,x in data.items():
        print(n,len(x),len(todo([n])))
    print(len(todo(data)),len(lex()))
    print(' | '.join(list(todo(['Capture.exe']))[:250]))
