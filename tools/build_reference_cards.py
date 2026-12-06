from struct import pack, unpack_from

from PIL import Image, ImageDraw, ImageFont

from bitmap_standard import Profile, glyph
from ending import WORK, chunks, decode_pixels, pack_row, unpack_body


SOURCE = WORK/'original/EvilsDoom'
OUTPUT = WORK/'references-patched'
SPELL_FONT = Profile(20, 22, 42, 18, 18, 0, 19, 18, ink_threshold=112)
NOTE_FONT = Profile(14, 14, 42, 13, 12, 0, 13, 12, ink_threshold=112)
ASCII_FONT = ImageFont.load_default(size=11)
SPELLS = (
    '火球术', '闪电术', '照明术', '治疗术', '魔法地图', '传送术',
    '公会护盾', '削弱术（可消灭无实体生物）', '巫毒术', '盛宴术',
)


def read_card(data):
    size, = unpack_from('>I',data,4)
    assert data[:4]==b'FORM' and data[8:12]==b'ILBM' and 8+size==len(data)
    parts = list(chunks(data,12,len(data)))
    header = dict(parts)
    width,height = unpack_from('>HH',header[b'BMHD'])
    depth, mask, compression = header[b'BMHD'][8:11]
    assert width%16==0 and mask==0 and compression==1
    step = width//8
    body = unpack_body(header[b'BODY'],step,height,depth)
    stride = step*depth
    planes = [b''.join(body[j+plane*step:j+(plane+1)*step] for j in range(0,len(body),stride))
              for plane in range(depth)]
    return parts,depth,decode_pixels(planes,width,height,header[b'CMAP'])


def write_card(image, parts, depth):
    pixels=image.tobytes()
    assert max(pixels)<1<<depth
    body=bytearray()
    rowbytes=image.width//8
    for y in range(image.height):
        scanline=pixels[y*image.width:(y+1)*image.width]
        for plane in range(depth):
            row=bytes(sum(((value>>plane)&1)<<(7-bit) for bit,value in enumerate(scanline[x:x+8]))
                      for x in range(0,image.width,8))
            assert len(row)==rowbytes
            body.extend(pack_row(row))
    out=bytearray(b'ILBM')
    for kind, contents in parts:
        if kind==b'BODY':
            contents=body
        out.extend(kind+pack('>I',len(contents))+contents+bytes(len(contents)&1))
    return b'FORM'+pack('>I',len(out))+out


def text(image, x, y, line, profile, color=1):
    for char in line:
        if char.isascii():
            if char!=' ':
                ImageDraw.Draw(image).text((x,y+1),char,fill=color,font=ASCII_FONT)
            x+=7
        elif char==' ':
            x+=profile.width//2
        else:
            assert x+profile.width<=image.width and y+profile.height<=image.height
            image.paste(color,(x,y),glyph(char,profile))
            x+=profile.width
    assert x<=image.width


def spell_card(image):
    mask=ImageDraw.Draw(image)
    mask.rectangle((231,32,465,143),fill=0)
    mask.rectangle((231,144,639,334),fill=0)
    for line,y in zip(SPELLS,(33,65,96,128,159,191,221,251,282,312),strict=True):
        text(image,232,y,line,SPELL_FONT)


def secret_card(image):
    original=image.copy()
    mask=ImageDraw.Draw(image)
    for bounds in ((0,0,639,12),(316,13,639,77),(321,81,639,94),(306,100,639,121),(0,139,639,199)):
        mask.rectangle(bounds,fill=0)
    text(image,16,0,'水下层：通往下一层的楼梯',NOTE_FONT)
    legend=(('秘密按钮',14,14,10),('秘密按钮位置',23,27,9),('下行楼梯',37,40,9),
            ('上行楼梯',49,53,9),('开门',59,66,9),('关门',70,79,9))
    for label,top,y,height in legend:
        image.paste(original.crop((315,top,337,top+height)),(425,y))
        text(image,451,y,label,NOTE_FONT)
    for x,y,line in ((320,79,'纸条、骨头（无用）'),(307,97,'项链、匕首'),(307,113,'项链、匕首')):
        text(image,x,y,line,NOTE_FONT)
    lines=(
        '在存档目录中，用 Aminet 上的 deksid 打开 .bel 文件。',
        '在第 0001 块的第 79 个位置写入 05 00 01 00 19，',
        '队伍就会传送到下行楼梯旁的门口。',
        '备注：挡在这些门前的墙该怎么打开？',
    )
    for y,line in zip((140,154,168,184),lines,strict=True):
        text(image,7,y,line,NOTE_FONT)


def build():
    OUTPUT.mkdir(exist_ok=True)
    for name, draw in (('Runecasting',spell_card),('Secret',secret_card)):
        parts,depth,image = read_card((SOURCE/name).read_bytes())
        original=image.copy()
        draw(image)
        if name=='Runecasting':
            assert original.crop((0,0,230,400)).tobytes()==image.crop((0,0,230,400)).tobytes()
            assert original.crop((470,0,640,143)).tobytes()==image.crop((470,0,640,143)).tobytes()
        else:
            assert original.crop((0,13,301,139)).tobytes()==image.crop((0,13,301,139)).tobytes()
        encoded=write_card(image,parts,depth)
        output_parts,output_depth,reloaded=read_card(encoded)
        assert depth==output_depth and image.tobytes()==reloaded.tobytes()
        assert [(k,v) for k,v in parts if k!=b'BODY']==[(k,v) for k,v in output_parts if k!=b'BODY']
        (OUTPUT/name).write_bytes(encoded)
        image.save(WORK/f'emu/{name}-zh.png')
        print(name,image.size,depth)


if __name__=='__main__':
    build()
