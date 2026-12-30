from pathlib import Path
import sys, re, collections
sys.path.insert(0,"C:/Cadence174ZH")
import constraint_display as cd
here=Path(__file__).resolve().parent
src=Path('C:/Cadence/SPB_16.6/share/pcb/consmgr/consmgr.mcf')
defs={**cd.cm.terms(),**{k.casefold():re.sub(r" \("+re.escape(k)+r"\)$","",v) for k,v in cd.labels().items()}}
defs.update({'conductivity':'电导率','etch factor':'蚀刻因子','freq. dep. file':'频率相关文件','same net spacing':'同网络间距','drc':'规则检查','properties':'属性','spacing':'间距约束','physical':'物理约束','assembly':'装配','electrical':'电气约束','max':'最大值','total etch length':'走线总长','prop delay':'传播延迟'})
defs.update({'bb via':'盲埋孔','attachment type':'附接类型','connection type':'连接类型','s':'S'})
def generate():
 raw=src.read_bytes()
 count=collections.Counter()
 labels={}
 pat=re.compile(rb'^([ \t]*\((ColumnHeader|Column)\s+")([^"\r\n]*)(")',re.M)
 def sub(m):
  key=m[3].decode('ascii').strip()
  val=defs.get(key.casefold())
  if not val or not re.search('[一-鿿]',val) or '"' in val:return m[0]
  count[m[2].decode()]+=1
  labels[key]=val
  return m[1]+val.encode('gbk')+m[4]
 out=pat.sub(sub,raw)
 assert pat.sub(rb'\1\4',raw)==pat.sub(rb'\1\4',out)
 (here/'cm166.mcf').write_bytes(out)
 (here/'cm166.tsv').write_text(''.join(a+'\t'+b+'\n' for a,b in sorted(labels.items())),encoding='utf8')
 print(count,len(labels))
if __name__=='__main__':generate()
