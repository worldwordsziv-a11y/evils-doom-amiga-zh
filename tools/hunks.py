from pathlib import Path
from struct import unpack_from
data=Path('work/original/EvilsDoom/PRG/INT.DAT').read_bytes()
u=lambda p:unpack_from('>I',data,p)[0]
p=40
n=-1
while p<len(data):
    tag=u(p); p+=4
    if tag in (1001,1002,1003):
        size=u(p)*4;p+=4;n+=1
        print(n,tag,hex(p),hex(size))
        if tag!=1003:p+=size
    elif tag==1004:
        while cnt:=u(p):
            dest=u(p+4)
            hits=[hex(off) for i in range(cnt) if (off:=u(p+8+4*i)) in (0x24a8-0x9c4,0x24c6-0x9c4,0x23c0-0x9c4)]
            print(' rel',hex(p-4),cnt,dest,hits)
            p+=8+cnt*4
        p+=4
    elif tag!=1010:
        print('unknown',tag,hex(p-4));break

