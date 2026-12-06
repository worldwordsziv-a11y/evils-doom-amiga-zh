from pathlib import Path

from PIL import Image

from bitmap_standard import Profile, glyph


WORK = Path(__file__).resolve().parent
SOURCE = WORK / 'original/EvilsDoom/DMD/UPINV.DAT'
OUTPUT = WORK / 'equipment-patched/UPINV.DAT'
SIZE = (368, 137)
ROW_BYTES = SIZE[0] // 8
PLANE_SIZE = ROW_BYTES * SIZE[1]
PROFILE = Profile(24, 20, 22, 20, 18, 0, 20, 18)
LABELS = ((7, 72, '腰带'), (152, 214, '背部'))
TEXTURE = {32, 34, 40, 42}
TOP, BOTTOM = 111, 132


def decode(raw):
    planes = [
        Image.frombytes('1', SIZE, raw[offset:offset + PLANE_SIZE])
        for offset in range(0, len(raw), PLANE_SIZE)
    ]
    assert len(planes) == 6
    return Image.frombytes('L', SIZE, bytes(
        sum(bool(value) << plane for plane, value in enumerate(samples))
        for samples in zip(*(list(plane.get_flattened_data()) for plane in planes))
    ))


def encode(image):
    return b''.join(
        image.point([255 if index & (1 << plane) else 0 for index in range(256)], '1').tobytes()
        for plane in range(6)
    )


def change_label(image, left, right, text):
    pixels = image.load()
    for y in range(TOP, BOTTOM):
        # Sample the stone around the lettering from the bottom of this panel.
        texture = [pixels[x, 132 + (y - TOP) % 3] for x in range(left, right)
                   if pixels[x, 132 + (y - TOP) % 3] in TEXTURE]
        for x in range(left, right):
            if pixels[x, y] not in TEXTURE:
                pixels[x, y] = texture[(x - left + y * 7) % len(texture)]
    start = (left + right - len(text) * PROFILE.width) // 2
    for offset, character in enumerate(text):
        stamp = glyph(character, PROFILE)
        x = start + offset * PROFILE.width
        image.paste(42, (x + 1, TOP + 1), stamp)
        image.paste(10, (x, TOP), stamp)


def main():
    raw = SOURCE.read_bytes()
    original = decode(raw)
    assert encode(original) == raw
    panel = original.copy()
    for left, right, text in LABELS:
        change_label(panel, left, right, text)
    for y in range(SIZE[1]):
        for x in range(SIZE[0]):
            if not (TOP <= y < BOTTOM and any(left <= x < right for left, right, _ in LABELS)):
                assert panel.getpixel((x, y)) == original.getpixel((x, y)), (x, y)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_bytes(encode(panel))


if __name__ == '__main__':
    main()
