from pathlib import Path
from struct import unpack_from
from functools import lru_cache
import json
import re
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from build_town import (INTERLUDE_PROFILE, LINE_CELLS, SOURCE, FIXTURES,
                        ROLE_NAMES, TITLE_NAMES, controls, encode, encode_interlude,
                        encode_omd, fixed_menu_translations, interlude_mapping, interlude_translations,
                        read_omd_draft, town_item_names, item_name_table, town_characters,
                        omd_translations)
from extract_tables import TextTable
from save_labels import SAVE_LABELS
from bitmap_standard import animation_glyph


def check_chapter_bounds(chapters):
    # The stock chapter dispatcher uses these two placements for split pages.
    upper = {'1f04', '21ae', '2382', '2660'}
    lower = {'1f96', '222a', '23eb', '26cc'}

    @lru_cache(maxsize=None)
    def ink(character):
        return animation_glyph(character).getbbox()

    for key, paragraph in chapters.items():
        center = (380 - 144) * 2 if key in upper else (320 - 144) * 2
        y = (25 if key in upper else 142 if key in lower else 143) * 2
        for line in paragraph.split('{FF}'):
            printable = re.sub(r'[#$&/*%]', '', line)
            width = sum(12 if char == ' ' else 24 for char in printable)
            x = center - width // 2
            assert 0 <= x and x + width <= 704, (key, line, x, width)
            for char in line:
                if char == '$':
                    y += 8
                elif char == ' ':
                    x += 12
                elif char not in '#&/*%':
                    left, top, right, bottom = ink(char)
                    assert x <= 678 and y <= 524, (key, char, x, y)
                    assert x + right <= 704 and y + bottom <= 548, (key, char, x, y)
                    assert x + left >= 253 or y + top >= 275, (key, char, 'portrait')
                    x += 24
            y += 30

def check_all():
    drafts = json.loads((root/'interactive-sample.zh.json').read_text('utf8'))
    menu = fixed_menu_translations()
    omd = omd_translations()
    interludes = interlude_translations()
    check_chapter_bounds(interludes)
    source_records = {key for key,text in read_omd_draft('txt-dat.en.txt').items() if text.strip()}
    assert source_records == menu.keys() | omd.keys() | interludes.keys()
    subtitle_mapping = interlude_mapping(interludes)
    names=town_item_names()
    glyphs = town_characters(drafts,menu,omd,names)
    mapping = {c:bytes((0x80+i//63,0xbf+i%63)) for i,c in enumerate(glyphs)}
    assert bytes(item_name_table(names,mapping))==(root/'town/town_item_names.bin').read_bytes()
    expected_slot_count = 0
    for name, rows in drafts.items():
        original = TextTable.read((SOURCE/name).read_bytes())
        target_name='OMD/IXZH.DAT' if name=='OMD/IEXE.DAT' else name
        patched = TextTable.read((FIXTURES/target_name).read_bytes())
        assert len(original.indices) == len(patched.indices)
        slot_map={}
        for slot, (old,new) in enumerate(zip(original.indices, patched.indices)):
            assert slot_map.setdefault(old,new) == new, (name,slot)
            if old in original.records:
                base = original.records[old]
                draft=rows.get(f'{old:04x}')
                if draft is not None:
                    target=encode(draft,mapping)
                    assert all(len(row)-len(controls(row))<=LINE_CELLS for row in target.split(b'\xff')), (name,slot)
                    assert controls(base)==controls(target), (name,slot)
                else:
                    target=base
                assert patched.records[new]==target,(name,slot)
            elif old == 0:
                assert new==0,(name,slot)
            else:
                assert old==len(original.source) and new==len(patched.source),(name,slot)
        expected_slot_count += len(original.indices)
    before = (SOURCE/'OMD/TXT.DAT').read_bytes()
    after = (FIXTURES/'OMD/TXT.DAT').read_bytes()
    permitted = set()
    for pos,(english,chinese) in menu.items():
        first = int(pos,16)
        last = first + len(english) + 1
        permitted.update(range(first,last))
        assert before[first:last] == english.encode('ascii') + b'\0'
        assert after[first:last] == (encode(chinese,mapping) + b'\0').ljust(last-first,b'\0')
    assert len(before)==len(after)
    assert all(a==b or i in permitted for i,(a,b) in enumerate(zip(before,after)))
    intro=(FIXTURES/'PRG/INT.DAT').read_bytes()
    town=(FIXTURES/'PRG/OUT.DAT').read_bytes()
    atlas=(root/'town/interlude_glyphs.bin').read_bytes()
    row_size=(INTERLUDE_PROFILE.width+7)//8
    assert len(atlas)==len(subtitle_mapping)*INTERLUDE_PROFILE.height*row_size
    assert town.count(atlas)==1
    padding_mask=(1 << (row_size*8 - INTERLUDE_PROFILE.width))-1
    assert all(byte & padding_mask == 0 for byte in atlas[row_size-1::row_size])
    chapter_atlas=(root/'town/chapter_glyphs.bin').read_bytes()
    assert chapter_atlas == b''.join(animation_glyph(c).tobytes() for c in subtitle_mapping)
    assert town.count(chapter_atlas)==1
    # The stock save roster includes NPCs whose names never occur in the
    # recruitable-character table. Cover the displayed name of every record.
    saved_names = set()
    for path in (SOURCE/'RealSave/SAVE').glob('*/CHAR'):
        raw = path.read_bytes()
        for slot in range(47):
            offset = slot * 214
            field = raw[offset:offset+10].split(b'\0',1)[0]
            assert field and all(32 <= byte < 127 for byte in field), (path,slot)
            saved_names.add(field.decode('ascii'))
    assert saved_names <= (TITLE_NAMES | ROLE_NAMES).keys(), saved_names - TITLE_NAMES.keys() - ROLE_NAMES.keys()
    for name,localized in (TITLE_NAMES | ROLE_NAMES | SAVE_LABELS).items():
        assert name.encode('ascii') + b'\0' + encode(localized,mapping) + b'\0' in town
    directory = encode_omd(omd,mapping,interludes,subtitle_mapping)
    assert town.count(directory) == 1
    pointers = unpack_from('>1000I',before)
    for slot, pos in enumerate(pointers):
        offset, = unpack_from('>I',directory,slot*4)
        key = f'{pos:04x}'
        if key in omd:
            assert offset >= 4000
            assert directory[offset:directory.index(0,offset)] == encode(omd[key],mapping)
        elif key in interludes:
            assert offset >= 4000
            assert directory[offset:directory.index(0,offset)] == encode_interlude(
                interludes[key], subtitle_mapping
            )
        else:
            assert offset == 0
    assert b'EVIL:OMD/IXZH.DAT\0' in town
    for path in ('BEL.dat','CLL.dat','IOW.dat','MIN.dat','MYT.dat'):
        assert b'EVIL:OMD/IEXE.DAT\0' in (SOURCE/'PRG'/path).read_bytes()
        assert not (FIXTURES/'PRG'/path).exists()
    for offset in (0xc5c,0xd2e):
        allocation,=unpack_from('>I',intro,offset)
        assert len(town) <= allocation
    print(f'{sum(map(len,drafts.values()))} translated records, {len(menu)} fixed choices, '
          f'{len(omd)} town titles and scenes, {len(interludes)} chapter subtitle blocks; '
          f'{expected_slot_count} dialogue and item slots and {len(saved_names)} stock saved names checked.')

if __name__ == '__main__':
    check_all()
