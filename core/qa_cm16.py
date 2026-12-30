from menu16 import *
from ctypes import wintypes as W
u=C.windll.user32
u.CreateDesktopW.restype=C.c_void_p
d=u.CreateDesktopW('CQ_Menu_'+str(__import__('os').getpid()),None,None,0,0x1ff,None)
assert d and u.SetThreadDesktop(C.c_void_p(d))
u.LoadMenuIndirectW.restype=C.c_void_p
u.GetSubMenu.restype=C.c_void_p
def visit(h,depth,items):
 for ix in range(u.GetMenuItemCount(h)):
  buf=C.create_unicode_buffer(1024)
  u.GetMenuStringW(h,ix,buf,1024,0x400)
  sub=u.GetSubMenu(h,ix)
  item=None if sub else u.GetMenuItemID(h,ix)
  items.append((depth,item,buf.value))
  if sub:visit(C.c_void_p(sub),depth+1,items)
def check(b):
 h=C.c_void_p(u.LoadMenuIndirectW(b))
 assert h
 try:
  items=[]
  visit(h,0,items)
  assert items==[(d,i,s) for d,o,i,s in parse(b)]
  return items
 finally:u.DestroyMenu(h)
changed=0
for k,data in menus(here/'cm16-out/consmgr.dll').items():
 orig=menus(src)[k]
 if orig==data:continue
 prev,now=check(orig),check(data)
 assert [(d,i) for d,i,t in prev]==[(d,i) for d,i,t in now]
 changed+=sum(a!=b for a,b in zip(prev,now))
print('Windows native menu load and command check passed:',changed)
