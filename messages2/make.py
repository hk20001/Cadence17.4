"""Prepare display-only overrides for existing 17.4 Qt keys with no menu collisions."""
from catalog import *
def dictionary(file):
 return dict(l.split('|',1) for l in (base/file).read_text('utf8').splitlines() if l and not l.startswith('#'))
commands=dictionary('actions.txt')
manual=dictionary('manual.txt') if (base/'manual.txt').exists() else {}
terms={'Component':'元件','Components':'元件','Device':'器件','Devices':'器件','Room':'布局分区','Symbol':'符号','Symbols':'符号','Xtalk':'串扰'}
terms_re=re.compile(r'(?<![\w/.\\-])('+'|'.join(terms)+r')(?![\w/.\\-])',re.ASCII)
special={'findwin','findcustom','find','mini','status','prmedit','options','xsection','sxconstraint','CVDialog','wb_constraints','swap_component','swapcomp_msm','padedit','padlist','dfaConstraintSetup'}
visible=set('Comp Comps Component Components Symbol Symbols Device Devices Room Rooms Part Ratsnests'.split())
punct=re.compile(r'%(?:[-+#0 *\d.]*[hlLjtz]*[A-Za-z%]|\d+|.)|&(?:amp|apos|quot|lt|gt|#[0-9]+);|&[a-zA-Z0-9]|\\[rnt]|\{[0-9]*\}')
def protected(s):return (punct.findall(s),s.count('&'),s.count('%'),s.count('\n'),s.count('\t'))
def normalize(source,t,c):
 if len(source)>450 or re.search(r'[\n\r\t<>]|https?://|[a-zA-Z]:\\|[a-z_]+/[a-z_]+/',source) or source!=source.strip():return None
 if not (' ' in source or source.endswith(':') or (source in visible and c in special)):return None
 if re.search(r'\b[A-Z0-9_]{3,}_[A-Z0-9_]+\b|\b[A-Z]+/[A-Z]+\b|\.exe\b|\.dll\b|\.scr\b|\.ini\b',source):return None
 if re.search(r'(?i)press\s+(alt|ctrl|control|shift)|ctrl\+|alt\+|(?<!\w)RMB(?!\w)',source):return None
 # Change only free-standing UI words whose English counterparts also occur in the source.
 def sub(m):
  k=m.group()
  if k.startswith('Component') and re.search(r'(?i)\bcomp(?:s|onents?)?\d?\b',source):return '元件'
  if k.startswith('Symbol') and re.search(r'(?i)\bsymbols?\b',source):return '符号'
  if k.startswith('Device') and re.search(r'(?i)\bdevices?\b',source):return '器件'
  if k=='Room' and c in special and re.search(r'(?i)\brooms?\b',source):return '布局分区'
  if k=='Xtalk' and c=='sxconstraint':return '串扰'
  return k
 new=terms_re.sub(sub,t)
 if re.search('(?i)pad\\s*stack',source):new=new.replace('焊盘层叠','焊盘栈')
 if re.search('(?i)rat',source):new=new.replace('鼠线','飞线')
 if new==t:return None
 new=re.sub(r'(?<=[一-鿿]) (?=(?:元件|器件|符号|布局分区|串扰))','',new)
 new=re.sub(r'(元件|器件|符号|布局分区|串扰) (?=[一-鿿])',r'\1',new)
 return new
def generate():
 results={}
 reasons=collections.Counter()
 for c,s,t in uncovered:
  if 'RMB' in c or c in ('QMenu','TopLevelMenu') or not s or not t:continue
  if c.startswith('Tooltip') or c=='QAction':
   new=commands.get(s)
   reason='hover' if c.startswith('Tooltip') else 'action'
  elif (c+' '+s) in manual or ('* '+s) in manual:
   new=manual.get(c+' '+s,manual.get('* '+s))
   reason='manual'
  else:
   new=normalize(s,t,c)
   reason='terms'
  if not new or new==t or not zh.search(new):continue
  if protected(s)!=protected(new):continue
  if any(x in s+new for x in '\r\n\t\0\ufffd') or len(new)>len(t)*2+20:continue
  assert (c,s) in cat and (c,s) not in covered
  results[c,s]=new
  reasons[reason]+=1
 rows=[[c,s,z] for (c,s),z in sorted(results.items())]
 path=base/'messages.json'
 path.write_text(json.dumps(rows,ensure_ascii=False,indent=1),encoding='utf8')
 assert json.loads(path.read_text('utf8'))==rows
 print('entries',len(rows),reasons)
 print(groups(rows,28))
 print('unused command keys',set(commands)-{s for c,s,t in uncovered if c=='QAction' or c.startswith('Tooltip')})
 return rows
if __name__=='__main__':generate()
