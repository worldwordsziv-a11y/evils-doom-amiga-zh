from struct import pack, unpack_from

from PIL import Image, ImageDraw, ImageFilter

from bitmap_standard import Profile, glyph
from build_ending_card import cv2, np, original_palette
from ending import WORK, decode_pixels, pack_row, unpack_body


PATH = WORK / 'original/EvilsDoom/PIC/NOYA'
WIDTH, HEIGHT, DEPTH = 384, 274, 8
ROW_BYTES = WIDTH // 8
TITLE = Profile(20, 22, 42, 18, 18, 1, 18, 18, ink_threshold=112)
LABEL = Profile(14, 15, 42, 13, 13, 0, 14, 13, ink_threshold=112)
BOXES = (
    (205, 5, 377, 37), (45, 128, 149, 146), (113, 145, 195, 162),
    (269, 73, 371, 92), (246, 125, 326, 143), (269, 249, 367, 268),
)
TRACES = (
    ((56,24),(72,15),(89,43),(86,52),(137,96),(127,105),(102,96),(82,72),(64,45)),
    ((178,73),(191,74),(215,101),(211,110),(196,105),(177,83)),
    ((6,146),(26,145),(47,181),(88,229),(113,250),(112,268),(103,269),(87,249),(67,239),(35,203),(15,172)),
)
LABELS = (
    ('诺亚岛', 291, 13), ('黑山', 84, 55), ('斯罗克希尔河', 205, 88),
    ('阿尔诺伊村', 102, 129), ('密希尔城堡', 156, 146), ('卢埃亚村', 313, 72),
    ('贝尔库恩湖', 288, 130), ('泰坦杰尔城', 319, 250),
)


def decode_map(data):
    assert data[:8] == b'CMAP\0\0\x03\0' and data[776:780] == b'BODY'
    size, = unpack_from('>I', data, 780)
    assert len(data) in (784 + size, 785 + size)
    pixels = unpack_body(data[784:784+size], ROW_BYTES, HEIGHT, DEPTH)
    stride = ROW_BYTES * DEPTH
    planes = [b''.join(pixels[row+plane*ROW_BYTES:row+(plane+1)*ROW_BYTES]
                       for row in range(0, len(pixels), stride)) for plane in range(DEPTH)]
    return decode_pixels(planes, WIDTH, HEIGHT, data[8:776])


def rewrite_labels(original):
    rgb = np.asarray(original.convert('RGB'))
    region = Image.new('L', original.size)
    draw = ImageDraw.Draw(region)
    for left, top, right, bottom in BOXES:
        draw.rectangle((left, top, right-1, bottom-1), fill=255)
    for trace in TRACES:
        draw.polygon(trace, fill=255)
    luminance = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    local = cv2.morphologyEx(luminance, cv2.MORPH_OPEN, np.ones((1,7),np.uint8))
    text = np.where((np.asarray(region)>0) & (luminance>=71) & (luminance.astype('int16')-local>=11), 255, 0).astype('uint8')
    text = cv2.dilate(text,np.ones((3,3),np.uint8))
    canvas = Image.fromarray(cv2.inpaint(rgb,text,2,cv2.INPAINT_TELEA))
    ink = Image.new('L', original.size)
    for index,(line,x,y) in enumerate(LABELS):
        style = TITLE if index == 0 else LABEL
        start = x - len(line)*style.width//2
        assert 0<=start and start+len(line)*style.width<=WIDTH and y+style.height<=HEIGHT
        for col,char in enumerate(line):
            ink.paste(255,(start+col*style.width,y),glyph(char,style))
    for row,char in enumerate('南方大海'):
        ink.paste(255,(40,178+row*18),glyph(char,LABEL))
    canvas.paste((15,14,10),(0,0),ink.filter(ImageFilter.MaxFilter(3)))
    canvas.paste((205,191,157),(0,0),ink)
    return original_palette(original, canvas)


def encode_map(image, original):
    indices = np.asarray(image)
    rows = np.packbits((indices[:,None,:] >> np.arange(DEPTH,dtype=np.uint8)[None,:,None]) & 1, axis=2)
    body = b''.join(pack_row(row) for row in rows.reshape((-1,ROW_BYTES)))
    return original[:776]+b'BODY'+pack('>I',len(body))+body+bytes(len(body)&1)


if __name__ == '__main__':
    data=PATH.read_bytes()
    original=decode_map(data)
    assert decode_map(encode_map(original,data)).tobytes()==original.tobytes()
    image=rewrite_labels(original)
    localized=encode_map(image,data)
    assert decode_map(localized).tobytes()==image.tobytes()
    output=WORK/'map-patched'
    output.mkdir(exist_ok=True)
    (output/'NOYA').write_bytes(localized)
    image.save(WORK/'emu/noya-localized.png')
    print(f'{len(LABELS)+1} map labels, {len(data)} -> {len(localized)} bytes')
