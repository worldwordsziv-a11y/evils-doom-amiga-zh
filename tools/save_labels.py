from string import ascii_uppercase


SAVE_LABELS = {
    '-www.oldgames.sk':'-旧游戏网',
    '-DJ Actual 1':'-DJ当前进度 1', '-Dj Actual 2':'-DJ当前进度 2',
    '-Titangel':'-泰坦杰尔', '-Arnoy - Blacksmith':'-阿尔诺伊铁匠铺',
    '-Skeleton Cape':'-骷髅角', '-Level 10 Exit':'-第10层出口', '-Last':'-最终存档',
    **{f'-Dungeon {"level" if level in (2,4) else "Level"} {level}':f'-地城第{level}层'
       for level in range(2,10)},
    **{f'-Unnamed, game  {slot}':f'-未命名存档 {slot}' for slot in ascii_uppercase[:16]},
}

DUNGEON_SAVE_LABELS = SAVE_LABELS | {'-':'-（空档）'}
