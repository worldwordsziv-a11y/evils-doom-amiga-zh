from pathlib import Path
from struct import pack, pack_into, unpack_from
import json
import re
from build_render_probe import compile_routines, make_atlas
from bitmap_standard import Profile, glyph
from character_names import PARTY_NAMES as STOCK_PARTY_NAMES, SAVED_PARTY_NAMES
from extract_dungeon import SOURCE, scan
from extract_tables import TextTable
from save_labels import DUNGEON_SAVE_LABELS
from town.build_town import DAMAGE_LABELS, controls as item_controls, encode as encode_item


WORK = Path(__file__).resolve().parent
GAME_COPY_SIZE = 0x1D4C0
TOWN_PROGRAM_SIZE = (SOURCE/'OUT.DAT').stat().st_size
ROUTINE_SLOT_SIZE = 0x400
# These entries feed the message queue directly in the game. Other table
# entries can also be read by inventory, input, and fixed-width screens.
LOG_SLOTS = """
069 06d 06e 06f 072 073 077 07c 088 09a 0c0 0c7 0c8 0c9 0ca 0cc 0cd 0cf
0fd 100 101 102 104 105 106 107 109 10a 10b 10c 119 136 137 13b 13c
142 143 144 145 146 147 148 149 14a 14b 14c 14d 150 151 152 153 154 155 156
159 15a 15b 15c 15d 15e 15f 160 161 170 171 172 173 174 175 176 177 178 179 17a 17b 17c
17e 17f 180 181 182 183 184
""".split()
COORDINATE_SLOTS = {f'{slot:03x}' for slot in range(0x162,0x16f)}
ITEM_FIELDS = {
    'WEIGHT.....':'重量……',
    ' KG        VALUE ':' 千克      价格',
    ' G.P.      ':' 金币',
    'HIT PTS....':'伤害……',
    'PROTECTION..':'防护……',
    'PRECISION..':'命中……',
    'FOOD/WATER..':'食物/水…',
    'NONMATERIAL AFFECT - ':'可伤魂体 - ',
    'MAGIC ITEM - ':'魔法物品 - ',
}
NAMEPLATE_FONT = Profile(16, 18, 42, 15, 16, 1, 16, 16, ink_threshold=112)
PARTY_NAMES = STOCK_PARTY_NAMES | SAVED_PARTY_NAMES
DETAIL_ROLES = {
    'AMAZON PRIESTESS':'亚马逊女祭司', 'ARCHMAGE OF OLUYA':'奥卢娅大法师',
    'ARNELIAN MERCENARY':'阿内利亚佣兵', 'ARTHURIAN DRUID':'亚瑟德鲁伊',
    'ARTHURIAN MAGE':'亚瑟法师', 'BARBARIAN':'野蛮人',
    'CIMMERIAN WARRIOR':'辛梅里亚战士', 'FULL VOID PROGRAMER':'全虚空程序员',
    'KNIGHT OF NOYA':'诺亚骑士', 'LEGIONARY OF ROME':'罗马军团士兵',
    'LIEUTHENIAN BARD':'柳塞尼亚吟游诗人', 'NOYAN MAGE':'诺亚法师',
    'PIRATE OF MYTRA':'迈特拉海盗', 'POSTOYNA WARRIOR':'波斯托伊纳战士',
    'SILMARILIAN ARCHER':'希尔玛里斯弓箭手', 'SILMARILIAN HEALER':'希尔玛里斯医师',
    'SILMARILIAN RANGER':'希尔玛里斯游侠', 'THE GREAT WATERLORD':'水域大领主',
    'THE SAVAGE':'蛮族人', 'WARRIOR OF SHOGUYYO':'将幽流战士',
    'WARRIOR OF SOGHUYYO':'将幽流战士', 'ZAGORSKY PEASANT':'扎戈尔斯基农夫',
}


def build_nameplates():
    table = bytearray()
    for name, translation in PARTY_NAMES.items():
        original = name.encode('ascii')
        assert len(original) < 10 and 0 < len(translation) <= 5
        glyphs = [glyph(char, NAMEPLATE_FONT).tobytes() for char in translation]
        width = NAMEPLATE_FONT.width * len(glyphs)
        table.extend(original.ljust(10,b'\0') + pack('>H',width))
        for row in range(NAMEPLATE_FONT.height):
            table.extend(b''.join(mask[row*2:row*2+2] for mask in glyphs).ljust(10,b'\0'))
    return table + b'\0\0'


def log_glyphs(messages):
    return sorted({char for key in LOG_SLOTS for char in messages[key] if ord(char) >= 128})


def local_translations():
    modules = {}
    for line in (WORK/'dungeon-local.zh.txt').read_text('utf-8-sig').splitlines():
        if line.startswith('[') and line.endswith(']'):
            name = line[1:-1]
            assert name not in modules
            modules[name] = {}
        else:
            key, text = line.split('|',1)
            assert key not in modules[name]
            modules[name][key] = text
    return modules


def item_translations():
    path = WORK.parent/'interactive-sample.zh.json'
    return json.loads(path.read_text('utf-8-sig'))['OMD/IEXE.DAT']


def text_glyphs(common, local, items=None):
    return sorted({char for rows in (common,*local.values(),items or {}) for text in rows.values()
                   for char in text if ord(char) >= 128}
                  | {c for text in (*ITEM_FIELDS.values(),*DETAIL_ROLES.values(),*DUNGEON_SAVE_LABELS.values(),
                                    *PARTY_NAMES.values(),'是否无价',DAMAGE_LABELS)
                     for c in text if ord(c)>=128})


def encode(text, mapping):
    return b''.join(
        bytes.fromhex(token[1:-1]) if token in ('{FE}','{FF}')
        else mapping[token] if token in mapping else token.encode('ascii')
        for token in re.findall(r'\{[A-F0-9]{2}\}|.',text)
    )


def build_detail_roles(chars):
    return build_localized_labels(DETAIL_ROLES,chars)


def build_localized_labels(entries, chars):
    mapping = {c:bytes((0x80+i//63,0xbf+i%63)) for i,c in enumerate(chars)}
    table = bytearray()
    for title, translated in entries.items():
        original = title.encode('ascii')
        encoded = encode(translated,mapping)
        assert len(original) <= 20 and len(encoded) <= 20, title
        table.extend(original.ljust(24,b'\0') + encoded.ljust(24,b'\0'))
    return table + b'\0\0'


def build_item_table(items, chars):
    table = TextTable.read((SOURCE.parent/'OMD/IEXE.DAT').read_bytes())
    mapping = {c:bytes((0x80+i//63,0xbf+i%63)) for i,c in enumerate(chars)}
    records = {int(key,16):encode_item(text,mapping) for key,text in items.items()}
    assert records.keys() <= table.records.keys()
    for pos,encoded in records.items():
        assert item_controls(table.records[pos]) == item_controls(encoded), pos
        assert max(map(len,encoded.split(b'\xff'))) <= 75, pos
    output = table.repack(records)
    assert len(output) <= len(table.source)
    return output


def patch_item_fields(image, metadata, mapping):
    painter = int(metadata['item_caption_loop'],16)
    begin = image.index(b'WEIGHT.....')
    end = begin+189
    for original, text in ITEM_FIELDS.items():
        encoded = encode(text,mapping)
        pos = image.index(original.encode('ascii'),begin,end)
        assert len(encoded) <= len(original), original
        image[pos:pos+len(original)] = encoded.ljust(len(original),b' ')

    # Use the separator and Latin prefix cells together for each Chinese label.
    for prefix,label in zip((' H0','/F0','/S0'),DAMAGE_LABELS,strict=True):
        signature = b''.join(pack('>HH',0x12fc,ord(char)) for char in prefix)
        pos = image.index(signature,painter-0x230,painter)
        replacement = encode(label,mapping) + b'0'
        image[pos:pos+len(signature)] = b''.join(pack('>HH',0x12fc,byte) for byte in replacement)

    # Leave the fixed-width numeric and conditional slots in their stock locations.
    for signature,indices,text in (
        ('12bc004e137c004f0001',(3,7),'否'),
        ('12bc0059137c00450001137c00530002',(3,7,13),'是 '),
        (''.join(f'12fc00{ord(c):02x}' for c in '- PRICELESS'),tuple(range(3,44,4)),'- 无价'),
    ):
        marks=list(re.finditer(re.escape(bytes.fromhex(signature)),image[painter-0x230:painter]))
        assert len(marks)==(1 if len(indices)>3 else 2), (signature,marks)
        encoded=encode(text,mapping).ljust(len(indices),b' ')
        for marker in marks:
            offset=painter-0x230+marker.start()
            for index,byte in zip(indices,encoded,strict=True):
                image[offset+index]=byte


def resident_table(name, metadata, rows, chars):
    source = (SOURCE/name).read_bytes()
    table = int(metadata['text_table'],16)
    roots = unpack_from('>390H',source,table)
    end = source.index(0,table+max(roots))+1
    image = bytearray(source[table:end])
    mapping = {c:bytes((0x80+i//63,0xbf+i%63)) for i,c in enumerate(chars)}
    locations = {}
    for key, text in rows.items():
        index = int(key,16)
        pos = roots[index]
        start = pos+2 if key in COORDINATE_SLOTS else pos
        old = image[start:image.index(0,start)]
        encoded = encode(text,mapping)
        controls = lambda value: bytes(byte for byte in value if byte in (0xfe,0xff))
        assert controls(encoded) == controls(old), key
        assert max(map(len,encoded.split(b'\xff'))) <= 75, key
        coordinates = bytes(image[pos:start])
        if key == '162':
            # Four Chinese cells must end before the number at column 18.
            assert coordinates == b'\x0f\x0c' and len(encoded)==4
            coordinates = b'\x0e\x0c'
        record = coordinates+encoded+b'\0'
        if record not in locations:
            locations[record] = len(image)
            image.extend(record)
        offset = locations[record]
        assert 0 < offset <= 0x7fff, (key,offset)
        pack_into('>H',image,2*index,offset)
    return image + bytes(len(image)%2)


def branch(image, offset, target, removed):
    image[offset:offset+removed] = pack('>Hi', 0x60ff, target-offset-2) + b'\x4e\x71' * ((removed-6)//2)


def build(name, metadata, messages, shared, chars, origin, atlas, text_table=None,
          nameplates=None, roles=None, save_labels=None, log_names=None, town_read_size=None):
    image = bytearray((SOURCE/name).read_bytes())
    table = int(metadata['text_table'], 16)
    roots = unpack_from('>390H', image, table)
    by_char = {c: bytes((0x80 + i//63, 0xbf + i%63)) for i,c in enumerate(chars)}
    for key in LOG_SLOTS:
        entry = int(key, 16)
        source = table + roots[entry]
        expected = shared[key].replace('{FF}', '\xff').replace('{FE}', '\xfe').encode('latin1') + b'\0'
        assert image[source:source+len(expected)] == expected, (name, key)
        assert roots.count(roots[entry]) == 1, (name, key)
        encoded = encode(messages[key],by_char)
        replacement = encoded + b'\0'
        assert len(replacement) <= len(expected), (name, key)
        image[source:source+len(expected)] = replacement.ljust(len(expected), b'\0')
    routines, labels = compile_routines(
        metadata, chars, origin, atlas, text_table, nameplates, roles, save_labels, log_names,
        town_read_size
    )
    assert len(image) <= GAME_COPY_SIZE and len(routines) <= ROUTINE_SLOT_SIZE
    branch(image, int(metadata['large_glyph'], 16), labels['large_glyph'], 6)
    branch(image, int(metadata['status_glyph'], 16), labels['status_glyph'], 8)
    branch(image, int(metadata['message_loop'], 16)+4, labels['message_glyph'], 6)
    branch(image, int(metadata['notice_loop'], 16), labels['notice_next'], 6)
    branch(image, int(metadata['stats_cell_loop'], 16)+6, labels['stats_glyph'], 6)
    if text_table is not None:
        branch(image,int(metadata['get_table'],16),labels['resident_get_table'],6)
        branch(image,int(metadata['notice_table'],16),labels['resident_notice_table'],6)
        branch(image,int(metadata['item_caption_loop'],16),labels['item_caption_next'],6)
        patch_item_fields(image,metadata,by_char)
    if nameplates is not None:
        branch(image,int(metadata['party_name_loop'],16),labels['party_name_draw'],6)
        branch(image,int(metadata['detail_name_loop'],16),labels['detail_name_draw'],8)
    if roles is not None:
        role=int(metadata['detail_role'],16)
        branch(image,role,labels['detail_role_lookup'],8)
        # Use the panel's name grey for the header and its brighter green for normal stats.
        for offset, old, new in ((0xc,4,1),(0x18,4,1),(0x3c,4,1),(0xfc,12,11),(0x22c,12,11)):
            assert image[role+offset:role+offset+2]==bytes((0x70,old))
            image[role+offset+1]=new
    if save_labels is not None:
        branch(image,int(metadata['status_cell_loop'],16)-10,labels['save_label_lookup'],6)
    if log_names is not None:
        branch(image,int(metadata['message_lookup'],16),labels['message_name_lookup'],14)
    if town_read_size is not None:
        branch(image,int(metadata['file_read_limit'],16),labels['return_to_town_read_size'],6)
    return image, routines


def build_modules(extracted, messages, chars, start, local):
    boxes = json.loads((WORK.parent/'ui_boxes.json').read_text(encoding='utf8'))
    log = boxes['dungeon_log_native']
    max_cells = (log['window_inner'][2] - log['window_inner'][0] + 1) // log['cell_width']
    for key in LOG_SLOTS:
        cells = sum(1+(ord(char) >= 128) for char in messages[key])
        assert cells <= max_cells, (key, cells, max_cells)
    modules = {}
    atlas = start + ROUTINE_SLOT_SIZE * len(extracted['modules'])
    font_data = make_atlas(chars)
    nameplates = build_nameplates()
    nameplates_base = atlas + len(font_data)
    roles = build_detail_roles(chars)
    roles_base = nameplates_base + len(nameplates)
    save_labels = build_localized_labels(DUNGEON_SAVE_LABELS,chars)
    save_labels_base = roles_base + len(roles)
    log_names = build_localized_labels(PARTY_NAMES,chars)
    log_names_base = save_labels_base + len(save_labels)
    text_base = log_names_base + len(log_names)
    tables = bytearray()
    payload = bytearray()
    for slot, (name, metadata) in enumerate(extracted['modules'].items()):
        origin = start + slot*ROUTINE_SLOT_SIZE
        entries = extracted['entries'][name]
        assert set(entries)-set(extracted['shared']) == local[name].keys()
        assert set(messages) == set(extracted['shared']) | COORDINATE_SLOTS
        rows = messages | local[name]
        image, routines = build(
            name,metadata,messages,extracted['shared'],chars,origin,atlas,text_base+len(tables),nameplates_base,
            roles_base,save_labels_base,log_names_base,TOWN_PROGRAM_SIZE
        )
        tables.extend(resident_table(name,metadata,rows,chars))
        modules[name] = image
        payload.extend(routines.ljust(ROUTINE_SLOT_SIZE, b'\0'))
    payload.extend(font_data)
    payload.extend(nameplates)
    payload.extend(roles)
    payload.extend(save_labels)
    payload.extend(log_names)
    payload.extend(tables)
    return modules, payload


def main():
    extracted = scan()
    messages = json.loads((WORK/'dungeon-common.zh.json').read_text(encoding='utf-8-sig'))
    local = local_translations()
    items = item_translations()
    chars = text_glyphs(messages,local,items)
    town = (SOURCE/'OUT.DAT').read_bytes()
    assert town[0x31de:0x31f2] == bytes.fromhex('206e01f63006610052da206e02163007610052d0')
    assert town[0x32ce:0x32e4] == bytes.fromhex('303c752f266e021a2e6e000c4ed322d851c8fffc4ed2')
    assert ((unpack_from('>H', town, 0x32d0)[0]+1)*4) == GAME_COPY_SIZE
    assert unpack_from('>I',town,0xdee8+0x216)[0] + GAME_COPY_SIZE <= 0x90800
    output = WORK/'patched'
    output.mkdir(exist_ok=True)
    town_output = WORK.parent/'town/patched/PRG'
    town = (town_output/'OUT.DAT').read_bytes()
    intro = bytearray((town_output/'INT.DAT').read_bytes())
    start = (len(town)+0x3ff)&~0x3ff
    modules, payload = build_modules(extracted, messages, chars, start, local)
    combined = town.ljust(start, b'\0') + payload
    size = (len(combined)+0x3ff)&~0x3ff
    for offset in (0xc5c,0xd2e):
        assert unpack_from('>I',intro,offset)[0] == start
        pack_into('>I',intro,offset,size)
    (output/'OUT.DAT').write_bytes(combined)
    (output/'INT.DAT').write_bytes(intro)
    (output/'IEXE.DAT').write_bytes(build_item_table(items,chars))
    for name,data in modules.items():
        (output/name).write_bytes(data)
        print(f'{name}: {len(data)} / {GAME_COPY_SIZE} bytes')
    print(f'Shared extension: {len(payload)} bytes, resident allocation {size:#x}')
    print(f'{len(messages)} common and {sum(map(len,local.values()))} module-specific text slots')
    print(f'{len(items)} dungeon item descriptions')


if __name__ == '__main__':
    main()
