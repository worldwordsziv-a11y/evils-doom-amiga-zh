import os
from dataclasses import dataclass
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFont

FONT_FILE = os.environ.get('SIMHEI_FONT', 'C:/Windows/Fonts/simhei.ttf')
SOURCE_THRESHOLD = 96
INK_THRESHOLD = 148
LOW_PUNCTUATION = '，。、：；'


@dataclass(frozen=True)
class Profile:
    width: int
    height: int
    face_size: int
    ink_width: int
    ink_height: int
    vertical_origin: int
    alignment_height: int
    low_punctuation_baseline: int
    ink_threshold: int = INK_THRESHOLD


TOWN = Profile(16, 25, 21, 15, 19, 0, 25, 19)
INTRO = Profile(24, 48, 28, 22, 24, 8, 25, 27)
ANIMATION_MASK_WIDTH = 48


@lru_cache
def load_font(size):
    return ImageFont.truetype(FONT_FILE, size)


def glyph(character, profile):
    sample = Image.new('L', (64, 64))
    ImageDraw.Draw(sample).text((8, 8), character, anchor='lt',
                                font=load_font(profile.face_size), fill=255)
    bounds = sample.point(lambda value: 255 if value >= SOURCE_THRESHOLD else 0).getbbox()
    if bounds is None:
        raise ValueError(f'Missing glyph: {character}')
    stamp = sample.crop(bounds)
    width = min(profile.ink_width, stamp.width)
    height = min(profile.ink_height, stamp.height)
    if character in LOW_PUNCTUATION:
        height = min(height, profile.low_punctuation_baseline)
    if stamp.size != (width, height):
        stamp = stamp.resize((width, height), Image.Resampling.LANCZOS)
    stamp = stamp.point(lambda value: 255 if value >= profile.ink_threshold else 0).convert('1')
    if stamp.getbbox() is None:
        raise ValueError(f'Missing ink after sampling: {character}')
    x = (profile.width - stamp.width) // 2
    if character in LOW_PUNCTUATION:
        y = profile.low_punctuation_baseline - stamp.height
    else:
        y = profile.vertical_origin + (profile.alignment_height - stamp.height) // 2
    assert 0 <= x < x + stamp.width <= profile.width
    assert 0 <= y < y + stamp.height <= profile.height
    output = Image.new('1', (profile.width, profile.height))
    output.paste(stamp, (x, y))
    return output


def animation_glyph(character):
    """The original opening renderer reads three 16-bit words per row."""
    mask = Image.new('1', (ANIMATION_MASK_WIDTH, INTRO.height))
    mask.paste(glyph(character, INTRO), (0, 0))
    return mask


def preserve_interlaced_strokes(mask):
    """Put every stroke in both fields while keeping the original pixel width."""
    assert mask.mode == '1'
    result = Image.new('1', mask.size)
    for y in range(0, mask.height, 2):
        first = mask.crop((0, y, mask.width, y + 1))
        if y + 1 < mask.height:
            second = mask.crop((0, y + 1, mask.width, y + 2))
            first = ImageChops.logical_or(first, second)
            result.paste(first, (0, y + 1))
        result.paste(first, (0, y))
    return result
