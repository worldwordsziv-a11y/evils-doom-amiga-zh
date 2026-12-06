from pathlib import Path
import json
from struct import pack, pack_into, unpack_from
from bitmap_standard import ANIMATION_MASK_WIDTH, INTRO, animation_glyph, preserve_interlaced_strokes

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT / 'original/EvilsDoom/PRG/INT.DAT'
DESTINATION = ROOT / 'emu/sys/EvilsDoom/PRG/INT.DAT'
CONTROLS = set(' #$&/*%')
FONT_WIDTH = INTRO.width
ROW_STRIDE = ANIMATION_MASK_WIDTH // 8
GLYPH_ROWS = INTRO.height
OLD_CHIP_START = 0x6ddc
FONT_LOAD_SITES = (0x23c0, 0x24a8, 0x24c6)
SCENES = (
    ('1c58', 320, 210), ('1db5', 354, 14), ('1dda', 354, 14),
    ('1dfe', 354, 14), ('1e19', 354, 14), ('1e34', 354, 14),
    ('1e57', 354, 14), ('1e71', 384, 100), ('1e8f', 480, 200),
    ('1f08', 364, 14), ('1f3f', 364, 14), ('1f7b', 364, 14),
    ('1fc0', 364, 14), ('2003', 510, 30), ('20b4', 376, 14),
    ('2161', 376, 14), ('220b', 376, 18),
)


def boost_subtitle_contrast(data):
    # The lower 128 AGA colors contain the scene. Only the matching upper
    # 128 colors participate in the subtitle fade toward white and back.
    code_start = 0x9c4
    code_size = unpack_from('>I', data, code_start - 4)[0]
    tail = code_start + code_size * 4
    assert (code_size, tail) == (0x958, 0x2f24)
    assert unpack_from('>I', data, 0x18)[0] == code_size
    assert unpack_from('>I', data, tail)[0] == 1004  # HUNK_RELOC32
    color_step = 0x2dc4
    for address in (0x2cae, 0x2d14):
        assert unpack_from('>Hh', data, address) == (0x6100, color_step - address - 2)
        pack_into('>h', data, address + 2, tail - address - 2)
    # The palette loop saves 15 registers. Its caller's return address is
    # underneath those registers and the two nested BSR return addresses.
    # Keep the original single color step for the selected copyright design.
    helper = bytearray.fromhex('242f 0044')  # MOVE.L 68(A7),D2
    for caller, fade in ((0x1336, 0x1484), (0x1348, 0x14aa)):
        assert unpack_from('>Hh', data, caller) == (0x6100, fade - caller - 2)
        pc = tail + len(helper) + 2
        helper.extend(pack('>HhH', 0x487a, caller + 4 - pc, 0xb49f))  # PEA; CMP.L (A7)+,D2
        pc = tail + len(helper) + 2
        helper.extend(pack('>Hh', 0x6700, color_step - pc))  # BEQ.W
    for opcode in (0x6100, 0x6000):
        pc = tail + len(helper) + 2
        helper.extend(pack('>Hh', opcode, color_step - pc))  # BSR.W; BRA.W
    assert len(helper) % 4 == 0
    data[tail:tail] = helper
    for size_at in (0x18, code_start - 4):
        pack_into('>I', data, size_at, code_size + len(helper) // 4)


def build():
    data = bytearray(ORIGINAL.read_bytes())
    translation = json.loads((ROOT / 'intro.zh.json').read_text(encoding='utf-8-sig'))
    assert tuple(translation) == tuple(key for key, _, _ in SCENES)
    characters = sorted({ch for lines in translation.values() for line in lines for ch in line} - CONTROLS)
    available = [byte for byte in range(1, 0xff) if chr(byte) not in CONTROLS]
    if len(characters) > len(available):
        raise ValueError(f'{len(characters)} glyphs exceed {len(available)} indices')
    code = dict(zip(characters, available, strict=False))
    glyphs = {ch: preserve_interlaced_strokes(animation_glyph(ch)) for ch in characters}

    # Glyph table offsets are signed. The table sits between two halves of
    # the glyph data so that both sides stay within range.
    half = len(characters) // 2
    size = GLYPH_ROWS * ROW_STRIDE
    table_size = (0xff - 1) * 4
    table_start = half * size
    payload = bytearray(len(characters) * size + table_size)
    for index, ch in enumerate(characters):
        glyph_pos = index * size + (table_size if index >= half else 0)
        assert len(glyphs[ch].tobytes()) == size
        payload[glyph_pos:glyph_pos + size] = glyphs[ch].tobytes()
        pack_into('>hH', payload, table_start + (code[ch] - 1) * 4, glyph_pos - table_start, FONT_WIDTH)

    for key, anchor, first_row in SCENES:
        offset = int(key, 16)
        original_end = data.index(0, offset)
        lines = translation[key]
        old = data[offset:original_end]
        source_controls = [byte for byte in old if byte in b'#$&/*%\xff']
        draft_controls = [ord(ch) for ch in '\xff'.join(lines) if ch in '#$&/*%\xff']
        if source_controls != draft_controls:
            raise ValueError(f'{key} changes the subtitle control sequence')
        assert b'\0' not in old
        enc = b'\xff'.join(bytes(ord(ch) if ch in CONTROLS else code[ch] for ch in line) for line in lines)
        if len(enc) > original_end - offset:
            raise ValueError(f'{key} exceeds original string space')
        data[offset:original_end + 1] = enc.ljust(original_end - offset + 1, b'\0')

    size_chip = unpack_from('>I', data, OLD_CHIP_START - 4)[0]
    assert size_chip * 4 == 0x6d58
    for site in FONT_LOAD_SITES:
        assert unpack_from('>I', data, site)[0] == 0xa08
        pack_into('>I', data, site, size_chip * 4 + table_start)
    for operand in (0x2302, 0x23f0, 0x2408, 0x2422):
        assert data[operand:operand + 2] == b'\x00\x20'
        pack_into('>H', data, operand, 1)
    assert data[0x23f6:0x23f8] == b'\x00\x5b'
    data[0x23f6:0x23f8] = b'\x00\xff'
    assert len(payload) % 4 == 0
    new_size = size_chip + len(payload) // 4
    assert unpack_from('>I', data, 36)[0] == 0x40000000 | size_chip
    pack_into('>I', data, 36, 0x40000000 | new_size)
    pack_into('>I', data, OLD_CHIP_START - 4, new_size)
    end = OLD_CHIP_START + size_chip * 4
    data[end:end] = payload
    boost_subtitle_contrast(data)
    DESTINATION.write_bytes(data)
    (ROOT / 'intro-patched.dat').write_bytes(data)
    print(f'{len(SCENES)} subtitle strings; {len(code)} glyphs; {len(payload)} additional chip bytes')


if __name__ == '__main__':
    build()
