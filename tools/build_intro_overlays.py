from pathlib import Path

from PIL import Image, ImageDraw

from bitmap_standard import Profile, glyph, load_font, preserve_interlaced_strokes


WORK = Path(__file__).resolve().parent
SOURCE = WORK / 'original/EvilsDoom/INT'
OUTPUT = WORK / 'intro-overlays-patched'
SIZE = (640, 512)
HEADING = Profile(58, 60, 52, 51, 52, 0, 60, 52, 110)
ROLE = Profile(21, 22, 21, 19, 19, 0, 22, 18)
PLANE_BYTES = 40960
CREDITS = (
    (175, 263, '美术、程序、音乐'), (472, 261, '美术指导'),
    (175, 344, '美术、地图、对白'), (472, 342, '协力美术'),
    (175, 425, '音乐'), (472, 426, '美术'),
)
COPYRIGHT = (
    (281, '《邪恶末日》于 1993—1996 年在克罗地亚全程使用 Amiga 电脑开发。'),
    (315, '图形交换格式的版权归 CompuServe Incorporated 所有。'),
    (332, 'GIF 是 CompuServe Incorporated 的服务标志。'),
    (349, 'LZX 压缩与解压工具版权归 Data Compression Technologies 所有（1995 年）。'),
    (366, 'P60（The Player 6.0A）版权归 Jarno Paananen 所有（1992—1994 年）。'),
    (383, 'P60 由 Sahara Surfers 制作。《邪恶末日》全程使用 ASM-One V1.07 编写。'),
    (400, 'Rune Gram-Madsen 编写（1990—91 年），T.F.A. 改进（1991—92 年）。'),
    (432, '特别感谢 DOBRICA PAVLINUSIC 提供动画播放器、解压程序及编程协助。'),
    (451, '感谢 ADMIR ELEZOVIC 和 DAVOR HUNSKI 协助扫描、硬件、代码和文档。'),
)


def read_plane(name):
    raw = (SOURCE / name).read_bytes()
    assert len(raw) == SIZE[0] * SIZE[1] // 8, name
    return Image.frombytes('1', SIZE, raw)


def place_glyphs(plane, center, text, profile):
    x, y = center
    start = x - len(text) * profile.width // 2
    for index, character in enumerate(text):
        stamp = preserve_interlaced_strokes(glyph(character, profile))
        plane.paste(stamp, (start + index * profile.width, y - profile.height // 2))


def copyright_plane():
    plane = Image.new('1', SIZE)
    font = load_font(15)
    previous_bottom = 0
    for y, text in COPYRIGHT:
        left, top, right, bottom = font.getbbox(text)
        sample = Image.new('L', (right - left, bottom - top))
        ImageDraw.Draw(sample).text((-left, -top), text, font=font, fill=255)
        stamp = sample.point(lambda value: 255 if value >= 112 else 0).convert('1')
        stamp = stamp.crop(stamp.getbbox())
        x = (SIZE[0] - stamp.width) // 2
        top = y - stamp.height // 2
        assert x >= 16 and top >= previous_bottom and stamp.height >= 9, text
        plane.paste(stamp, (x, top))
        previous_bottom = top + stamp.height
    return plane


def studio_logo():
    raw = (SOURCE / 'OLYMPIA.BIN').read_bytes()
    assert len(raw) == 7 * PLANE_BYTES
    label = '娱乐集团'
    font = load_font(108)
    left, top, right, bottom = font.getbbox(label)
    raster = Image.new('L', (right - left, bottom - top))
    ImageDraw.Draw(raster).text((-left, -top), label, font=font, fill=255)
    raster = raster.resize(((raster.width + 3) // 4, (raster.height + 3) // 4), Image.Resampling.LANCZOS)
    assert raster.height <= 29
    levels = (0, 24, 49, 77, 102, 127)
    indexed = raster.point([levels[(value * 5 + 127) // 255] for value in range(256)])
    x, y = (SIZE[0] - indexed.width) // 2, 447 - indexed.height // 2
    planes = []
    for bit in range(7):
        start = bit * PLANE_BYTES
        plane = Image.frombytes('1', SIZE, raw[start:start + PLANE_BYTES])
        plane.paste(0, (0, 433, SIZE[0], 462))
        mask = indexed.point([255 if i & (1 << bit) else 0 for i in range(256)], '1')
        plane.paste(mask, (x, y))
        patched = plane.tobytes()
        assert patched[:433 * 80] == raw[start:start + 433 * 80]
        assert patched[462 * 80:] == raw[start + 462 * 80:start + PLANE_BYTES]
        planes.append(patched)
    return b''.join(planes)


def main():
    presents = read_plane('TxPre.bin')
    assert presents.getbbox() == (135, 203, 507, 309)
    presents.paste(0, presents.getbbox())
    place_glyphs(presents, (321, 256), '呈献', HEADING)

    original_credits = read_plane('KredaTxt.bin')
    credits = original_credits.copy()
    for top, bottom in ((250, 276), (331, 357), (414, 439)):
        credits.paste(0, (0, top, SIZE[0], bottom))
    for x, y, text in CREDITS:
        place_glyphs(credits, (x, y), text, ROLE)
    for top, bottom in ((276, 298), (358, 380), (440, 462)):
        assert credits.crop((0, top, SIZE[0], bottom)).tobytes() == original_credits.crop(
            (0, top, SIZE[0], bottom)
        ).tobytes()

    assert read_plane('CopyShit.bin').getbbox() == (16, 269, 615, 459)
    OUTPUT.mkdir(exist_ok=True)
    for name, plane in (
        ('TxPre.bin', presents), ('KredaTxt.bin', credits), ('CopyShit.bin', copyright_plane())
    ):
        (OUTPUT / name).write_bytes(plane.tobytes())
    (OUTPUT / 'OLYMPIA.BIN').write_bytes(studio_logo())


if __name__ == '__main__':
    main()
