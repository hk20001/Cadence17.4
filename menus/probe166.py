"""Build experimental CM 16.6 title probes only. No installation or application startup."""
from build import ROOTS,HERE,write,digest
src=ROOTS['16.6']/'share/pcb/consmgr/consmgr.mcf'
original=src.read_bytes()
if not original.isascii() or original.count(b'(ColumnHeader "Objects"')!=7:
    raise ValueError('Unknown version of consmgr.mcf')
for mode,title in [('ascii',b'CHK166X'),('gbk','对象ABC'.encode('gbk')),('utf8','对象Z'.encode('utf8'))]:
    before=b'(ColumnHeader "Objects"'
    after=b'(ColumnHeader "'+title+b'"'
    data=original.replace(before,after)
    if len(data)!=len(original) or data.replace(after,before)!=original:raise ValueError('Unexpected data differences')
    write(HERE/'probe166'/mode/'consmgr.mcf',data)
    print(mode,digest(data))
