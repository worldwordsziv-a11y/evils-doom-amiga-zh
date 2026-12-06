import json
import re
import sys
import time
from struct import pack, unpack_from

from native_item_smoke import cmd, fire, memory
from build_town import FIXTURES, WORK, encode, jump, omd_translations, town_characters, town_item_names
from build_town import fixed_menu_translations


def await_value(get_value, timeout, description):
    until = time.monotonic() + timeout
    while time.monotonic() < until:
        if value := get_value():
            return value
        time.sleep(0.25)
    raise RuntimeError(description)


def select_at(context, x, y):
    cmd(f'DBG W {context + 0x1d6:x} {(x - 66) // 2:04x}.W {(y - 38) // 2:04x}.W')
    time.sleep(.18)
    fire()


def find_town_program():
    result = cmd('DBG s 12345678000010ae0000def80000dee8 2d8000 2ef000 4')
    matches = re.findall(r'^ ([0-9A-F]{8})\s*$', result, re.M)
    return int(matches[0], 16) if len(matches) == 1 else 0


def load_pier_save(mapping, start_title):
    base = 0

    def initial_menu():
        nonlocal base
        base = base or find_town_program()
        if base and start_title in memory(base+0xdee8+0x1894, 3):
            return base
        row = cmd('DBG r').splitlines()
        if len(row) > 2 and row[-2].startswith('002c'):
            fire()
        return False

    base = await_value(initial_menu, 55, 'Cold title menu not reached')
    context = base + 0xdee8

    def title_is(text):
        return encode(text, mapping) in memory(context+0x1894, 3)

    select_at(context, 135, 437)
    await_value(lambda: title_is('-继续故事'), 12, 'Continue menu not reached')
    select_at(context, 135, 493)
    await_value(lambda: title_is('泰坦杰尔码头'), 20, 'D save did not open at the pier')
    time.sleep(2)
    return base


def dispatch_from_town(base, scene):
    # Run the original travel routine once from the idle loop. Restore the
    # loop before the call so the test never changes the game on disk.
    game_files = WORK.parent / 'dungeon/patched'
    program = (game_files / 'OUT.DAT').read_bytes()
    boot = (game_files / 'INT.DAT').read_bytes()
    reserved, = unpack_from('>I', boot, 0xc5c)
    scratch = (len(program) + 1) & ~1
    site = 0x7638
    original = program[site:site+6]
    assert original.hex() == '0839000e00df' and memory(base+site, 1).startswith(original)
    def scratch_bytes():
        return b''.join(memory(base+scratch+offset, 1) for offset in (0, 16, 32))

    span = scratch_bytes()
    assert len(span) == 48
    if any(span):
        assert span.startswith(bytes.fromhex('23fc0839000e') + pack('>I', base+site))
    stub = (
        pack('>HII', 0x23fc, int.from_bytes(original[:4], 'big'), base+site)
        + pack('>HHI', 0x33fc, int.from_bytes(original[4:], 'big'), base+site+4)
        + bytes.fromhex('48e7fffe')
        + pack('>HHI', 0x7000 | scene, 0x4eb9, base+0x21d8)
        + bytes.fromhex('4cdf7fff')
        + pack('>HI', 0x4ef9, base+site)
    )
    assert scratch + len(stub) <= reserved
    path = (WORK / 'chapter-transition-probe.bin').resolve()
    path.write_bytes(stub)
    cmd(f'DBG L {path.as_posix()} {base+scratch:x} {len(stub):x}')
    assert scratch_bytes().startswith(stub)
    code, offset = unpack_from('>HI', jump(scratch, site))
    cmd(f'DBG W {base+site:x} {code:04x}.W {offset:08x}.L')


def main():
    _, _, _, row, destination, scene, *blocks = sys.argv
    dispatch = '--dispatch' in blocks
    replay = dispatch or '--replay' in blocks
    cold = '--cold' in blocks
    blocks = [block for block in blocks if not block.startswith('--')]
    row, scene, *blocks = [int(value, 16) for value in (row, scene, *blocks)]
    meanings = omd_translations()
    drafts = json.loads((WORK.parent / 'interactive-sample.zh.json').read_text(encoding='utf8'))
    chars = town_characters(drafts, fixed_menu_translations(), meanings, town_item_names())
    mapping = {char: bytes((0x80 + i // 63, 0xbf + i % 63)) for i, char in enumerate(chars)}
    base = load_pier_save(mapping, encode(meanings['6d96'], mapping)) if cold else find_town_program()
    assert base
    context = base + 0xdee8
    directory = (WORK / 'town_text.bin').read_bytes()
    resident = base + (FIXTURES / 'PRG/OUT.DAT').read_bytes().index(directory)
    windows = {}
    for block in blocks:
        offset, = unpack_from('>I', directory, 4 * block)
        windows[block] = resident + offset, resident + directory.index(0, offset)

    if replay:
        # The normal first-visit code clears the sign on the background ID.
        # Re-arm just this destination in RAM, without saving the test state.
        background_slot = context + 0x2772 + 24 * scene + 0x10
        background = int.from_bytes(memory(background_slot, 1)[:2], 'big', signed=True)
        assert background != 0, (destination, background)
        if background > 0:
            cmd(f'DBG W {background_slot:x} {-background & 0xffff:04x}.W')

    if dispatch:
        dispatch_from_town(base, scene)
    else:
        select_at(context, 135, 409 + 28 * (row - 1))
    played = set()

    def completed():
        state = memory(context + 0x3a, 1)
        if len(state) < 6:
            return False
        cursor = int.from_bytes(state[2:6], 'big')
        for block, (first, last) in windows.items():
            if first <= cursor <= last and block not in played:
                print(f'Started subtitle block {block:02x}', flush=True)
                played.add(block)
        return cursor == windows[blocks[-1]][1] and not state[0]

    await_value(completed, 105, f'Subtitles did not complete at {destination}; saw {played}')
    assert played == set(blocks), (destination, played, blocks)
    cmd('DBG sc')
    print(f'Completed all subtitle blocks at {destination}', flush=True)

    titles = [encode(destination, mapping)]
    if destination == '阿尔诺伊村道':
        # The guard can immediately open a conversation on arrival.
        titles.append(encode('斯蒂尔加', mapping))
    acknowledged = set()

    def arrived():
        state = cmd('DBG r').splitlines()
        if len(state) < 2:
            return False
        pc = int(state[-2].split()[0], 16) - base
        # Both waits check the left button. The scene is ready after both.
        wait = {0x233c: 'chapter', 0x2344: 'chapter', 0x1b4c: 'scene', 0x1b54: 'scene'}.get(pc)
        if wait and wait not in acknowledged:
            acknowledged.add(wait)
            fire()
            return False
        if pc not in (0x7638, 0x7694, 0x7494, 0x749c, 0x74a0):
            return False
        title_buffer = memory(context + 0x1894, 3)
        in_scene = memory(context + 0x1ae8, 1)[:2] == scene.to_bytes(2, 'big')
        return in_scene and (dispatch or any(title in title_buffer for title in titles))

    await_value(arrived, 25, f'The game did not return to the {destination} scene')
    cmd('DBG sc')
    print(f'Verified normal play at {destination}', flush=True)


if __name__ == '__main__':
    main()
