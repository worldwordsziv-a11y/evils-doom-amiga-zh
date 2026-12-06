import json
import os
from struct import pack
import sys

from build_town import FIXTURES, ROOT, encode, fixed_menu_translations, omd_translations, town_characters, town_item_names

if os.environ.get('EXTRA_DEPS_DIR'):
    sys.path.insert(0, os.environ['EXTRA_DEPS_DIR'])
from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN
from unicorn.m68k_const import UC_CPU_M68K_M68020, UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_PC


def verify():
    base = 0x100000
    context = base + 0xdee8
    draft = json.loads((ROOT/'interactive-sample.zh.json').read_text('utf8'))
    chars = town_characters(draft, fixed_menu_translations(), omd_translations(), town_item_names())
    mapping = {char: bytes((0x80+i//63, 0xbf+i%63)) for i, char in enumerate(chars)}
    cpu = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
    cpu.ctl_set_cpu_model(UC_CPU_M68K_M68020)
    cpu.mem_map(base, 0x100000)
    cpu.mem_write(base, (FIXTURES/'PRG/OUT.DAT').read_bytes())
    entry = base + 0xf1000
    cpu.mem_write(context+0x34c8, pack('>I', entry))
    cpu.mem_write(entry, b'\0\0')
    for food in (0, 255):
        for water in range(256):
            cpu.reg_write(UC_M68K_REG_A6, context)
            cpu.reg_write(UC_M68K_REG_A7, base+0xf0000)
            cpu.mem_write(context+0x40be, bytes(11)+bytes([food,water])+bytes(15))
            cpu.emu_start(base+0x4f90, base+0x51d4, count=20000)
            assert cpu.reg_read(UC_M68K_REG_PC)==base+0x51d4
            rows = bytes(cpu.mem_read(base+0x9cbc+3*73, 146))
            assert rows[59:73].rstrip(b' ')==encode(f'{food}千焦/{water*10}克',mapping), (food,water,rows[:73])
            assert rows[73:81]==encode('可伤魂体',mapping), (food,water,rows[73:])
    for damage in ((0,5,0),(255,255,255)):
        cpu.reg_write(UC_M68K_REG_A6, context)
        cpu.reg_write(UC_M68K_REG_A7, base+0xf0000)
        cpu.mem_write(context+0x40be, bytes(7)+bytes(damage)+bytes(18))
        cpu.emu_start(base+0x4f90, base+0x51d4, count=20000)
        row = bytes(cpu.mem_read(base+0x9cbc+2*73, 73))
        hit,thrown,shot = damage
        assert encode(f'击 {hit} / 掷 {thrown} / 射 {shot}',mapping) in row, row
        assert encode('防护',mapping) in row
    print('512 food and water combinations preserve both panel rows.')


if __name__ == '__main__':
    verify()
