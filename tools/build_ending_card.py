import json
import os

from PIL import Image, ImageFilter

from bitmap_standard import Profile, animation_glyph, glyph
from ending import WORK, ending_card


ASSETS = WORK / 'emu/ending-assets'
NUMPY_LIBS = ASSETS / 'python-deps/numpy.libs'
if NUMPY_LIBS.is_dir() and os.name == 'nt':
    DLL_DIRECTORY = os.add_dll_directory(str(NUMPY_LIBS))

import cv2
import numpy as np


CAPTIONS = (
    (92, 59, 548, 86), (92, 102, 547, 133), (82, 147, 561, 178),
    (99, 190, 539, 224), (152, 307, 493, 342), (164, 358, 535, 393), (238, 409, 536, 447),
)
TITLE = (
    (44, 183, 110, 200), (68, 183, 85, 342),
    (128, 183, 145, 342), (181, 183, 198, 342), (145, 262, 181, 278),
    (227, 183, 245, 342), (245, 183, 280, 200), (245, 262, 276, 279), (245, 326, 280, 342),
    (362, 183, 380, 342), (380, 183, 418, 200), (380, 262, 418, 279), (380, 326, 420, 342),
    (434, 183, 452, 342), (492, 183, 510, 342), (528, 183, 546, 342),
)
HEADING = Profile(48, 56, 49, 44, 48, 0, 48, 48, ink_threshold=120)


def restore_background(original):
    rgb = np.asarray(original.convert('RGB'))
    luminance = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype('float32')
    opened = cv2.morphologyEx(luminance, cv2.MORPH_OPEN, np.ones((1, 9), np.uint8))
    narrow = luminance - opened
    captions = np.zeros(luminance.shape, np.uint8)
    for left, top, right, bottom in CAPTIONS:
        captions[top:bottom, left:right] = (narrow[top:bottom, left:right] > 5) * 255
    captions = cv2.dilate(captions, np.ones((3, 3), np.uint8))
    restored = cv2.inpaint(rgb, captions, 3, cv2.INPAINT_TELEA)

    # The large title shares the same bitmap. Undo its translucent fill before
    # repairing the antialiased edge so the original art is still visible.
    title = np.zeros_like(captions)
    for left, top, right, bottom in TITLE:
        title[top:bottom, left:right] = 255
    cv2.fillPoly(title, [np.array([(434,183),(451,183),(510,341),(492,341)])], 255)
    for y in range(183, 342):
        outer = 546 + round(54 * max(0, 1 - abs((y-262)/79)**3)**(1/3))
        inner = 546
        if 200 <= y < 326:
            inner += round(37 * max(0, 1 - abs((y-262.5)/63)**3)**(1/3))
        title[y, inner:outer] = 255
    alpha = title[:, :, None] * (0.15/255)
    restored = np.clip((restored - alpha*245) / (1-alpha), 0, 255).astype(np.uint8)
    edge = cv2.morphologyEx(title, cv2.MORPH_GRADIENT, np.ones((5, 5), np.uint8))
    edge[200:244,70:123] = 0  # Preserve the star's brightest rays.
    restored = cv2.inpaint(restored, edge, 3, cv2.INPAINT_TELEA)
    return Image.fromarray(restored)


def draw_chinese(background, translation):
    captions = Image.new('L', background.size)
    for top, lines in ((68, translation['narration']), (319, translation['death'])):
        for row, line in enumerate(lines):
            width = 24 * len(line)
            assert width <= 560 and 0 <= top + row*42 <= 512-48
            left = (640-width) // 2
            for column, char in enumerate(line):
                mask = animation_glyph(char).crop((0, 0, 24, 48))
                captions.paste(255, (left+column*24, top+row*42), mask)
    title = Image.new('L', background.size)
    left = (640-HEADING.width*len(translation['title']))//2
    for i, char in enumerate(translation['title']):
        title.paste(255, (left+i*HEADING.width, 227), glyph(char, HEADING))
    for mask, fill in ((captions, (238,238,255)), (title, (221,206,250))):
        shadow = mask.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(2))
        background.paste((11,7,37), (0,0), shadow.point(lambda value: int(value*.63)))
        background.paste(fill, (0,0), mask)
    return background


def original_palette(original, localized):
    quantized = localized.quantize(palette=original, dither=Image.Dither.NONE)
    raw = np.asarray(original.convert('RGB'))
    untouched = np.all(raw == np.asarray(localized), axis=2)
    indices = np.where(untouched, np.asarray(original), np.asarray(quantized)).astype('uint8')
    image = Image.fromarray(indices).convert('P')
    image.putpalette(original.getpalette())
    return image


def planar(image):
    indices = np.asarray(image)
    assert indices.shape == (512, 640) and indices.dtype == np.uint8
    encoded = b''.join(np.packbits((indices >> plane) & 1, axis=1).tobytes() for plane in range(8))
    assert len(encoded) == 327680
    return encoded


if __name__ == '__main__':
    from ending import SOURCE

    original = ending_card()
    assert planar(original) == (SOURCE/'ENDPIC.BIN').read_bytes()
    translation = json.loads((WORK/'ending-card.zh.json').read_text(encoding='utf8'))
    image = original_palette(original, draw_chinese(restore_background(original), translation))
    patch = WORK/'ending-patched'
    patch.mkdir(exist_ok=True)
    (patch/'ENDPIC.BIN').write_bytes(planar(image))
    image.save(ASSETS/'localized-card-preview.png')
