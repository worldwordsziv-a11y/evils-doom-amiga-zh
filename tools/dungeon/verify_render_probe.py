from pathlib import Path
import json
import os
import struct
import sys

if os.environ.get('EXTRA_DEPS_DIR'):
    sys.path.insert(0, os.environ['EXTRA_DEPS_DIR'])
from unicorn import Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN
from unicorn.m68k_const import (
    UC_CPU_M68K_M68020, UC_M68K_REG_A0, UC_M68K_REG_A2, UC_M68K_REG_A3,
    UC_M68K_REG_A1, UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_D0,
    UC_M68K_REG_D2, UC_M68K_REG_D3, UC_M68K_REG_D4, UC_M68K_REG_PC,
)

from build_render_probe import PROBE_ORIGIN, STATUS, TOWN, compile_routines, glyph
from build_dungeon import build, local_translations, text_glyphs, LOG_SLOTS, ROUTINE_SLOT_SIZE
from build_render_probe import make_atlas
from extract_dungeon import SOURCE

WORK = Path(__file__).resolve().parent
BASE = 0x100000
INPUT = BASE + 0x50000
OUTPUT = BASE + 0x60000
ENGINE = BASE + 0x68000
ASCII_FONT = BASE + 0x70000
LARGE_ASCII = BASE + 0x72000
STACK = BASE + 0x78000
RETURN = BASE + 0x7f000


def check(name, metadata, chars):
    image, labels = compile_routines(metadata, chars)
    uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
    uc.ctl_set_cpu_model(UC_CPU_M68K_M68020)
    uc.mem_map(BASE, 0x80000)
    uc.mem_write(BASE,(SOURCE/name).read_bytes())
    uc.mem_write(BASE+PROBE_ORIGIN,image)
    uc.mem_write(ENGINE+int(metadata['status_font_a6'],16),struct.pack('>I',ASCII_FONT))
    for height, stride, address in ((13,64,ASCII_FONT),(25,96,LARGE_ASCII)):
        for y in range(height):
            uc.mem_write(address+y*stride+ord('A')-32,bytes((y+32,)))

    for label,profile in [('status_glyph',STATUS),('large_glyph',TOWN)]:
        def draw(code,index):
            uc.mem_write(INPUT,code+b'\0')
            uc.mem_write(OUTPUT,b'\0'*(46*profile.height))
            uc.mem_write(STACK,struct.pack('>I',RETURN))
            for reg,value in [(UC_M68K_REG_A0,INPUT+index+1),(UC_M68K_REG_A2,LARGE_ASCII),
                    (UC_M68K_REG_A3,OUTPUT),(UC_M68K_REG_A6,ENGINE),(UC_M68K_REG_A7,STACK),
                    (UC_M68K_REG_D0,0xa5c00000|code[index])]:
                uc.reg_write(reg,value)
            uc.emu_start(BASE+labels[label],RETURN,count=1200)
            assert uc.reg_read(UC_M68K_REG_PC)==RETURN,(name,label,'return')
            assert uc.reg_read(UC_M68K_REG_A0)==INPUT+index+1,(name,label,'cursor')
            return bytes(uc.mem_read(OUTPUT,46*profile.height))[::46]
        for c in '伤盾术楼水':
            i=chars.index(c)
            raw=bytes((0x80+i//63,0xbf+i%63))
            bitmap=glyph(c,profile).tobytes()
            assert draw(raw,0)==bitmap[::2],(name,label,c,'left')
            assert draw(raw,1)==bitmap[1::2],(name,label,c,'right')
        assert draw(bytes((0x80,)),0)==bytes(profile.height),(name,label,'incomplete pair')
        assert draw(b'A',0)==bytes(range(32,32+profile.height)),(name,label,'ASCII')
    print(f'{name}: correct bytes in both glyph paths, both halves, malformed pairs and original ASCII.')

def check_log(name, metadata, messages, shared, chars):
    uc = Uc(UC_ARCH_M68K, UC_MODE_BIG_ENDIAN)
    uc.ctl_set_cpu_model(UC_CPU_M68K_M68020)
    uc.mem_map(BASE, 0x80000)
    shared_atlas = PROBE_ORIGIN + ROUTINE_SLOT_SIZE
    image, routines = build(name, metadata, messages, shared, chars, PROBE_ORIGIN, shared_atlas)
    uc.mem_write(BASE, bytes(image))
    uc.mem_write(BASE+PROBE_ORIGIN, routines)
    uc.mem_write(BASE+shared_atlas, make_atlas(chars))
    loop = BASE + int(metadata['message_loop'],16)
    table = int(metadata['text_table'],16)
    for y in range(25):
        uc.mem_write(LARGE_ASCII+y*96+ord('A')-32, bytes((y+32,)))

    def draw(source, stop):
        uc.mem_write(OUTPUT, b'\0'*(80*25))
        uc.mem_write(STACK, struct.pack('>I',RETURN))
        registers = {
            UC_M68K_REG_A0: OUTPUT, UC_M68K_REG_A1: LARGE_ASCII, UC_M68K_REG_A2: source,
            UC_M68K_REG_A3: OUTPUT, UC_M68K_REG_A6: ENGINE, UC_M68K_REG_A7: STACK,
            UC_M68K_REG_D0: 0, UC_M68K_REG_D2: 80, UC_M68K_REG_D3: 96, UC_M68K_REG_D4: 32,
        }
        for register,value in registers.items():
            uc.reg_write(register, value)
        uc.emu_start(loop, stop, count=15000)
        assert uc.reg_read(UC_M68K_REG_PC) == stop, (name,'message loop return')
        return bytes(uc.mem_read(OUTPUT, 80*25))

    for key in LOG_SLOTS:
        pos = table+struct.unpack_from('>H',image,table+2*int(key,16))[0]
        string = messages[key]
        expected = [bytearray() for _ in range(25)]
        for c in string:
            if c in chars:
                columns = glyph(c,TOWN).tobytes()
            else:
                columns = bytes(25) if c != 'A' else bytes(range(32,57))
            width = 2 if c in chars else 1
            for y in range(25):
                expected[y].extend(columns[y*width:(y+1)*width])
        actual = draw(BASE+pos, RETURN)
        for y in range(25):
            row = actual[y*80:(y+1)*80]
            assert row == expected[y].ljust(80,b'\0'), (name,key,y,row.hex(),expected[y].hex())
    uc.mem_write(INPUT, b'A\xff')
    actual = draw(INPUT, loop+42)
    assert actual[::80] == bytes(range(32,57)), (name,'mixed log and newline')
    print(f'{name}: original log loop draws {len(LOG_SLOTS)} Chinese messages and preserves text controls.')

if __name__=='__main__':
    data=json.loads((WORK/'dungeon-text.en.json').read_text(encoding='utf8'))
    messages=json.loads((WORK/'dungeon-common.zh.json').read_text(encoding='utf-8-sig'))
    chars=text_glyphs(messages,local_translations())
    for name,entry in data['modules'].items():
        check(name,entry,chars)
        check_log(name,entry,messages,data['shared'],chars)



