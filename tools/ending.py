from pathlib import Path
from struct import unpack_from

from PIL import Image


WORK = Path(__file__).resolve().parent
SOURCE = WORK / 'original/EvilsDoom/THEEND'


def chunks(data, start, stop):
    while start < stop:
        kind, size = unpack_from('>4sI', data, start)
        begin = start + 8
        end = begin + size
        assert end <= stop, (kind, begin, end, stop)
        yield kind, data[begin:end]
        start = end + (size & 1)
    assert start == stop


def unpack_body(source, row_bytes, height, depth):
    position = 0
    output = bytearray()
    for _ in range(height * depth):
        row = bytearray()
        while len(row) < row_bytes:
            count = source[position]
            position += 1
            if count < 128:
                count += 1
                row.extend(source[position:position + count])
                position += count
            elif count > 128:
                row.extend(source[position:position + 1] * (257 - count))
                position += 1
        assert len(row) == row_bytes
        output.extend(row)
    assert source[position:] in (b'', b'\0'), (position, len(source), source[position:])
    return output


def pack_row(row):
    assert 0 < len(row) <= 128
    output = bytearray()
    literals = bytearray()
    start = 0
    while start < len(row):
        end = start+1
        while end < len(row) and row[start] == row[end]:
            end += 1
        if end-start >= 3:
            if literals:
                output.extend(bytes([len(literals)-1])+literals)
                literals.clear()
            output.extend((257-end+start,row[start]))
        else:
            literals.extend(row[start:end])
        start = end
    if literals:
        output.extend(bytes([len(literals)-1])+literals)
    return output


def apply_delta(delta, image, row_bytes, height, depth):
    stride = row_bytes * depth
    for plane, position in enumerate(unpack_from(f'>{depth}I', delta)):
        if position == 0:
            continue
        for column in range(row_bytes):
            target = plane * row_bytes + column
            end = target + height * stride
            operations = delta[position]
            position += 1
            for _ in range(operations):
                op = delta[position]
                position += 1
                if op == 0:
                    count, value = delta[position:position + 2]
                    position += 2
                    block = bytes([value]) * count
                elif op < 128:
                    target += op * stride
                    assert target <= end
                    continue
                else:
                    count = op & 0x7f
                    block = delta[position:position + count]
                    position += count
                stop = target + count * stride
                assert stop <= end
                image[target:stop:stride] = block
                target = stop


def decode_pixels(planes, width, height, palette):
    indices = bytes(sum(bool(value & bit) << plane for plane, value in enumerate(column))
                    for column in zip(*planes) for bit in (128, 64, 32, 16, 8, 4, 2, 1))
    assert len(indices) == width * height
    image = Image.frombytes('P', (width, height), indices)
    image.putpalette(palette)
    return image


def animation_frames(name):
    data = (SOURCE / name).read_bytes()
    kind, size = unpack_from('>4sI', data)
    assert kind == b'FORM' and data[8:12] == b'ANIM' and size + 8 == len(data)
    for number, (kind, frame) in enumerate(chunks(data, 12, len(data))):
        assert kind == b'FORM' and frame[:4] == b'ILBM'
        parts = dict(chunks(frame, 4, len(frame)))
        if not number:
            width, height = unpack_from('>HH', parts[b'BMHD'])
            depth, masking, compression = parts[b'BMHD'][8:11]
            assert (width, height, depth, masking, compression) == (320, 256, 8, 0, 1)
            row_bytes = width // 8
            stride = row_bytes * depth
            first = unpack_body(parts[b'BODY'], row_bytes, height, depth)
            frames = (first, first.copy())
        else:
            assert parts[b'ANHD'][0] == 5 and parts[b'ANHD'][18] == 0
            apply_delta(parts[b'DLTA'], frames[number & 1], row_bytes, height, depth)
        if b'CMAP' in parts:
            palette = parts[b'CMAP']
        canvas = frames[number & 1]
        planes = [b''.join(canvas[base + plane * row_bytes:base + (plane + 1) * row_bytes]
                           for base in range(0, len(canvas), stride)) for plane in range(depth)]
        yield decode_pixels(planes, width, height, palette)


def ending_card():
    player = (SOURCE / 'ENDPIC.MOD').read_bytes()
    source = (SOURCE / 'ENDPIC.BIN').read_bytes()
    palette = []
    for bank in range(8):
        for color in range(32):
            offset = bank * 264 + color * 4
            upper_reg, upper = unpack_from('>HH', player, 0x15e + offset)
            lower_reg, lower = unpack_from('>HH', player, 0x1e2 + offset)
            assert upper_reg == lower_reg == 0x180 + color * 2
            palette.extend(((upper >> shift) & 15) * 16 + ((lower >> shift) & 15)
                           for shift in (8, 4, 0))
    plane_size = 640 * 512 // 8
    assert len(source) == plane_size * 8
    planes = [source[i:i + plane_size] for i in range(0, len(source), plane_size)]
    return decode_pixels(planes, 640, 512, palette)


if __name__ == '__main__':
    output = WORK / 'emu/ending-assets'
    output.mkdir(exist_ok=True)
    ending_card().save(output / 'ending-original.png')
    for index in (1, 2, 3):
        name = f'ANIMACIJA{index}'
        frames = list(animation_frames(name))
        sheet = Image.new('RGB', (5 * 160, (len(frames) + 4) // 5 * 128))
        for number, frame in enumerate(frames):
            sheet.paste(frame.convert('RGB').resize((160, 128)), (number % 5 * 160, number // 5 * 128))
        sheet.save(output / f'{name}.png')
        print(f'{name}: {len(frames)} frames')
