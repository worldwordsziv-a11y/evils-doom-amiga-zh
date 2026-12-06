import json
import struct
from verify_render_probe import (
    Uc, UC_ARCH_M68K, UC_MODE_BIG_ENDIAN, UC_CPU_M68K_M68020,
    BASE, OUTPUT, ASCII_FONT, STACK, RETURN, PROBE_ORIGIN, WORK, SOURCE,
    glyph,TOWN,STATUS,make_atlas,
)
from unicorn.m68k_const import (
    UC_M68K_REG_A0, UC_M68K_REG_A1, UC_M68K_REG_A2, UC_M68K_REG_A3,
    UC_M68K_REG_A4, UC_M68K_REG_A5, UC_M68K_REG_A6, UC_M68K_REG_A7, UC_M68K_REG_D0,
    UC_M68K_REG_D1, UC_M68K_REG_D2, UC_M68K_REG_D3, UC_M68K_REG_PC,
)
from build_dungeon import (
    COORDINATE_SLOTS,ROUTINE_SLOT_SIZE,build,encode,item_translations,local_translations,
    resident_table,text_glyphs,build_nameplates,PARTY_NAMES,NAMEPLATE_FONT,
    DETAIL_ROLES,build_detail_roles,build_localized_labels,TOWN_PROGRAM_SIZE,
)
from character_names import PARTY_NAMES as STOCK_PARTY_NAMES
from save_labels import DUNGEON_SAVE_LABELS

data=json.loads((WORK/'dungeon-text.en.json').read_text(encoding='utf-8'))
ENGINE=BASE+0x6d000
common=json.loads((WORK/'dungeon-common.zh.json').read_text(encoding='utf-8-sig'))
local=local_translations()
chars=text_glyphs(common,local,item_translations())
mapping={c:bytes((0x80+i//63,0xbf+i%63)) for i,c in enumerate(chars)}
nameplates=build_nameplates()
NAMEPLATES_ORIGIN=0x59000
ROLES_ORIGIN=NAMEPLATES_ORIGIN+len(nameplates)
roles=build_detail_roles(chars)
SAVE_LABELS_ORIGIN=ROLES_ORIGIN+len(roles)
save_labels=build_localized_labels(DUNGEON_SAVE_LABELS,chars)
LOG_NAMES_ORIGIN=SAVE_LABELS_ORIGIN+len(save_labels)
log_names=build_localized_labels(PARTY_NAMES,chars)
for save in SOURCE.parent.glob('RealSave/SAVE/*/CHAR'):
    original=save.read_bytes()
    for start in range(0,len(original)-213,214):
        hero=original[start:start+10].split(b'\0')[0]
        role=original[start+20:start+46].split(b'\0')[0]
        if hero and role and all(32<=byte<=126 for byte in hero+role):
            assert role.decode('ascii') in DETAIL_ROLES,(save,role)

for name,meta in data['modules'].items():
    table=int(meta['text_table'],16)
    atlas=PROBE_ORIGIN+ROUTINE_SLOT_SIZE
    table_origin=0x45000
    rows=common | local[name]
    image,routines=build(name,meta,common,data['shared'],chars,PROBE_ORIGIN,atlas,table_origin,
                         NAMEPLATES_ORIGIN,ROLES_ORIGIN,SAVE_LABELS_ORIGIN,LOG_NAMES_ORIGIN,
                         TOWN_PROGRAM_SIZE)
    table_data=resident_table(name,meta,rows,chars)
    stock=(SOURCE/name).read_bytes()
    start=stock.index(b'Vantan\0\0\0\0Torvak')
    names={stock[p:p+10].split(b'\0',1)[0].decode('ascii') for p in range(start,start+len(STOCK_PARTY_NAMES)*10,10)}
    assert names==STOCK_PARTY_NAMES.keys()

    def location(im,key):
        return table+struct.unpack_from('>H',im,table+2*int(key,16))[0]

    def relocated(key):
        return struct.unpack_from('>H',table_data,2*int(key,16))[0]

    for key,text in rows.items():
        pos=relocated(key)
        if key in COORDINATE_SLOTS:
            original=location(stock,key)
            expected=stock[original:original+2]
            if key=='162':
                expected=bytes((expected[0]-1,expected[1]))
                assert expected[0]+len(encode(text,mapping))==18,(name,'age crosses the number field')
            assert table_data[pos:pos+2]==expected,(name,key,'coordinates')
            pos+=2
        end=table_data.index(0,pos)
        assert table_data[pos:end]==encode(text,mapping),(name,key)

    uc=Uc(UC_ARCH_M68K,UC_MODE_BIG_ENDIAN)
    uc.ctl_set_cpu_model(UC_CPU_M68K_M68020)
    uc.mem_map(BASE,0x80000)
    uc.mem_write(BASE,bytes(image))
    uc.mem_write(BASE+PROBE_ORIGIN,routines)
    uc.mem_write(BASE+atlas,make_atlas(chars))
    uc.mem_write(BASE+table_origin,bytes(table_data))
    uc.mem_write(BASE+NAMEPLATES_ORIGIN,bytes(nameplates))
    uc.mem_write(BASE+ROLES_ORIGIN,bytes(roles))
    uc.mem_write(BASE+SAVE_LABELS_ORIGIN,bytes(save_labels))
    uc.mem_write(BASE+LOG_NAMES_ORIGIN,bytes(log_names))
    font=int(meta['status_font_a6'],16)
    uc.mem_write(ENGINE+font,struct.pack('>I',ASCII_FONT))

    def draw(start,stop,registers):
        uc.mem_write(OUTPUT,b'\0'*0xc000)
        uc.reg_write(UC_M68K_REG_A6,ENGINE)
        uc.reg_write(UC_M68K_REG_A7,STACK)
        uc.mem_write(STACK,struct.pack('>I',RETURN))
        for register,value in registers.items():
            uc.reg_write(register,value)
        try:
            uc.emu_start(BASE+start,BASE+stop,count=35000)
        except Exception as error:
            raise AssertionError((name,hex(start),hex(uc.reg_read(UC_M68K_REG_PC)),
                                  hex(uc.reg_read(UC_M68K_REG_A1)))) from error
        assert uc.reg_read(UC_M68K_REG_PC)==BASE+stop,(name,hex(start),hex(uc.reg_read(UC_M68K_REG_PC)))

    read_site=int(meta['file_read_limit'],16)
    town_path=BASE+int(meta['town_path'],16)
    read_state=ENGINE+0x4000
    for path,limit in ((town_path,TOWN_PROGRAM_SIZE),(town_path+16,0xffffff)):
        uc.mem_write(read_state,struct.pack('>II',OUTPUT,path))
        draw(read_site,read_site+6,{UC_M68K_REG_A0:read_state,UC_M68K_REG_A1:path,
                                   UC_M68K_REG_D3:0})
        assert uc.reg_read(UC_M68K_REG_D3)==limit,(name,hex(path),'DOS read size')
        assert uc.reg_read(UC_M68K_REG_A0)==read_state
        assert uc.reg_read(UC_M68K_REG_A1)==path

    notice=int(meta['notice_loop'],16)
    draw(int(meta['get_table'],16),RETURN-BASE,{})
    assert uc.reg_read(UC_M68K_REG_A0)==BASE+table_origin
    key=next(key for key,text in local[name].items() if '{FF}' in text and
             all(len(encode(line,mapping))<=36 for line in text.split('{FF}')))
    lookup=int(meta['notice_table'],16)
    assert image[lookup+14:lookup+16]==b'\x22\x6e'
    buffer_slot=struct.unpack_from('>H',image,lookup+16)[0]
    line_offset=struct.unpack_from('>I',image,lookup+20)[0]
    uc.mem_write(ENGINE+buffer_slot,struct.pack('>I',OUTPUT-line_offset))
    draw(lookup,notice+54,{UC_M68K_REG_D0:int(key,16)})
    for row,line in enumerate(local[name][key].split('{FF}')):
        column=0
        for ch in line:
            if ch in mapping:
                rendered=bytes(uc.mem_read(OUTPUT+row*1242+column,46*25))
                pixels=glyph(ch,TOWN).tobytes()
                assert rendered[::46]==pixels[::2] and rendered[1::46]==pixels[1::2],(name,key,ch)
                column+=2
            else:
                column+=1

    stats=int(meta['stats_cell_loop'],16)
    stop=stats+4+struct.unpack_from('>h',image,stats+4)[0]
    draw(stats-4,stop,{UC_M68K_REG_D0:10,UC_M68K_REG_D1:0,
                       UC_M68K_REG_A0:BASE+table_origin+relocated('163')+2,
                       UC_M68K_REG_A1:OUTPUT,UC_M68K_REG_A2:OUTPUT+0x2f80,
                       UC_M68K_REG_A3:OUTPUT+0x5f00,UC_M68K_REG_A4:OUTPUT+0x8e80})
    for plane in range(4):
        for index,ch in enumerate(common['163']):
            rendered=bytes(uc.mem_read(OUTPUT+plane*0x2f80+2*index,80*13))
            pixels=glyph(ch,STATUS).tobytes() if 10&(1<<plane) else bytes(26)
            assert rendered[::80]==pixels[::2] and rendered[1::80]==pixels[1::2],(name,plane,ch)
    item = int(meta['item_caption_loop'],16)
    uc.mem_write(BASE+table_origin+0x6000,encode('重量-0{FF}',mapping)+b'\0')
    for index,char in enumerate('-0',1):
        for scanline in range(13):
            uc.mem_write(ASCII_FONT+ord(char)-0x20+64*scanline,bytes([index]))
    draw(item,item+40,{UC_M68K_REG_D0:0,UC_M68K_REG_A0:OUTPUT,
                       UC_M68K_REG_A1:BASE+table_origin+0x6000,
                       UC_M68K_REG_A2:ASCII_FONT,UC_M68K_REG_A5:OUTPUT})
    for index,ch in enumerate('重量'):
        rendered=bytes(uc.mem_read(OUTPUT+2*index,46*13))
        pixels=glyph(ch,STATUS).tobytes()
        assert rendered[::46]==pixels[::2] and rendered[1::46]==pixels[1::2], (name,ch)
    for index in (1,2):
        rendered=bytes(uc.mem_read(OUTPUT+3+index,46*13))
        assert rendered[::46]==bytes([index])*13,(name,'ASCII after Chinese',index)
    party=int(meta['party_name_loop'],16)
    scratch=int(meta['party_name_buffer'],16)
    detail=int(meta['detail_name_loop'],16)
    source=BASE+table_origin+0x6000
    uc.mem_write(ENGINE,struct.pack('>I',OUTPUT-scratch))
    uc.mem_write(ENGINE+int(meta['detail_name_screen'],16),struct.pack('>I',OUTPUT-0x371))
    uc.mem_write(ENGINE+int(meta['detail_name_font'],16),struct.pack('>I',ASCII_FONT))
    for hero,translated in PARTY_NAMES.items():
        raw=hero.encode('ascii')+b'\0'
        uc.mem_write(source,raw)
        draw(party,party+0x42,{UC_M68K_REG_A0:source,UC_M68K_REG_D0:5})
        assert uc.reg_read(UC_M68K_REG_D0)==5+(82-16*len(translated))//2,(name,hero)
        masks=[glyph(ch,NAMEPLATE_FONT).tobytes() for ch in translated]
        drawn=bytes(uc.mem_read(OUTPUT,18*14))
        for row in range(18):
            wanted=b''.join(mask[row*2:row*2+2] for mask in masks).ljust(14,b'\0')
            assert drawn[row*14:(row+1)*14]==wanted,(name,hero,row)
        draw(detail,RETURN-BASE,{UC_M68K_REG_A0:source})
        drawn=bytes(uc.mem_read(OUTPUT,18*80))
        assert all(drawn[row*80:row*80+14]==b''.join(mask[row*2:row*2+2] for mask in masks).ljust(14,b'\0')
                   for row in range(18)),(name,hero,'detail page')
        assert bytes(uc.mem_read(source,len(raw)))==raw
    uc.mem_write(source,b'Custom\0')
    draw(party,party+6,{UC_M68K_REG_A0:source,UC_M68K_REG_D0:5})
    assert uc.reg_read(UC_M68K_REG_A1)==source and uc.reg_read(UC_M68K_REG_D0)==5
    draw(detail,detail+8,{UC_M68K_REG_A0:source})
    assert uc.reg_read(UC_M68K_REG_A0)==source and uc.reg_read(UC_M68K_REG_A1)==ASCII_FONT
    role=int(meta['detail_role'],16)
    for title,translation in DETAIL_ROLES.items():
        uc.mem_write(source+0x14,title.encode('ascii')+b'\0')
        draw(role,role+8,{UC_M68K_REG_A0:source})
        found=uc.reg_read(UC_M68K_REG_A0)
        encoded=encode(translation,mapping)+b'\0'
        assert bytes(uc.mem_read(found,len(encoded)))==encoded,(name,title)
    uc.mem_write(source+0x14,b'CUSTOM ROLE\0')
    draw(role,role+8,{UC_M68K_REG_A0:source})
    assert uc.reg_read(UC_M68K_REG_A0)==source+0x14
    assert [image[role+i+1] for i in (0xc,0x18,0x3c,0xfc,0x22c)]==[1,1,1,11,11]
    save_renderer=int(meta['status_cell_loop'],16)
    save_slot=BASE+table_origin+relocated('126')
    for english,translated in (DUNGEON_SAVE_LABELS | {'-My original save':None}).items():
        original=english.encode('ascii')+b'\0'
        uc.mem_write(save_slot,original.ljust(44,b'\0'))
        draw(save_renderer-10,save_renderer,{UC_M68K_REG_D2:0,UC_M68K_REG_A1:OUTPUT})
        pos=uc.reg_read(UC_M68K_REG_A0)
        result=encode(translated,mapping)+b'\0' if translated else original
        assert bytes(uc.mem_read(pos,len(result)))==result,(name,english)
        assert bytes(uc.mem_read(save_slot,len(original)))==original,(name,english,'modified save')
    message_lookup=int(meta['message_lookup'],16)
    for slot in range(4):
        source=BASE+table_origin+relocated(f'{slot:03x}')
        for english, translated in (PARTY_NAMES | {'Custom':None, '':None}).items():
            original=english.encode('ascii')+b'\0'
            uc.mem_write(source,original.ljust(10,b'\0'))
            draw(message_lookup,message_lookup+14,{UC_M68K_REG_D0:slot,UC_M68K_REG_D1:0x12345678})
            pos=uc.reg_read(UC_M68K_REG_A2)
            expected=encode(translated,mapping)+b'\0' if translated else original
            assert bytes(uc.mem_read(pos,len(expected)))==expected,(name,slot,english)
            assert bytes(uc.mem_read(source,len(original)))==original
            assert uc.reg_read(UC_M68K_REG_D1)==0x12345678
    draw(message_lookup,message_lookup+14,{UC_M68K_REG_D0:0x76})
    assert uc.reg_read(UC_M68K_REG_A2)==BASE+table_origin+relocated('076')
    print(name, len(PARTY_NAMES),'party, detail and message names verified')
    print(name, len(rows),'text records, notes, attributes and item captions verified')
