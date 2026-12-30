"""Read-only audit of Cadence runtime menu dumps. Python -B qa.py [--list]."""
import sys
sys.dont_write_bytecode=True
from dataclasses import dataclass
from pathlib import Path
from collections import defaultdict,Counter
import argparse,re
import build as m

TEST=Path(__file__).resolve().parent.parent/'tests'
DEFAULTS=('166-zhQA-home','174-extra-zhCN-cmphys','174-bi-extra-biCN-home')
ITEM=re.compile(r'^(POPUP|MENUITEM)\s+"([^"]+)"(?:\s*,\s*"([^"]*)")?')
ZH=re.compile(r'[\u3400-\u9fff]')
def onlyzh(s):
 return re.sub(r'\(&.\)|\.{3}$','',s).removeprefix('&')
def eng(s):
 a=re.fullmatch(r'(.+?) \(([\x20-\x7e]+)\)',s)
 if a:return a[2],a[1].removeprefix('&')
 return s,s
def key(s):
 return m.key(s)
def cmd(s):
 return s.replace("'",'"').casefold().strip()
@dataclass(frozen=True)
class Item:
 pos:tuple
 kind:str
 caption:str
 command:str
 trail:tuple
 ln:int
 @property
 def dynamic(self):return self.command.startswith("opencd '")
 @property
 def path(self):return '/'.join(self.trail+(self.caption,))
 @property
 def ident(self):return (self.kind,self.command)
 @property
 def desc(self):return f'{self.ln}:{self.path} [{self.command}]'

def parse(file,static=False):
 stack=[]
 index=[]
 prev=''
 prevpos=None
 out={}
 for n,line in enumerate(file.read_text('gbk').splitlines(),1):
  t=line.strip()
  if not t or ' MENU DISCARDABLE' in t:continue
  if t=='BEGIN':
   if stack: assert prevpos is not None, (file,n)
   stack.append(prev);index.append(-1)
   prevpos=None
   continue
  if t=='END':
   stack.pop();index.pop()
   continue
  if not (t.startswith('MENUITEM ') or t.startswith('POPUP ')):
   if static:continue
   raise ValueError((file,n,line))
  index[-1]+=1
  match=ITEM.match(t)
  if t.startswith('MENUITEM SEPARATOR'):
   k,s,c='SEP','',''
  elif match:
   k,s,c=match.groups()
   if not static and match[0]!=t:raise ValueError((file,n,line))
  else:raise ValueError((file,n,line))
  if k=='POPUP':prev,prevpos=s,tuple(index)
  item=Item(tuple(index),k,s,c or '',tuple(stack[1:]),n)
  assert item.pos not in out
  out[item.pos]=item
 assert not stack and not index
 return out

def levels(d):
 hist=Counter()
 for el in d.values():
  if el.kind!='SEP':hist[len(el.pos)]+=1
 return dict(sorted(hist.items()))
def pairs(root):
 return tuple(parse(root/n) for n in ['menusrc.txt','menu.txt'])

def compare(a,b,cross=False):
 bad=[]
 for pos in sorted(set(a)|set(b)):
  x,y=a.get(pos),b.get(pos)
  if not (x and y and (x.ident==y.ident or cross and x.dynamic and y.dynamic)):
   bad.append((pos,x,y))
 return bad
def audit(roots,show=False):
 words=m.load()
 dumps=[pairs(TEST/p) for p in roots]
 problems=[]
 def hit(tag,msg):problems.append((tag,msg))
 for name,(aa,bb) in zip(roots,dumps):
  mismatches=compare(aa,bb)
  for bad in mismatches:hit('STRUCT',str(bad))
  counts=Counter(len(pos) for pos,e in bb.items() if ZH.search(e.caption))
  changes=Counter(len(pos) for pos,e in bb.items() if pos in aa and e.caption!=aa[pos].caption)
  nsource=sum(bool(ZH.search(e.caption)) for e in aa.values())
  print(name,len(bb),'including separators, levels',levels(bb),'zh',dict(counts),'changed',dict(changes),'already zh',nsource,'structure/command mismatches',len(mismatches))
  for e in bb.values():
   if e.kind!='SEP' and not e.dynamic and not ZH.search(e.caption):hit('ENGLISH',e.desc)
 a16,b16=dumps[0]
 a17,b17=dumps[1]
 abi,bbi=dumps[2]
 for bad in compare(b17,bbi,True):hit('MODE-COMMAND',str(bad))
 variants=defaultdict(lambda:defaultdict(list))
 shared=defaultdict(lambda:defaultdict(list))
 for version,src,dst in [('16.6',a16,b16),('17.4',a17,b17)]:
  static=Path('C:/Cadence166ZH/原版备份/allegro.men') if version=='16.6' else m.ROOTS[version]/'share/pcb/text/cuimenus/allegro.men'
  known=defaultdict(set)
  forms=defaultdict(set)
  for e in parse(static,True).values():
   if e.kind=='SEP':continue
   known[(tuple(map(key,e.trail)),e.kind,cmd(e.command))].add(e.caption)
   forms[(e.kind,cmd(e.command))].add(e.caption)
  matches=0
  report_checks=0
  bydepth=Counter()
  assignments=defaultdict(list)
  correct=0
  for p,e in dst.items():
   if e.kind=='SEP' or e.dynamic or p not in src:continue
   if version=='16.6':
    en=src[p].caption;trail=src[p].trail
   else:
    if p not in bbi:continue
    en,zh=eng(bbi[p].caption)
    trail=tuple(eng(t)[0] for t in bbi[p].trail)
    if ZH.search(en):hit('MISSING-ORIGINAL',e.desc)
    if onlyzh(e.caption)!=zh:hit('MODE-LABEL',f'{e.desc} != {bbi[p].caption}')
    if not ZH.search(src[p].caption) and en!=src[p].caption:hit('EN-CHANGED',f'{e.desc}: {en} != {src[p].caption}')
   path=tuple(map(key,trail))
   orig=known[(path,e.kind,cmd(e.command))]
   if en not in orig:
    if en.casefold() in {x.casefold() for x in orig}:
     hit('ORIG-CASE',f'{version} {e.desc} {en!r} != {sorted(orig)}')
    elif orig:hit('ORIG-MISMATCH',f'{version} {e.desc} {en!r} != {sorted(orig)}')
    elif e.command.startswith("reports '") and e.command.endswith("'"):
     if e.command[9:-1]!=en or path!=('tools','quick reports'):hit('REPORT-COMMAND',e.desc)
     else:report_checks+=1
    elif forms[(e.kind,cmd(e.command))] and e.command:hit('ORIG-PATH',f'{version} {e.desc} {en!r} same command elsewhere')
    else:hit('DYNAMIC',f'{version} {e.desc} {en!r}')
   else:matches+=1
   if show:print(f'{version} L{len(p)} {e.ln}: {"/".join(trail+(en,))} => {e.caption} [{e.command}]')
   expected=m.render(en,words,'zh',cmd(e.command))
   if expected==e.caption:correct+=1
   elif e.caption.startswith('&') and e.caption[1:]==expected:hit('AUTO-MNEMONIC',f'{e.desc} {en}')
   else:hit('TERMINOLOGY',f'{version} {e.desc}: {en} -> {expected}')
   if m.hot(en) and m.hot(en)!=m.hot(e.caption):hit('KEY',f'{version} {e.desc} {en}')
   bydepth[len(p)]+=1
   assignments[p[:-1],onlyzh(e.caption)].append((p,en,e.command))
   variants[version,key(en)][onlyzh(e.caption)].append((en,e.command,e.ln))
   shared[key(en),cmd(e.command)][onlyzh(e.caption)].append((version,e.ln))
  for (path,zh),items in assignments.items():
   if len({key(en) for _,en,_ in items})>1:hit('COLLISION',f'{version} {path} {zh} {items}')
  print(version,'non-file captions',dict(bydepth),'matched original path/title/command',matches,'verified dynamic report commands',report_checks,'exact generator match',correct)
 for (v,label),d in variants.items():
  if len(d)>1:hit('VARIANT',f'{v} {label} {dict(d)}')
 for (label,cmdname),d in shared.items():
  if len(d)>1:hit('CROSS',f'{label} [{cmdname}] {dict(d)}')
 print('Review counts',dict(Counter(k for k,v in problems)))
 return problems
if __name__=='__main__':
 ap=argparse.ArgumentParser()
 ap.add_argument('--list',action='store_true')
 ap.add_argument('--tags',nargs='+',default=[])
 ap.add_argument('--folders',nargs=3,default=DEFAULTS)
 opt=ap.parse_args()
 flags=audit(opt.folders,opt.list)
 for tag,message in flags:
  if not opt.tags or tag in opt.tags:print(tag,message)
 if set(t for t,m in flags).intersection({'STRUCT','MODE-COMMAND','MODE-LABEL','EN-CHANGED','MISSING-ORIGINAL','ENGLISH','ORIG-MISMATCH','ORIG-PATH','REPORT-COMMAND','COLLISION','KEY'}):raise SystemExit(1)

