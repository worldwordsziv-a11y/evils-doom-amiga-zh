from pathlib import Path

from PIL import Image

from bitmap_standard import INTRO, animation_glyph


WORK = Path(__file__).resolve().parent
SOURCE = WORK / 'original/EvilsDoom/THEEND/TX1.MOD'
OUTPUT = WORK / 'ending-patched/TX1.MOD'
SIZE = (640, 512)
BITMAP_OFFSET = 0x290
PLANE_SIZE = SIZE[0] * SIZE[1] // 8
LINES = (
    '你们完成了使命，走出了受诅咒的矿井。',
    '重见自由天地的那一刻，',
    '你们知道，',
    '最可怕的噩梦终于结束了……',
)


def main():
    original = SOURCE.read_bytes()
    assert len(original) == BITMAP_OFFSET + 3 * PLANE_SIZE
    assert original[0x6a:0x6e] == bytes.fromhex('43fa0224')
    mask = Image.new('1', SIZE)
    for row, text in enumerate(LINES):
        width = len(text) * INTRO.width
        assert width <= 510
        left = (SIZE[0] - width) // 2
        for column, character in enumerate(text):
            stamp = animation_glyph(character).crop((0, 0, INTRO.width, INTRO.height))
            mask.paste(1, (left + column * INTRO.width, 188 + row * 36), stamp)
    left, top, right, bottom = mask.getbbox()
    assert 64 <= left < right <= 574 and 195 <= top < bottom <= 333

    # TX1 uses seven greys over black. The lettering is brighter on the left.
    caption = Image.new('L', SIZE)
    for x0, x1, index in ((0, 205, 7), (205, 315, 6), (315, 420, 5), (420, 640, 4)):
        region = mask.crop((x0, 0, x1, SIZE[1]))
        caption.paste(index, (x0, 0, x1, SIZE[1]), region)
    planes = b''.join(
        caption.point([255 if value & (1 << bit) else 0 for value in range(256)], '1').tobytes()
        for bit in range(3)
    )
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_bytes(original[:BITMAP_OFFSET] + planes)


if __name__ == '__main__':
    main()
