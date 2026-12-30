from spice166 import *
import psutil,subprocess,sys
sys.path.insert(0,str(home))
import manage
def quiet():
 return all((p.info['name'] or '').casefold()!='capture.exe' for p in psutil.process_iter(['name']))
assert quiet()
pre=target.read_bytes()
assert sha(pre)==original
before=dst/'original-orpicis.dll'
if not before.is_file():before.write_bytes(pre)
assert before.read_bytes()==pre
ps_before=spice.read_bytes()
assert sha(ps_before)==digest
ps_after=(dst/'spice-zh.dll').read_bytes()
trial=(dst/'cis-zh.dll').read_bytes()
try:
 assert quiet()
 manage.atomic(target,pre,trial)
 manage.atomic(spice,ps_before,ps_after)
 subprocess.run([sys.executable,'-B',str(here/'capture_run.py'),'166'],timeout=110,check=True)
finally:
 if quiet() and spice.read_bytes()==ps_after:manage.atomic(spice,ps_after,ps_before)
 if quiet() and target.read_bytes()==trial:manage.atomic(target,trial,pre)
 assert sha(target.read_bytes())==original
 print('Original restored after test')
