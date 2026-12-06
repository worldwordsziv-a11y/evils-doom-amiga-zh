from pathlib import Path
import re
from capstone import *
r=Path('work/original/EvilsDoom/PRG')
m=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_020)
m.skipdata=True
for p in (r/'OUT.DAT',r/'BEL.dat',r/'CLL.dat',r/'IOW.dat',r/'MIN.dat',r/'MYT.dat'):
 b=p.read_bytes()
 print('\n'+p.name, 'header',b[:52].hex(' ',4))
 for pat in ('EVIL:PRG/', 'Evil:pRg/', 'IEXE.DAT','DISPFONT.DAT', 'Do you wish to continue', 'You found stairway','Save game'):
  for hit in re.finditer(re.escape(pat.encode()),b,re.IGNORECASE):
   print(hex(hit.start()), repr(b[hit.start():b.find(b'\0',hit.start())][:46]))
 for match in re.finditer(rb'\x0c[\x00-\x07]\x00[\xfe\xff]', b):
  i=match.start()
  if i%2:continue
  print(f'{i:05x}:',' | '.join(f'{c.mnemonic} {c.op_str}' for c in m.disasm(b[i:i+15],i)))
 if p.name in ('OUT.DAT','CLL.dat'):
  lines=[f'{i.address:05x} {i.bytes.hex():16} {i.mnemonic} {i.op_str}' for i in m.disasm(b,0)]
  (Path('work/dungeon')/(p.stem+'.asm')).write_text('\n'.join(lines),encoding='utf8')
