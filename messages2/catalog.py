"""Read-only source inspection, run with python -B."""
from pathlib import Path
import re, sys, json, collections
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'padqa'))
import qm
raw=qm.read()
cat={(a,b):c for a,b,c in raw}
zh=re.compile('[一-龿]')
def load(mode):
 path=base.parent.parent/'resources/174'/mode/'custom.tsv'
 return {(a,b):z for a,b,z in [line.split('\t') for line in path.read_text('utf-8-sig').splitlines()]}
modes={k:load(k) for k in ('zh','bilingual')}
covered=set().union(*modes.values())
uncovered=[(c,s,t) for (c,s),t in cat.items() if (c,s) not in covered and not c.startswith(('TopLevelMenu','RMBTopLevelMenu'))]
english=[(c,s,t) for c,s,t in uncovered if not zh.search(t) and re.search('[A-Za-z]{3}',s)]
def groups(rows,n=30):return collections.Counter(c.split('::')[0] for c,s,t in rows).most_common(n)
if __name__=='__main__':
 print('raw',len(raw),len(cat),'covered',len(covered),'uncovered',len(uncovered),'english',len(english))
 print(groups(uncovered,70))
 print(groups(english,70))
 print('types:',[k for k in set(c.split('::')[0] for c,s,t in uncovered) if re.search('(?i)msg|err|message|tooltip|option|cmgr|ccm|constraint|help|hint|status|warning|prompt',k)][:180])

