from pathlib import Path
import struct
from capstone import *
d=(Path('work/original/EvilsDoom/PRG/INT.DAT')).read_bytes()
print([hex(v) for v in struct.unpack_from('>26I',d)])
m=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_020)
m.skipdata=True
with open('work/int.asm','w',encoding='utf-8') as f:
 for i in m.disasm(d[0x2c:0x9500],0x2c):
  print(f'{i.address:04x} {i.bytes.hex():14} {i.mnemonic} {i.op_str}', file=f)
