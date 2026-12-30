from pathlib import Path
import sys, json,shutil
here=Path(__file__).resolve().parent
base=here.parent.parent
repo=base/'baseline/174/share'
fonts=json.loads((here/'fonts/fonts.json').read_text('utf8'))
def family(key):return fonts[key]['family'].encode()
def sheets(mode):
 for rel in ('cdssetup/common/themes/allegro.qss','cdssetup/common/themes/dark/cmgr.qss','cdssetup/common/themes/light/cmgr.qss','local/consmgr/tv.qss','local/consmgr/tv_dark.qss'):
  old=(repo/rel).read_bytes()
  assert b'/* Cadence174ZH' in old
  plain=old[:old.index(b'\r\n/* Cadence174ZH')]
  cm=family('Cmgr' if mode=='bilingual' else 'CmgrZH')
  styled=old.replace(b'CM174 Scoped Labels',cm).replace(b'PCB174 Scoped Labels',family('Popup'))
  if rel.endswith('/allegro.qss'):
   styled+=b'\r\nCVPLayerGrid QLabel, SPBFoldDockTitle, SPBFoldDockTitle QLabel { font-family: "'+family('Pane')+b'"; }\r\n'
   styled+=(here.parent/'padqa/release/pad.qss').read_bytes().replace(b'CZ Pads e5ef566',family('Pads'))
  elif rel.endswith('/cmgr.qss'):
   styled+=b'\r\nCCMQtMainFrame QMenu, CCMQtMainFrame QMenuBar, CCMQtMainFrame QToolButton, CCMQtMainFrame QDockWidget::title, CCMQtMainFrame QDockWidget SPBFoldDockTitle QLabel, CCMQtMainFrame QHeaderView::section { font-family: "'+cm+b'"; }\r\n'
  yield 'share/'+rel,plain,styled
if __name__=='__main__':
 for mode in ['zh','bilingual']:
  dest=here/('private-'+mode)
  shutil.copytree(repo/'cdssetup/common/themes',dest,dirs_exist_ok=True)
  for rel,en,translated in sheets(mode):
   if '/themes/' in rel:(dest/rel.split('/themes/')[1]).write_bytes(translated)
