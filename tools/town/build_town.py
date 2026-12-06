from pathlib import Path
import json
import os
from struct import pack, pack_into, unpack_from
from subprocess import run
import sys
import re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from extract_tables import TextTable
from bitmap_standard import animation_glyph, glyph, Profile, TOWN
from character_names import PARTY_NAMES, SAVED_PARTY_NAMES
from save_labels import SAVE_LABELS

SOURCE = Path(os.environ.get('EVILSDOOM_ORIG_DIR', str(ROOT / 'original/EvilsDoom')))
WORK = ROOT / 'town'
FIXTURES = WORK / 'patched'
BASE = 0x90800
BOXES = json.loads((ROOT / 'ui_boxes.json').read_text('utf-8-sig'))
TOWN_BOX = BOXES['town_dialogue_native']
VISIBLE_CELL_COUNT = min(73, (TOWN_BOX['window_inner'][2] + 1 - TOWN_BOX['text_origin'][0]) // TOWN_BOX['cell_width'])
LINE_CELLS = VISIBLE_CELL_COUNT & ~1
ASSEMBLER = Path(os.environ.get('VASM_M68K', 'vasmm68k_mot'))
OMD_TITLE_SLOTS = """
1174 1195 11b6 11c7 11df 11ef 1202 1215 1228 1485 14c5 14d9 1500 1513
1a80 1a90 1c3b 1c48 1c57 1c66 1d8c 1d99 1da6 2eff 2fbc 338d 3735 3bd2 3ca4
438e 48dc 5fe5 62bc 637d 6534 6aac 6d96 7113 7125 7147 8cbc 93e8 93f7
a33a a605 a614 a622 a630
""".split()
OMD_SAVE_SLOTS = {f'{pos:04x}' for pos in range(0x6ac2,0x6d82,0x2c)}
INTERLUDE_PROFILE = Profile(12, 13, 16, 11, 12, 0, 13, 10)
INTERLUDE_CONTROLS = re.compile(rb'[#$&/*%\xff]')
ITEM_PANEL = {
    'Weight.........':'重量', ' kg   ':' 千克 ', 'Value ':'价格', 'g.p.':'金币',
    'Hit pts.....':'伤害', 'Protection...':'防护', 'Precision...':'命中',
    'Food/Water...':'食物/水', 'Nonmaterial affect -':'可伤魂体', 'Magic item  -':'魔法物品',
}
HERO_PANEL = {
    'Strength.......':'力量', 'Health.....':'生命值', 'Intelligence...':'智力',
    'Agility........':'敏捷', 'Stamina....':'体力', 'Wisdom.........':'智慧',
    'Dexterity......':'灵巧', 'Mana.......':'法力', 'Age............':'年龄',
}
DAMAGE_LABELS = '击掷射'
PANEL_STRINGS = (*ITEM_PANEL.values(), *HERO_PANEL.values(), '无价是否千焦克', DAMAGE_LABELS)
TOWN_NPC_NAMES = {
    'Herfyd':'赫尔菲德', 'Stilgar':'斯蒂尔加', 'Pentiumus':'彭提穆斯',
    'Glantana':'格兰塔纳', 'Covant':'科万特', 'Timan':'蒂曼', 'Chen Lu':'陈鲁',
    'Meheph':'梅赫普', 'Bortola':'博尔托拉', 'Highness':'殿下',
}
TITLE_NAMES = PARTY_NAMES | SAVED_PARTY_NAMES | TOWN_NPC_NAMES
ROLE_NAMES = {
    'Barbarian':'野蛮人', 'Legionary':'军团士兵', 'Savage':'蛮族人', 'Caveman':'穴居人',
    'Serpent':'蛇人', 'Wizard':'巫师', 'Smith':'铁匠', 'Landlord':'店主',
    'Ranger':'游侠', 'Knight':'骑士', 'Guard':'卫兵', 'Priest':'神父', 'Death':'死神',
    'Old man':'老人', 'Viking':'维京人', 'Mage':'法师', 'Waterman':'水手', 'Rafter':'筏夫',
    'Peasant':'农夫', 'Elf':'精灵', 'Trader':'商人', 'Bartender':'酒馆老板',
    'Wise man':'智者', 'Maiden':'姑娘', 'Witch':'女巫', 'Bard':'吟游诗人',
    'Maid':'女招待', 'Hag':'老妪', 'Amazon':'女战士', 'Druid':'德鲁伊',
    'Ninja':'忍者', 'Sailor':'水手', 'Townlord':'城主', 'Baba':'巴巴',
    'King':'国王', 'Wand':'魔杖', 'Healer':'医师',
}


def encode(text, mapping):
    result = bytearray()
    column = 0
    for token in re.findall(r'\{[0-9A-F]{2}\}|.', text):
        if token == '{FF}':
            column = 0
            result.append(0xff)
        elif token == '{FE}':
            result.append(0xfe)
        elif token == '{A9}':
            result.append(0xa9)
        else:
            value = mapping[token] if token in mapping else token.encode('ascii')
            if column + len(value) > LINE_CELLS:
                result.append(0xff)
                column = 0
            column += len(value)
            result.extend(value)
    return bytes(result)


def controls(text):
    return [value for i,value in enumerate(text) if value == 0xfe
            or value == 0xa9 and not (
                i+1 < len(text) and 0xbf <= text[i+1] < 0xfe
            )]


def expect(data, offset, original, replacement):
    expected = bytes.fromhex(original)
    if data[offset: offset+len(expected)] != expected:
        raise ValueError(f'Unexpected bytes at {offset:05x}')
    if len(replacement) != len(bytes.fromhex(original)):
        raise ValueError(f'Wrong patch size at {offset:05x}')
    data[offset: offset+len(replacement)] = replacement


def patch_panel_templates(data, mapping):
    for start, fields in ((0x9e29,ITEM_PANEL),(0x9f96,HERO_PANEL)):
        before = bytes(data[start:start+365])
        for english,chinese in fields.items():
            field=english.encode('ascii')
            assert before.count(field)==1, english
            translated=encode(chinese,mapping)
            assert len(translated)<=len(field), english
            expect(data,start+before.index(field),field.hex(),translated.ljust(len(field),b' '))
        after = data[start:start+365]
        assert [i for i,value in enumerate(after) if value==0xa9]==[i for i,value in enumerate(before) if value==0xa9]

    # The largest food/water combination needs 14 cells, ending within its row.
    expect(data,0x9e29+3*73+58,'2020a9',b'\xa9  ')

    original=b''.join(pack('>HH',0x12fc,c) for c in b'- Priceless')
    translated=encode('- 无价',mapping).ljust(len(b'- Priceless'),b' ')
    expect(data,0x5008,original.hex(),b''.join(pack('>HH',0x12fc,c) for c in translated))
    panel_values = (
        (0x5058,'HT-','击 '), (0x508a,'FL-','掷 '), (0x50bc,'SH-','射 '),
        (0x513e,'kJ / ','千焦/'), (0x5164,'dkg','克'),
    )
    for offset, english, chinese in panel_values:
        original=b''.join(pack('>HH',0x12fc,c) for c in english.encode('ascii'))
        translated=b''.join(pack('>HH',0x12fc,c) for c in encode(chinese,mapping))
        expect(data,offset,original.hex(),translated+b'\x4e\x71'*((len(original)-len(translated))//2))
    for position, text in ((0x5174,'否'),(0x519a,'否'),(0x5186,'是'),(0x51c4,'是')):
        encoded=encode(text,mapping)
        if text=='否':
            original='12bc004e137c006f0001'
            replacement=pack('>5H',0x12bc,encoded[0],0x137c,encoded[1],1)
        else:
            original='12bc0059137c00650001137c00730002'
            replacement=pack('>8H',0x12bc,encoded[0],0x137c,encoded[1],1,0x137c,0x20,2)
        expect(data,position,original,replacement)


def town_item_names():
    source=(SOURCE/'PRG/OUT.DAT').read_bytes()[0x136ba:]
    indexed=unpack_from('>256H',source)
    english=json.loads((ROOT/'dungeon/dungeon-text.en.json').read_text(encoding='utf8'))['shared']
    chinese=json.loads((ROOT/'dungeon/dungeon-common.zh.json').read_text(encoding='utf-8-sig'))
    translations={english[key].casefold():chinese[key] for key in english if int(key,16)<256}
    return [translations[text.casefold()] if text else '' for offset in indexed
            for text in [source[offset:source.index(0,offset)].decode('ascii')]]


def item_name_table(names, mapping):
    directory=bytearray()
    values=bytearray()
    offsets={}
    for name in names:
        if name not in offsets:
            offsets[name]=512+len(values)
            values.extend(encode(name,mapping)+b'\0')
        directory.extend(pack('>H',offsets[name]))
    assert len(directory)==512 and len(directory)+len(values)<0x8000
    return directory+values


def town_characters(translations, menu, omd, items):
    lines = [line for rows in translations.values() for line in rows.values()]
    lines.extend(zh for _,zh in menu.values())
    lines.extend(omd.values())
    lines.extend(TITLE_NAMES.values())
    lines.extend(ROLE_NAMES.values())
    lines.extend(SAVE_LABELS.values())
    lines.extend(PANEL_STRINGS)
    lines.extend(items)
    return sorted({c for line in lines for c in line if ord(c)>127})


def jump(target, origin):
    return pack('>Hi',0x60ff,target-origin-2)


def patch_fixed_menu(menu, mapping):
    original = (SOURCE/'OMD/TXT.DAT').read_bytes()
    pointer_end, = unpack_from('>I', original)
    assert pointer_end == 0xfa0
    pointers = set(unpack_from(f'>{pointer_end//4}I', original))
    data = bytearray(original)
    for key, (english, chinese) in menu.items():
        pos = int(key, 16)
        current = english.encode('ascii') + b'\0'
        assert pos in pointers, key
        assert original[pos:pos+len(current)] == current, key
        assert not any(pos < p < pos+len(current) for p in pointers), key
        encoded = encode(chinese, mapping)
        if key == '113c':
            assert len(encoded) == 14 and encoded.endswith(b' '), 'topic prefix is copied as 14 bytes'
        if key in {'5567', '5582'}:
            assert encoded.startswith(b'...') and encoded.endswith(b'?'), 'topic delimiters used by dialogue script'
        replacement = encoded + b'\0'
        if len(replacement) > len(current):
            raise ValueError(f'{key}: menu option exceeds its original storage')
        data[pos:pos+len(current)] = replacement.ljust(len(current), b'\0')
    assert len(original) == len(data) and original[:pointer_end] == data[:pointer_end]
    return data


def read_omd_draft(filename):
    return dict(line.split('|', 1) for line in (WORK/filename).read_text('utf-8-sig').splitlines())


def fixed_menu_translations():
    menu = json.loads((WORK/'menu.zh.json').read_text('utf-8-sig'))
    # These are writable stock save-name slots, 44 bytes apart.
    menu.update({key: ('-(-EMPTY-)', '-(空档)') for key in OMD_SAVE_SLOTS})
    menu['6d82'] = ('-(-START NEW TALE-)', '-(新故事)')
    return menu


def omd_translations():
    ui = read_omd_draft('omd-ui-story.zh.txt')
    scenes = read_omd_draft('scenes-ending.zh.txt')
    return {**scenes, **{key: text.replace('\u3000','  ') for key,text in ui.items()
                        if key not in OMD_SAVE_SLOTS and key != '6d82'}}


def interlude_translations():
    return read_omd_draft('interludes.zh.txt')


def interlude_mapping(translations):
    alphabet = sorted({c for line in translations.values() for c in line if ord(c)>127})
    assert len(alphabet) <= 63*63
    return {c: bytes((0x80+i//63, 0xbf+i%63)) for i,c in enumerate(alphabet)}


def encode_interlude(text, mapping):
    encoded = bytearray()
    width = 0
    for token in re.findall(r'\{FF\}|.', text):
        if token == '{FF}':
            assert width <= 384, (text,width)
            encoded.append(0xff)
            width = 0
        elif token in mapping:
            encoded.extend(mapping[token])
            width += INTERLUDE_PROFILE.width
        elif token.encode('ascii') in b'#$&/*% ':
            encoded.extend(token.encode('ascii'))
            width += 6 * (token == ' ')
        else:
            raise ValueError(f'Unexpected chapter subtitle character {token!r}')
    assert width <= 384, (text,width)
    return bytes(encoded)


def encode_omd(translations, mapping, interludes, subtitle_mapping):
    original = (SOURCE/'OMD/TXT.DAT').read_bytes()
    pointers = unpack_from('>1000I', original)
    directory = bytearray(len(pointers)*4)
    offsets = {}
    assert not translations.keys() & interludes.keys()
    for key, translation in (translations | interludes).items():
        pos = int(key, 16)
        assert pos in pointers, key
        current = original[pos:original.index(0, pos)]
        if key in interludes:
            encoded = encode_interlude(translation, subtitle_mapping)
            assert INTERLUDE_CONTROLS.findall(current) == INTERLUDE_CONTROLS.findall(encoded), key
        else:
            encoded = encode(translation, mapping)
            assert controls(current) == controls(encoded), key
            assert encoded.count(0xff) >= current.count(0xff), key
        if key in OMD_TITLE_SLOTS:
            assert len(encoded) <= 32 and b'\xff' not in encoded, key
        offsets[pos] = len(directory)
        directory.extend(encoded + b'\0')
    for slot, pos in enumerate(pointers):
        pack_into('>I', directory, slot*4, offsets.get(pos, 0))
    return directory


def main():
    translations = json.loads((ROOT/'interactive-sample.zh.json').read_text('utf-8-sig'))
    menu = fixed_menu_translations()
    omd = omd_translations()
    interludes = interlude_translations()
    subtitle_mapping = interlude_mapping(interludes)
    items=town_item_names()
    characters = town_characters(translations,menu,omd,items)
    if len(characters) > 63*63:
        raise ValueError('Town font exceeds available character codes')
    mapping = {c:bytes((0x80+i//63,0xbf+i%63)) for i,c in enumerate(characters)}
    (WORK/'glyphs.bin').write_bytes(b''.join(glyph(c,TOWN).tobytes() for c in characters))
    (WORK/'town_text.bin').write_bytes(encode_omd(omd,mapping,interludes,subtitle_mapping))
    (WORK/'interlude_glyphs.bin').write_bytes(
        b''.join(glyph(c,INTERLUDE_PROFILE).tobytes() for c in subtitle_mapping)
    )
    (WORK/'chapter_glyphs.bin').write_bytes(
        b''.join(animation_glyph(c).tobytes() for c in subtitle_mapping)
    )
    (WORK/'chapter_expand.bin').write_bytes(b''.join(
        bytes.fromhex(''.join('03cf'[value >> shift & 3] for shift in (6,4,2,0)))
        for value in range(256)
    ))
    (WORK/'town_title_names.bin').write_bytes(b''.join(
        name.encode('ascii') + b'\0' + encode(localized,mapping) + b'\0'
        for name, localized in (TITLE_NAMES | ROLE_NAMES | SAVE_LABELS).items()
    ) + b'\0')
    (WORK/'town_item_names.bin').write_bytes(item_name_table(items,mapping))
    run([str(ASSEMBLER),'-Fbin','-quiet','-m68020',f'-DGLYPH_COUNT={len(characters)}',
         f'-DINTERLUDE_GLYPHS={len(subtitle_mapping)}',
         f'-DINTERLUDE_WIDTH={INTERLUDE_PROFILE.width}',
         '-o','town_font.bin','-L','town_font.lst','town_font.s'],cwd=WORK,check=True)
    extension = (WORK/'town_font.bin').read_bytes()
    listing = (WORK/'town_font.lst').read_text(errors='replace')
    labels = {name:int(addr,16) for name,addr in re.findall(r'(?m)^(draw_pair|refresh_pair|town_control|town_text|draw_title|refresh_title|town_title_name|town_roster_name|town_character_title|town_party_balance_name|town_party_menu_name|town_item_name|town_hero_panel_name|town_water_grams|town_row_label|interlude_draw|interlude_measure|interlude_leave|chapter_begin|chapter_portrait)\s+EXPR\(\d+=0x([0-9A-Fa-f]+)\)', listing)}
    print('Labels', labels)
    if not labels:
        raise ValueError('Parse assembler label list before writing modified modules')
    data = bytearray((SOURCE/'PRG/OUT.DAT').read_bytes())
    expect(data,0x7484,'1018b019670a',jump(labels['refresh_pair'],0x7484))
    expect(data,0x74ac,'7618024000ff',jump(labels['draw_pair'],0x74ac))
    expect(data,0x74e4,'1018b019670a',jump(labels['refresh_title'],0x74e4))
    expect(data,0x7500,'7618024000ff',jump(labels['draw_title'],0x7500))
    expect(data,0x71b6,'4a116a04528960f8',jump(labels['town_control'],0x71b6)+b'\x4e\x71')
    expect(data,0x69d4,'2f00028000000fff',jump(labels['town_text'],0x69d4)+b'\x4e\x71')
    expect(data,0x2028,'2f0843ee1895',jump(labels['town_title_name'],0x2028))
    expect(data,0x56c8,'302e19085240',jump(labels['town_roster_name'],0x56c8))
    expect(data,0x7960,'43ee18952449',jump(labels['town_character_title'],0x7960))
    expect(data,0x575a,'28482a4c7000',jump(labels['town_party_balance_name'],0x575a))
    expect(data,0x57b4,'302e19085240',jump(labels['town_party_menu_name'],0x57b4))
    expect(data,0x69ea,'e348206e021e',jump(labels['town_item_name'],0x69ea))
    expect(data,0x4f38,'610000323028009e',jump(labels['town_hero_panel_name'],0x4f38)+b'\x4e\x71')
    expect(data,0x5154,'102a000c610017386100181a6100009c',jump(labels['town_water_grams'],0x5154)+b'\x4e\x71'*5)
    expect(data,0x70e4,'3a00224841ee060c',jump(labels['town_row_label'],0x70e4)+b'\x4e\x71')
    currency = encode('金币',mapping)
    for pos, opcode in ((0x5798,'10fc'),(0x6642,'12fc'),(0x66c6,'12fc')):
        replacement = b''.join(bytes.fromhex(opcode) + pack('>H',char) for char in currency)
        expect(data,pos,''.join(f'{opcode}{char:04x}' for char in b'g.p.'),replacement)
    patch_panel_templates(data,mapping)
    expect(data,0x8eaa,'044000206100015c',jump(labels['interlude_draw'],0x8eaa)+b'\x4e\x71')
    expect(data,0x8f70,'0c4000206b180c40005b',jump(labels['interlude_measure'],0x8f70)+b'\x4e\x71'*2)
    expect(data,0x2346,'51ee003a3d7cffff0034',jump(labels['interlude_leave'],0x2346)+b'\x4e\x71'*2)
    expect(data,0x2332,'7032610002dc6100003c',jump(labels['chapter_begin'],0x2332)+b'\x4e\x71'*2)
    expect(data,0x7fb6,'6100114261000b7e',jump(labels['chapter_portrait'],0x7fb6)+b'\x4e\x71')
    item_path = b'EVIL:OMD/IEXE.DAT\0'
    assert data.count(item_path) == 1
    item_path_offset = data.index(item_path)
    data[item_path_offset:item_path_offset + len(item_path)] = b'EVIL:OMD/IXZH.DAT\0'
    out = data.ljust(BASE,b'\0') + extension
    new_size = (len(out)+0x3ff)&~0x3ff
    intro = bytearray((ROOT/'intro-patched.dat').read_bytes())
    for pos in (0xc5c,0xd2e):
        expect(intro,pos,'00090800',pack('>I',new_size))
    for pos in (0xc42,0xd1c):
        expect(intro,pos,'000b0800',pack('>I',0xb0800+0x6c000))
    files = {'PRG/OUT.DAT':out,'PRG/INT.DAT':intro,'OMD/TXT.DAT':patch_fixed_menu(menu,mapping)}
    for name, rows in translations.items():
        table=TextTable.read((SOURCE/name).read_bytes())
        assert table.repack_original()==table.source
        changes={int(offset,16):encode(text,mapping) for offset,text in rows.items()}
        assert changes.keys() <= table.records.keys()
        for offset, new in changes.items():
            old = table.records[offset]
            assert controls(old) == controls(new), (name, offset)
            assert old.count(0xff) <= new.count(0xff), (name, offset)
        output_name = 'OMD/IXZH.DAT' if name == 'OMD/IEXE.DAT' else name
        files[output_name] = table.repack(changes)
    for name, contents in files.items():
        dest=FIXTURES/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(contents)
    coverage = {key: len(rows) for key, rows in translations.items()}
    print(f'{len(characters)} glyphs, {len(out)} bytes, allocation {new_size}')
    print(coverage, f"and {len(menu)} fixed-position menu options, {len(omd)} town titles and scenes")
    print(f'{len(interludes)} chapter subtitle blocks, {len(subtitle_mapping)} subtitle glyphs')


if __name__=='__main__':
    main()



