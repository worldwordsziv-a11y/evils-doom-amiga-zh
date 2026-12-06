from pathlib import Path
from struct import unpack_from
import re,json

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'original/EvilsDoom/PRG'
MODULES = ('BEL.dat','CLL.dat','IOW.dat','MIN.dat','MYT.dat')
ANCHOR = b'You found stairway leading down...\0Do you wish to continue (Y/N)?\0'
LARGE_LOOP = rb'\x10\x18\x67\x00..\x61\x00\x00\x06\x52\x8b\x60\xf2\x76\x18\x02\x40\x00\xff\x04\x40\x00\x20'
STATUS_LOOP = rb'\x10\x18\x67\x0a\x47\xd1\x61\x00\x00\x0c\x52\x89\x60\xf2'
STATS_LOOP = rb'\x12\x18\x67\x00..\x04\x41\x00\x20\xda\xc1\x42\x43\x74\x0c'
NOTICE_LOOP = bytes.fromhex('101d67326a08224cd8fc04da60f2264961000006528960e8')
ITEM_CAPTION_LOOP = bytes.fromhex('101967246b1a044000200c000041')
PARTY_NAME_LOOP = bytes.fromhex('224874ff52424a1966fae74a76529642e24bd0432a5645ed')
DETAIL_NAME_LOOP = rb'\x22\x6e..\x24\x6e..\xd4\xfc\x03\x71\x42\x40\x10\x18\x67\x00..\x0c\x40\x00\x60'
DETAIL_ROLE = rb'\xd0\xfc\x00\x14\x22\x6e..\xd2\xfc\x0a\x51\x70\x04\x61\x00..\x30\x3c\x01\x62'
MESSAGE_LOOP = bytes.fromhex('101a671a6b249004721849f100001094d0c2d8c351c9fff8528b41d360e2')
MESSAGE_LOOKUP = rb'\x61\x00..\xe3\x48\x30\x30\x00\x00\x45\xf0\x00\x00\x26\x6e'
FILE_READ_LIMIT = bytes.fromhex('263c00ffffff4eaeffd6')


def locate(module):
    message_offset = module.index(ANCHOR)
    ranges = range((message_offset-0x700)&~1,message_offset,2)
    base, = (candidate for candidate in ranges if unpack_from('>H',module,candidate)[0] == 0x30c
             and unpack_from('>H',module,candidate+0x6d*2)[0] == message_offset-candidate)
    return base


def scan():
    metadata={}
    fragments={}
    for name in MODULES:
        payload=(SOURCE/name).read_bytes()
        base=locate(payload)
        roots = unpack_from('>390H',payload,base)
        limit = sorted(set(roots))
        end_for=dict(zip(limit,limit[1:],strict=False))
        assert roots[0]==0x30c
        assert all(base+i < len(payload) for i in roots)
        large, = (m.start() for m in re.finditer(LARGE_LOOP,payload,re.S))
        status, = (m.start() for m in re.finditer(STATUS_LOOP,payload,re.S))
        stats, = (m.start() for m in re.finditer(STATS_LOOP,payload,re.S))
        notice = payload.index(NOTICE_LOOP)
        assert payload.find(NOTICE_LOOP, notice+1) == -1
        table_refs = {}
        for match in re.finditer(rb'(?:\x41|\x4b)\xfa..',payload,re.S):
            pos = match.start()
            if pos % 2 or pos+2+unpack_from('>h',payload,pos+2)[0] != base:
                continue
            if payload[pos:pos+2] == b'\x41\xfa' and payload[pos+4:pos+6] == b'\x4e\x75':
                table_refs['get_table'] = f'{pos:05x}'
            if payload[pos:pos+2] == b'\x4b\xfa' and payload[pos+4:pos+10] == bytes.fromhex('e34830350000'):
                table_refs['notice_table'] = f'{pos:05x}'
        assert set(table_refs) == {'get_table','notice_table'}, (name,table_refs)
        item_caption = payload.index(ITEM_CAPTION_LOOP)
        assert payload.find(ITEM_CAPTION_LOOP,item_caption+1) == -1
        party_name = payload.index(PARTY_NAME_LOOP)
        assert payload.find(PARTY_NAME_LOOP, party_name+1) == -1
        assert payload[party_name+0x42:party_name+0x48] == bytes.fromhex('4cba00fcfff0')
        detail_name, = (m.start() for m in re.finditer(DETAIL_NAME_LOOP, payload, re.S))
        detail_role, = (m.start() for m in re.finditer(DETAIL_ROLE, payload, re.S))
        assert payload[detail_role+6:detail_role+8] == payload[detail_name+6:detail_name+8]
        message = payload.index(MESSAGE_LOOP)
        assert payload.find(MESSAGE_LOOP, message+1) == -1
        message_lookup, = (m.start() for m in re.finditer(MESSAGE_LOOKUP, payload, re.S))
        file_read_limit = payload.index(FILE_READ_LIMIT)
        town_path = payload.index(b'EVIL:PRG/OUT.DAT\0')
        assert payload.count(FILE_READ_LIMIT) == 1
        assert [roots[i + 1] - roots[i] for i in range(3)] == [10] * 3
        assert payload[base + roots[0]:base + roots[3] + 10] == bytes(40)
        if payload[status+20:status+22] != bytes.fromhex('246e') or payload[status+24:status+28] != bytes.fromhex('04400020'):
            raise ValueError((name,'status renderer begins with unexpected bytes'))
        assert payload[status-10:status-2]==bytes.fromhex('303c0126d0426100')
        save_lookup=status-2+unpack_from('>h',payload,status-2)[0]
        metadata[name]={
            'text_table':f'{base:05x}', 'text_slots':len(roots),
            'large_cell_loop':f'{large:05x}', 'large_glyph':f'{large+14:05x}',
            'status_cell_loop':f'{status:05x}', 'status_glyph':f'{status+20:05x}', 'status_font_a6':payload[status+22:status+24].hex(),
            'save_lookup':f'{save_lookup:05x}',
            'stats_cell_loop':f'{stats:05x}',
            'notice_loop':f'{notice:05x}',
            'item_caption_loop':f'{item_caption:05x}',
            'party_name_loop':f'{party_name:05x}',
            'party_name_buffer':payload[party_name+24:party_name+26].hex(),
            'detail_name_loop':f'{detail_name:05x}',
            'detail_name_font':payload[detail_name+2:detail_name+4].hex(),
            'detail_name_screen':payload[detail_name+6:detail_name+8].hex(),
            'detail_role':f'{detail_role:05x}',
            'message_loop':f'{message:05x}',
            'message_lookup':f'{message_lookup:05x}',
            'file_read_limit':f'{file_read_limit:05x}',
            'town_path':f'{town_path:05x}',
            **table_refs,
        }
        table={}
        for n,offset in enumerate(roots):
            start=base+offset
            max_len=end_for.get(offset,offset+128)-offset
            if max_len<=0: continue
            raw=payload[start:start+max_len].split(b'\0',1)[0]
            if not raw or not re.fullmatch(rb'[\x20-\x7e\xff\xfe]{2,}',raw):
                continue
            body=''.join(chr(v) if v<127 else f'{{{v:02X}}}' for v in raw)
            table[f'{n:03x}']={'position':f'{start:05x}','english':body,'length':len(raw)}
        fragments[name]=table
    ref=fragments['CLL.dat']
    shared={slot:item['english'] for slot,item in ref.items()
        if all(fragments[mod].get(slot,{}).get('english') == item['english'] for mod in MODULES)}
    result={'modules':metadata,'shared':shared,'entries':fragments}
    (ROOT/'dungeon/dungeon-text.en.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    return result

if __name__=='__main__':
    output=scan()
    print('Proven mappings',output['modules'])
    print('Shared printable records:',len(output['shared']))

