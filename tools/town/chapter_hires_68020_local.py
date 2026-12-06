import os,re,sys
from pathlib import Path
from struct import pack
if os.environ.get('EXTRA_DEPS_DIR'):
    sys.path.insert(0, os.environ['EXTRA_DEPS_DIR'])
sys.path[:0]=[str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN
from unicorn.m68k_const import *
from build_town import interlude_mapping,interlude_translations
from bitmap_standard import animation_glyph
root=Path('work/town')
base,mirror,low,chip,ctx,stack,ret=0x100000,0x300000,0x400000,0x500000,0x600000,0x6f0000,0x6fff00
pitch,plane_size=88,88*548
labels={k:int(v,16) for k,v in re.findall(r'(?m)^(chapter_\w+)\s+EXPR\(\d+=0x([0-9A-Fa-f]+)\)',(root/'town_font.lst').read_text())}
uc=Uc(UC_ARCH_M68K,UC_MODE_BIG_ENDIAN)
uc.ctl_set_cpu_model(UC_CPU_M68K_M68020)
uc.mem_map(base,0x600000)
uc.mem_write(base,(root/'patched/PRG/OUT.DAT').read_bytes())
src=(root/'chapter_hires_background.bin').read_bytes()
uc.mem_write(low+0x400,src)
uc.mem_write(ctx+0x1f2,pack('>I',low))
uc.mem_write(ctx,pack('>I',chip))
uc.mem_write(chip+0x5f58,(root/'chapter_hires_copper.bin').read_bytes())
uc.mem_write(base+labels['chapter_display'],pack('>I',mirror))
def run(label,values,limit):
    uc.mem_write(stack,pack('>I',ret))
    uc.reg_write(UC_M68K_REG_A7,stack)
    uc.reg_write(UC_M68K_REG_A6,ctx)
    for register,value in values.items():uc.reg_write(register,value)
    uc.emu_start(base+labels[label],ret,count=limit)
    assert uc.reg_read(UC_M68K_REG_PC)==ret,(label,hex(uc.reg_read(UC_M68K_REG_PC)))
def copy(x,y,w,h,planes,limit):
    run('chapter_copy_rect',dict(zip((UC_M68K_REG_D0,UC_M68K_REG_D1,UC_M68K_REG_D2,UC_M68K_REG_D3,UC_M68K_REG_D4),(x,y,w,h,planes))),limit)
copy(0,0,44,274,8,5000000)
expand=[bytes.fromhex(''.join('03cf'[v>>shift&3] for shift in (6,4,2,0))) for v in range(256)]
expected=b''.join(b''.join(expand[v] for v in src[i*0x55a0+y*80+18:i*0x55a0+y*80+62])*2 for i in range(8) for y in range(274))
assert bytes(uc.mem_read(mirror,len(expected)))==expected
print('All eight background planes match',flush=True)
atlas=list(interlude_mapping(interlude_translations()))
uc.mem_write(ctx+0x4a,pack('>HH',188,38))
run('chapter_draw_glyph',{UC_M68K_REG_D0:atlas.index('事')},30000)
bitmap=animation_glyph('事').tobytes()
for y in range(48):
    assert uc.mem_read(mirror+0x60000+(76+y)*pitch+11,3)==bitmap[y*6:y*6+3],y
copy(4,30,8,75,4,150000)
for y in range(48):
    for plane in range(8):
        idx=plane*plane_size+(76+y)*pitch+11
        assert uc.mem_read(mirror+idx,3)==bytes((b|m) if plane==0 else (b&~m) for b,m in zip(expected[idx:idx+3],bitmap[y*6:y*6+3]))
print('Original opening glyph remains exact through an overlapping portrait refresh',flush=True)
run('chapter_copper',{UC_M68K_REG_A3:mirror+0x5e400,UC_M68K_REG_A4:mirror+0x5ee00,UC_M68K_REG_D7:0},15000)
field=bytes(uc.mem_read(mirror+0x5e400,0x8cc))
assert field[:4]==bytes.fromhex('01fc0001')
assert field[0x85c:0x870]==bytes.fromhex('009400d0010200cc01080058010a005800e00030')
assert field[0x8b0:0x8b8]==bytes.fromhex('01008214ffdffffe')
assert field[-12:]==bytes.fromhex('008000350082ee00fffffffe')
print('Native AGA field setup validated')
