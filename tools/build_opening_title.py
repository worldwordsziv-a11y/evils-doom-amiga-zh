import os
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont


WORK = Path(__file__).resolve().parent
ASSETS = WORK / 'emu/intro-strokes'
DEPS = WORK / 'emu/ending-assets/python-deps'
if (DEPS / 'numpy.libs').is_dir() and os.name == 'nt':
    DLL_DIRECTORY = os.add_dll_directory(str(DEPS / 'numpy.libs'))
sys.path.insert(0, str(DEPS))
import cv2
import numpy as np


SIZE = (640, 512)
STRIPE = (41, 163)
TITLE = '邪恶末日'
FONT = Path(os.environ.get('STKAITI_FONT', 'C:/Windows/Fonts/STKAITI.TTF'))


def planar(indices):
    assert indices.shape == SIZE[::-1] and indices.max() < 128
    return b''.join(np.packbits(indices >> bit & 1, axis=1).tobytes() for bit in range(7))


def restore_title_band(original):
    restored = Image.open(ASSETS / 'title-restored-generated.png').convert('RGB')
    restored = np.asarray(restored.resize(SIZE, Image.Resampling.LANCZOS), dtype=np.float32)
    top, bottom = STRIPE
    rows = np.arange(SIZE[1])
    residual = original - restored
    sky_correction = []
    for strip in (residual[41:49], residual[145:156]):
        median = np.median(strip, axis=0)[None, :, :]
        sky_correction.append(cv2.GaussianBlur(median, (65, 1), 14)[0])
    blend = np.clip((rows - 45) / (150 - 45), 0, 1)[:, None, None]
    restored += sky_correction[0] * (1 - blend) + sky_correction[1] * blend
    # Blend through the open sky above and below the gold lettering. A smooth
    # transition keeps the cloud texture and lightning from meeting at a seam.
    t = np.clip(np.minimum((rows - top) / 11, (bottom - 1 - rows) / 20), 0, 1)
    weight = t * t * (3 - 2 * t)
    return original + (restored - original) * weight[:, None, None]


def title_mask():
    font = ImageFont.truetype(str(FONT), 180)
    mask = Image.new('L', SIZE)
    widths = (109, 110, 108, 100)
    gap = 23
    x = (SIZE[0] - sum(widths) - gap * (len(TITLE) - 1)) // 2
    for char, width in zip(TITLE, widths, strict=True):
        left, top, right, bottom = font.getbbox(char)
        glyph = Image.new('L', (right - left, bottom - top))
        ImageDraw.Draw(glyph).text((-left, -top), char, font=font, fill=255, stroke_width=2)
        glyph = glyph.crop(glyph.getbbox()).resize((width, 88), Image.Resampling.LANCZOS)
        mask.paste(glyph, (x, 52))
        x += width + gap
    return mask


def gild(background, mask):
    opacity = np.asarray(mask, dtype=np.float32) / 255
    # Shade the beveled edge as well as the mottled gold surface.
    distance = cv2.distanceTransform((opacity >= 0.5).astype('uint8'), cv2.DIST_L2, 5)
    slope_y, slope_x = np.gradient(np.minimum(distance, 2.8))
    bevel = slope_x * 34 + slope_y * 39
    y, x = np.indices(SIZE[::-1], dtype=np.float32)
    grain = np.random.default_rng(1996).normal(0, 1, SIZE[::-1]).astype('float32')
    pattern = 9 * np.sin(x / 22 - y / 13) + 6 * np.sin((x + y) / 7) + grain * 6
    sheen = np.interp(y, (52, 63, 87, 103, 139), (49, 22, -7, 12, 2))
    value = bevel + pattern + sheen
    colors = np.clip(np.array([201, 165, 58]) + value[:, :, None] * [1, 0.89, 0.67], 0, 255)
    return background + (colors - background) * opacity[:, :, None]


def flash_over_title(image, background):
    red, green, blue = background.transpose(2, 0, 1)
    y, x = np.indices(SIZE[::-1])
    # Recover the cyan glow and white cores from the repaired storm layer.
    zones = ((x >= 96) & (x <= 210)) | (x >= 450)
    cyan = np.clip((np.minimum(green, blue) - 111) / 130, 0, 1)
    white = np.clip((red - 206) / 43, 0, 1) * np.clip((blue - 214) / 32, 0, 1)
    alpha = np.maximum(cyan, white) * zones * (y >= STRIPE[0]) * (y < STRIPE[1])
    alpha *= 0.79
    return image + np.maximum(background - image, 0) * alpha[:, :, None]


def main():
    original = Image.open(ASSETS / 'title-original-paletted.png')
    raw = (WORK / 'original/EvilsDoom/INT/TITLEPIC.BIN').read_bytes()
    indices = np.asarray(original)
    assert planar(indices) == raw
    rgb = np.asarray(original.convert('RGB'), dtype=np.float32)
    background = restore_title_band(rgb)
    art = flash_over_title(gild(background, title_mask()), background)
    palette = Image.new('P', (1, 1))
    original_palette = original.getpalette()
    palette.putpalette(original_palette[:384] + original_palette[:3] * 128)
    quantized = Image.fromarray(np.rint(art).clip(0, 255).astype('uint8')).quantize(
        palette=palette, dither=Image.Dither.NONE
    )
    top, bottom = STRIPE
    compiled = indices.copy()
    repaired_band = np.asarray(quantized)[top:bottom]
    changed = (np.rint(art[top:bottom]) != rgb[top:bottom]).any(axis=2)
    compiled[top:bottom] = np.where(changed, np.where(repaired_band < 128, repaired_band, 0),
                                    indices[top:bottom])
    output = planar(compiled)
    for plane in range(7):
        begin = plane * 40960
        end = begin + 40960
        assert output[begin:begin + top * 80] == raw[begin:begin + top * 80]
        assert output[begin + bottom * 80:end] == raw[begin + bottom * 80:end]
    dest = WORK / 'intro-overlays-patched'
    (dest / 'TITLEPIC.BIN').write_bytes(output)
    preview = Image.fromarray(compiled)
    preview.putpalette(original_palette)
    preview.save(ASSETS / 'title-chinese-paletted.png')


if __name__ == '__main__':
    main()
