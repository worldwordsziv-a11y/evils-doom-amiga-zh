import json, os, re, sys, time
from pathlib import Path
sys.path.insert(0,'work/town')
sys.argv = ['probe','WinUAE_1',sys.argv[1]]
from native_item_smoke import cmd,fire,memory
from build_town import town_characters, town_item_names, omd_translations, encode, fixed_menu_translations
ct=json.loads(Path('work/interactive-sample.zh.json').read_text(encoding='utf-8'))
menu=fixed_menu_translations()
omd=omd_translations()
chars=town_characters(ct,menu,omd,town_item_names())
mapping={c:bytes((0x80+i//63,0xbf+i%63)) for i,c in enumerate(chars)}
expected=encode(omd['6d96'],mapping)
base=None
end=time.monotonic()+48
while time.monotonic()<end:
 if base is None:
  matches=re.findall(r'^ ([0-9A-F]{8})\s*$',cmd('DBG s 12345678000010ae0000def80000dee8 2d8000 2e8000 2'),re.M)
  if len(matches)==1: base=int(matches[0],16)
 if base is not None and expected in memory(base+0xdee8+0x1894,2): break
 pc=int(cmd('DBG r').splitlines()[-2].split()[0],16)
 if 0x2c8000 <= pc <= 0x2c9b00: fire()
 time.sleep(.3)
else: raise RuntimeError('Missing start menu')
def click(addr,x,y,y_origin,right=False):
 cmd(f'DBG W {addr:x} {(x-66)//2:04x}.W {(y-y_origin)//2:04x}.W')
 time.sleep(.13)
 fire(right=right)
 time.sleep(.32)
menu_pointer=base+0xdee8+0x1d6
print('Menu base',hex(base),flush=True)
click(menu_pointer,135,437,38)
for _ in range(3): click(menu_pointer,690,529,38)
click(menu_pointer,135,521,38)
until=time.monotonic()+21
while time.monotonic()<until:
 if memory(base,1).startswith(b'DCLL'): break
 time.sleep(.28)
else: raise RuntimeError('The original H save did not enter the dungeon')
time.sleep(2)
context=base+0x12bda
click(context+0x9da,350,346,27,True)
time.sleep(.9)
assert memory(context+0x45ca,1)[:2]==b'\x00\x01','Inventory page did not open'
assert memory(context+0x3fe4,1).startswith(b'Vantan\0'),'Saved name changed'
age=int.from_bytes(memory(context+0x3fe4+0x86,1)[:2],'big')
cmd('DBG sc')
print('Native Vantan inventory captured, age',age,flush=True)
click(context+0x9da,420,348,27,True)
assert memory(context+0x45ca,1)[:2]==b'\x00\x00','Inventory page did not close'
click(context+0x9da,197,421,27)
cmd('EVT KEY_HELP 1')
time.sleep(.13)
cmd('EVT KEY_HELP 0')
time.sleep(.9)
cmd('DBG sc')
print('Native spellbook Help view captured',flush=True)
