"""Compile labels only. No CAD processes, no changes to the user's install."""
from pathlib import Path
from collections import Counter
from hashlib import sha256
import json, re

HERE = Path(__file__).resolve().parent
ROOTS = {'16.6':Path('C:/Cadence/SPB_16.6'), '17.4':Path('E:/cadence17.4/SPB_17.4')}
OLD, NEW = Path('C:/Cadence166ZH'), Path('C:/Cadence174ZH')
CAP = re.compile(r'^(?:[ \t]*(?:MENUITEM|POPUP)[ \t]+")([^"\r\n]+)"',re.M|re.I)
HOT = re.compile(r'&(.)')
CHINESE = re.compile('[\u3400-\u9fff]')
BUNDLE = ('allegro.men','orcad.men','pcb_symbol.men')
def key(s):
    return ' '.join(s.casefold().replace('&','').strip().rstrip('.…').split())

def load():
    words = {}
    for f in (NEW/'dictionary.tsv', OLD/'菜单词库.tsv', OLD/'pcb166.tsv', NEW/'form-terms.tsv'):
        for l in f.read_text('utf-8-sig').splitlines():
            pair = l.split('\t')
            if len(pair)==2:
                words.setdefault(key(pair[0]),pair[1])
    for f in ('pcb.txt','additional.txt','refine.txt'):
        path = HERE/f
        if not path.is_file():continue
        for line in path.read_text('utf8').splitlines():
            if not line.strip() or line.startswith('#'):continue
            en,zh = line.split('|')
            if not CHINESE.search(zh) or any(x in zh for x in '"&\\'):raise ValueError(line)
            words[key(en)] = zh
    return words

def hot(s):
    return HOT.findall(s.replace('&&',''))

CONTEXT = {
    ('shape', 'tbx polargrid shape'): '形状',
    ('element', 'show element'): '显示对象信息',
    ('element', 'shape void element'): '按元素挖空',
    ('top', 'view3d top'): '俯视图',
    ('map', 'aim_defn_map'): '定义映射',
    ('replace', 'replace padstack'): '替换焊盘栈',
    ('replace', 'replace via structure'): '替换过孔结构',
}
def render(label, words, mode, command):
    zh = CONTEXT.get((key(label),command)) or words.get(key(label))
    if not zh:return label
    if mode == 'bilingual':return zh+' ('+label+')'
    return zh+''.join('(&'+x+')' for x in hot(label))+('...' if label.endswith('...') else '')

def redact(data):
    return CAP.sub(lambda m:m[0][:m.start(1)-m.start()]+'"',data)

def digest(b):
    return sha256(b).hexdigest()

def write(p,b):
    if not p.is_relative_to(HERE):raise ValueError(p)
    p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists() or p.read_bytes()!=b:
        tmp=p.with_suffix(p.suffix+'.new')
        tmp.write_bytes(b)
        tmp.replace(p)

def inputs(version,root):
    verified = {Path(f['rel']).name:f for f in json.loads((OLD/'原版备份/manifest.json').read_text('utf-8-sig'))['files']}
    for f in sorted((root/'share/pcb/text/cuimenus').glob('*.men')):
        b=f.read_bytes()
        if version=='16.6' and f.name in BUNDLE:
            clean=(OLD/'原版备份'/f.name).read_bytes()
            if digest(clean).upper()!=verified[f.name]['original']: raise ValueError('backup mismatch: '+f.name)
            if b!=clean:
                stripped = re.sub(rb'(?m)^[ \t]*MENUITEM "(?:Chinese Menu|Rule Reference)\.\.\.", "replay C:/Cadence166ZH/(?:picker|rule-ref)\.scr"\r?\n',b'',b)
                if stripped.splitlines()!=clean.splitlines() or digest(b).upper()!=verified[f.name]['translated']:raise ValueError('unrecognized changes: '+str(f))
            b=clean
        yield f.name,b

def build(version,root,words,mode):
    missing=Counter()
    report={}
    for name,b in inputs(version,root):
        source=b.decode('ascii')
        if any(re.match(r'^[ \t]*(MENUITEM|POPUP)\b',l,re.I) and not CAP.match(l) and 'SEPARATOR' not in l for l in source.splitlines()):raise ValueError(name)
        def replace(m):
            original=m[1]
            tail=source[m.end():m.end()+256].partition('\n')[0]
            cmd=re.match(r'\s*,\s*"([^"]+)"',tail)
            translated=render(original,words,mode,cmd[1].lower() if cmd else '')
            if original==translated:missing[original]+=1
            if hot(translated)!=hot(original):raise ValueError(original)
            return m[0][:m.start(1)-m.start()]+translated+'"'
        target=CAP.sub(replace,source)
        data=target.encode('gbk')
        if 'Cadence166ZH' in target or 'Cadence174ZH' in target or redact(source)!=redact(data.decode('gbk')):raise ValueError('outside caption '+name)
        labels=CAP.findall(target)
        if len(labels)!=len(CAP.findall(source)):raise ValueError(name)
        write(HERE/version/mode/'menus'/name,data)
        report[name]={'captions':len(labels),'chinese':sum(bool(CHINESE.search(s)) for s in labels),'max_bytes':max(len(s.encode('gbk')) for s in labels),'input_sha256':digest(b),'output_sha256':digest(data)}
    return {'fallback_keys':fallback(version,root,words,mode),'files':report,'total':sum(x['captions'] for x in report.values()),'translated':sum(x['chinese'] for x in report.values()),'untranslated':missing}

def skillquote(s):
    return '"'+s.replace('\\','\\\\').replace('"','\\"')+'"'

def fallback(version,root,words,mode):
    prefix='czhm'+version.replace('.','')
    src=(HERE/'fallback.il.in').read_text(encoding='utf-8')
    outputs={}
    for k,v in words.items():
        try:
            (k+v).encode('cp936')
        except UnicodeEncodeError:
            continue
        if not re.fullmatch('[ -~]+',k) or not CHINESE.search(v):continue
        outputs[k]=v
    rows=['czhmWords['+skillquote(k)+'] = '+skillquote(v) for k,v in sorted(outputs.items())]
    if mode=='bilingual':
        body='strcat(translation " (" label ")")'
    else:
        body=r'''let((extra i ch)
    i = 1
    extra = ""
    while(i < strlen(label)
      when(substring(label i 1) == "&"
        i = i + 1
        ch = substring(label i 1)
        when(ch != "&" extra = strcat(extra "(&" ch ")"))
      )
      i = i + 1
    )
    when(strlen(label) > 3 && substring(label strlen(label)-2 3) == "..."
      extra = strcat(extra "...")
    )
    strcat(translation extra)
  )'''
    src=src.replace('@VERSION@',version).replace('@WORDS@','\n'.join(rows)).replace('@CAPTION@',body)
    ctx='\n              '.join('when(word == '+skillquote(k)+' && command == '+skillquote(c)+' translation = '+skillquote(zh)+')' for (k,c),zh in CONTEXT.items())
    src=src.replace('@CONTEXT@',ctx)
    src=src.replace('czhm',prefix)
    if version=='16.6':src=src.replace('axlUIWTimerAdd(nil 400','axlUIWTimerAdd(nil 750')
    lines=[x for x in src.splitlines() if not x.startswith(';')]
    code=re.sub(r'"(?:\\.|[^"\\])*"','', '\n'.join(lines))
    if code.count('(')!=code.count(')') or any(x in code for x in ('system(', 'axlCmdRegister(','axlUIMenuRegister(')):raise ValueError('SKILL syntax')
    raw=src.replace('\n','\r\n').encode('cp936')
    if version=='16.6':
        # SKILL 16.6 cannot lex raw high bytes in string literals.
        # SKILL Language User Guide chapter 2 documents \ooo escapes.
        escaped=re.sub(rb'[\x80-\xff]', lambda m: ('\\%03o'%m[0][0]).encode('ascii'),raw)
        restored=re.sub(rb'\\([0-7]{3})',lambda m:bytes((int(m[1],8),)),escaped)
        if restored!=raw or not escaped.isascii():raise ValueError('escape verification failed')
        raw=escaped
        write(HERE/version/mode/'skill/ascii.il',raw)
    else:
        write(HERE/version/mode/'skill/menu.il',raw)
    return len(rows)

def main():
    words=load()
    report={version:{mode:build(version,root,words,mode) for mode in ('zh','bilingual')} for version,root in ROOTS.items()}
    write(HERE/'report.json',(json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode())
    for version,details in report.items():
        part=details['zh']
        print(version,len(part['files']),part['translated'],part['total'],'three core',[(f,part['files'][f]['chinese'],part['files'][f]['captions']) for f in BUNDLE])
if __name__=='__main__':
    main()

