from pathlib import Path
from struct import pack_into, pack
from subprocess import run
import json,os,re,sys
from PIL import Image

WORK=Path(__file__).resolve().parent
sys.path.insert(0,str(WORK.parent))
from bitmap_standard import glyph, TOWN, Profile
from extract_dungeon import SOURCE, scan
ASSEMBLER=Path(os.environ.get('VASM_M68K', 'vasmm68k_mot'))
STATUS=Profile(16,13,42,15,12,0,13,11,ink_threshold=112)
# The standalone CPU test maps this address explicitly. Before the extension
# is enabled in the game, the module loader must reserve a region for it.
PROBE_ORIGIN=0x24000


def make_atlas(glyphs):
    return b''.join(glyph(c,TOWN).tobytes()+glyph(c,STATUS).tobytes() for c in glyphs)


def compile_routines(metadata, glyphs, origin=PROBE_ORIGIN, shared_atlas=None, text_table=None,
                     nameplates=None, roles=None, save_labels=None, log_names=None, town_read_size=None):
    if shared_atlas is None:
        (WORK/'probe_atlas.bin').write_bytes(make_atlas(glyphs))
    high=int(metadata['large_glyph'],16)
    low=int(metadata['status_glyph'],16)
    message=int(metadata['message_loop'],16)
    notice=int(metadata['notice_loop'],16)
    stats=int(metadata['stats_cell_loop'],16)
    item_caption=int(metadata['item_caption_loop'],16)
    options=[
        f'-DEXTENSION_ORIGIN={origin}',f'-DGLYPH_COUNT={len(glyphs)}',
        f'-DORIGINAL_LARGE_CONTINUATION={high+6}',
        f'-DORIGINAL_STATUS_CONTINUATION={low+8}',
        f'-DORIGINAL_STATUS_FONT={int(metadata["status_font_a6"],16)}',
        f'-DORIGINAL_MESSAGE_ASCII={message+10}',
        f'-DORIGINAL_MESSAGE_NEXT={message+24}',
        f'-DORIGINAL_MESSAGE_CONTROL={message+42}',
        f'-DORIGINAL_NOTICE_NEWLINE={notice+6}',
        f'-DORIGINAL_NOTICE_ASCII={notice+14}',
        f'-DORIGINAL_NOTICE_ADVANCE={notice+20}',
        f'-DORIGINAL_NOTICE_END={notice+54}',
        f'-DORIGINAL_STATS_ASCII={stats+12}',
        f'-DORIGINAL_STATS_ADVANCE={stats+84}',
        f'-DORIGINAL_ITEM_ASCII={item_caption+6}',
        f'-DORIGINAL_ITEM_ADVANCE={item_caption+28}',
        f'-DORIGINAL_ITEM_NEWLINE={item_caption+32}',
        f'-DORIGINAL_ITEM_END={item_caption+40}',
        f'-DORIGINAL_NOTICE_LOOKUP={int(metadata["notice_table"],16)+6}',
        f'-DRESIDENT_TEXT_TABLE={int(metadata["text_table"],16) if text_table is None else text_table}',
    ]
    if shared_atlas is not None:
        options.append(f'-DSHARED_ATLAS={shared_atlas}')
    if nameplates is not None:
        names = int(metadata['party_name_loop'],16)
        detail = int(metadata['detail_name_loop'],16)
        options.extend((f'-DNAMEPLATES={nameplates}',f'-DPARTY_NAME_ASCII={names+6}',
                        f'-DPARTY_NAME_BLIT={names+0x42}',
                        f'-DPARTY_NAME_BUFFER={int(metadata["party_name_buffer"],16)}',
                        f'-DDETAIL_NAME_ASCII={detail+8}',
                        f'-DDETAIL_NAME_FONT={int(metadata["detail_name_font"],16)}',
                        f'-DDETAIL_NAME_SCREEN={int(metadata["detail_name_screen"],16)}'))
    if roles is not None:
        role=int(metadata['detail_role'],16)
        options.extend((f'-DDETAIL_ROLES={roles}',f'-DDETAIL_ROLE_CONTINUATION={role+8}'))
    if save_labels is not None:
        options.extend((f'-DSAVE_LABELS={save_labels}',f'-DORIGINAL_SAVE_LOOKUP={int(metadata["save_lookup"],16)}',
                        f'-DORIGINAL_SAVE_DRAW={int(metadata["status_cell_loop"],16)}'))
    if log_names is not None:
        options.extend((f'-DLOG_NAMES={log_names}',
                        f'-DORIGINAL_MESSAGE_DRAW={int(metadata["message_lookup"],16)+14}'))
    if town_read_size is not None:
        options.extend((f'-DTOWN_READ_SIZE={town_read_size}',
                        f'-DTOWN_FILE_PATH={int(metadata["town_path"],16)}',
                        f'-DORIGINAL_DOS_READ={int(metadata["file_read_limit"],16)+6}'))
    run([str(ASSEMBLER),'-Fbin','-quiet','-m68020',*options,'-o','probe.bin','-L','probe.lst','dungeon_font.s'], cwd=WORK,check=True)
    listing=(WORK/'probe.lst').read_text(errors='replace')
    hooks={'large_glyph','status_glyph','message_glyph','notice_next','stats_glyph','atlas',
           'resident_get_table','resident_notice_table','item_caption_next'}
    if nameplates is not None:
        hooks.update(('party_name_draw','detail_name_draw'))
    if roles is not None:
        hooks.add('detail_role_lookup')
    if save_labels is not None:
        hooks.add('save_label_lookup')
    if log_names is not None:
        hooks.add('message_name_lookup')
    if town_read_size is not None:
        hooks.add('return_to_town_read_size')
    labels={name:int(address,16) for name,address in re.findall(r'(?m)^(\w+)\s+EXPR\(\d+=0x([0-9A-Fa-f]+)\)',listing) if name in hooks}
    assert labels.keys()==hooks
    return (WORK/'probe.bin').read_bytes(),labels

if __name__=='__main__':
    primitives=scan()
    messages=json.loads((WORK/'dungeon-common.zh.json').read_text(encoding='utf-8-sig'))
    unique=sorted({c for row in messages.values() for c in row if ord(c)>=128})
    for family,meta in primitives['modules'].items():
        data,labels=compile_routines(meta,unique)
        assert data[labels['atlas']-PROBE_ORIGIN:]==(WORK/'probe_atlas.bin').read_bytes()
        (WORK/f'{family}.probe-font.bin').write_bytes(data)
        print(family,len(unique),'glyphs; standalone extension',len(data),'bytes')
