from pathlib import Path
import sys
sys.path.insert(0,'../padqa')
import qm
terms=dict(x.split('\t') for x in Path('terms.tsv').read_text('utf8').splitlines())
m={(a,b):z for a,b,z in qm.read(Path('C:/CadenceZH/resources/174/zh/dict/customdict_zh.qm'))}
for i,c in enumerate(('mini','acon_mini','dtun_mini','sld_mini','dynshape_msm','MiniStatus','Ministatus','Form','Options','SPBMainWindow','QLabel','QCheckBox')):
 for k,v in terms.items():m[c,k]=str(i)+v
qm.write(Path('probe/dict/customdict_zh.qm'),m)
