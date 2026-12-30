import sys,subprocess,json,zipfile
from simulation_xml import mg,quiet,home,here
with mg.lock(),zipfile.ZipFile(home/'package.zip') as src:
 manifest=json.loads(src.read('manifest.json'))
 rel='share/orResources/OrCAD_ModelEd/XML/ENU/OrCAD_ModelEd.xml'
 for v,r in mg.ROOTS.items():
  row=manifest['versions'][v]['files'][rel]
  orig=src.read(row['before'])
  cn=src.read(row['zh'])
  quiet()
  target=mg.resource(r,rel)
  mg.atomic(target,cn,orig)
  try:
   subprocess.run([sys.executable,'-B',str(here/'sim_run.py'),v,'modeled'],timeout=48,check=True)
  finally:
   mg.atomic(target,orig,cn)
   assert target.read_bytes()==cn
   print(v,'default XML test completed, restored Chinese')

