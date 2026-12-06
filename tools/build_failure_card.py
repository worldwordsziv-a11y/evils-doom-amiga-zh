from PIL import Image, ImageDraw, ImageFilter

from bitmap_standard import Profile, glyph
from ending import WORK, decode_pixels


WIDTH, HEIGHT, DEPTH = 416, 512, 8
STYLE = Profile(42, 54, 49, 38, 48, 0, 50, 48, ink_threshold=112)
BOX = ((112,442),(283,442),(287,453),(287,499),(112,499))
# The original title's blue ramp, from the stock failure screen palette.
RAMP = (53, 56, 206, 1, 90, 225, 186)


def encode(image):
    rows = image.tobytes()
    return b''.join(bytes(sum(((value>>plane)&1)<<(7-bit) for bit,value in enumerate(rows[x:x+8]))
                          for x in range(0,len(rows),8)) for plane in range(DEPTH))


def build():
    source = (WORK/'original/EvilsDoom/X/FAILED.BIN').read_bytes()
    size = WIDTH * HEIGHT // 8
    planars = [source[pos:pos+size] for pos in range(0,len(source),size)]
    original = decode_pixels(planars,WIDTH,HEIGHT,bytes(value for value in range(256) for _ in range(3)))
    assert encode(original)==source
    image = original.copy()
    letters = Image.new('L', image.size)
    ImageDraw.Draw(letters).polygon(BOX,fill=255)
    image.paste(0,(0,0),letters)
    caption=Image.new('L',image.size)
    for i,char in enumerate('你们败了'):
        caption.paste(255,(201-84+i*STYLE.width,444),glyph(char,STYLE))
    image.paste(98,(0,0),caption.filter(ImageFilter.MaxFilter(3)))
    for y in range(444,498):
        row=caption.crop((0,y,WIDTH,y+1))
        image.paste(RAMP[(y-444)*len(RAMP)//54],(0,y),row)
    original_pixels=original.tobytes()
    replacement=image.tobytes()
    assert all(a==b or (112<=i%WIDTH<=287 and 442<=i//WIDTH<=499)
               for i,(a,b) in enumerate(zip(original_pixels,replacement,strict=True)))
    encoded=encode(image)
    assert len(encoded)==len(source)
    output=WORK/'failure-patched'
    output.mkdir(exist_ok=True)
    (output/'FAILED.BIN').write_bytes(encoded)


if __name__ == '__main__':
    build()
