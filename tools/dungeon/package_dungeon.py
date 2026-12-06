from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack, unpack_from
from zipfile import ZIP_DEFLATED, ZipFile

from build_dungeon import DETAIL_ROLES, PARTY_NAMES, local_translations
from character_names import SAVED_PARTY_NAMES
from town.build_town import fixed_menu_translations


WORK = Path(__file__).resolve().parent
TOWN = WORK.parent/'town'
OUTPUT = WORK.parent.parent/'outputs/EvilsDoom-文字汉化测试补丁.zip'
ADDITION = 'EvilsDoom/OMD/IXZH.DAT'


def create():
    files = {
        f'EvilsDoom/{file.relative_to(TOWN/"patched").as_posix()}': file.read_bytes()
        for file in (TOWN/'patched').rglob('*') if file.is_file()
    }
    files.update({f'EvilsDoom/PRG/{file.name}': file.read_bytes()
                  for file in (WORK/'patched').glob('*') if file.is_file() and file.name!='IEXE.DAT'})
    files['EvilsDoom/OMD/IEXE.DAT'] = (WORK/'patched/IEXE.DAT').read_bytes()
    files['EvilsDoom/THEEND/ENDPIC.BIN'] = (WORK.parent/'ending-patched/ENDPIC.BIN').read_bytes()
    files['EvilsDoom/THEEND/TX1.MOD'] = (WORK.parent/'ending-patched/TX1.MOD').read_bytes()
    files['EvilsDoom/X/FAILED.BIN'] = (WORK.parent/'failure-patched/FAILED.BIN').read_bytes()
    files['EvilsDoom/PIC/NOYA'] = (WORK.parent/'map-patched/NOYA').read_bytes()
    files['EvilsDoom/DMD/UPINV.DAT'] = (WORK.parent/'equipment-patched/UPINV.DAT').read_bytes()
    for name in ('TxPre.bin', 'KredaTxt.bin', 'CopyShit.bin', 'OLYMPIA.BIN', 'TITLEPIC.BIN'):
        files[f'EvilsDoom/INT/{name}'] = (WORK.parent/'intro-overlays-patched'/name).read_bytes()
    references = WORK.parent/'references-patched'
    for name in ('Runecasting','Secret'):
        files[f'EvilsDoom/{name}'] = (references/name).read_bytes()
    names = tuple(sorted(files.keys()-{ADDITION}))
    template = (TOWN/'items-package/apply_patch.py').read_text(encoding='utf8')
    start = template.index('REPLACEMENTS = ')
    end = template.index('\n\n\ndef apply',start)
    installer = template[:start]+'REPLACEMENTS = '+repr(names)+template[end:]
    installer = installer.replace('城镇物品说明实机测试版','文字汉化测试版')
    allocation = unpack_from('>I',files['EvilsDoom/PRG/INT.DAT'],0xc5c)[0]
    extra_kib = (allocation-0x90800)//1024
    chip_allocation = unpack_from('>I',files['EvilsDoom/PRG/INT.DAT'],0xc42)[0]
    extra_chip_kib = (chip_allocation-0xb0800)//1024
    town_data = json.loads((WORK.parent/'interactive-sample.zh.json').read_text(encoding='utf8'))
    dialogue_count = sum(len(rows) for name,rows in town_data.items() if name.startswith('CT/'))
    item_count = len(town_data['OMD/IEXE.DAT'])
    menu_count = len(fixed_menu_translations())
    directory = (TOWN/'town_text.bin').read_bytes()[:4000]
    chapter_count = len((TOWN/'interludes.zh.txt').read_text(encoding='utf-8-sig').splitlines())
    scene_count = len({offset for offset, in iter_unpack('>I',directory) if offset}) - chapter_count
    dungeon_common = len(json.loads((WORK/'dungeon-common.zh.json').read_text(encoding='utf-8-sig')))
    dungeon_local = sum(len(rows) for rows in local_translations().values())
    readme = f'''# 《Evil’s Doom》文字汉化测试版

包含 17 段开场字幕、{chapter_count} 段章节字幕、{dialogue_count} 条城镇对白、{menu_count} 条固定菜单和存档提示、{scene_count} 条城镇菜单与场景正文、{item_count} 条物品说明、{dungeon_common} 条地城共用文本和 {dungeon_local} 条地城独有文本。物品说明同时用于城镇和地城。

城镇的队员选择菜单与地城队伍栏、角色详情页共用 {len(PARTY_NAMES)} 种原版姓名写法的译名，其中 {len(SAVED_PARTY_NAMES)} 种来自原包存档。原包 D 存档已实测城镇菜单姓名和金币单位。原包 H 存档已实测地城队伍名牌和角色详情页姓名。

角色详情页已接入 {len(DETAIL_ROLES)} 种原版职业称号写法。年龄标签左移一个字节宽，年龄和常态属性文字提高了对比度。物品名和说明统一使用「法术书」。

地城的随身装备页已汉化「腰带」和「背部」两个图形标签。

地城消息栏使用与队伍栏一致的角色译名。WinUAE 已从原包 H 档实测手动组合魔法地图和照明术、打开魔法地图、小键盘施放预存火球术，以及切换地城高低分辨率。

城镇背包、商店等界面的物品名称与地城共用译名。物品伤害栏中「击」「掷」「射」依次表示直接攻击、投掷和发射伤害。城镇和地城的物品重量都显示为千克。城镇物品属性页的食物能量显示为千焦，水量换算成克。

章节沿用开场原尺寸字模。14 段章节字幕均已在 WinUAE 的 PAL AGA 环境逐字播放并检查画面边界。泰坦杰尔、卢埃亚和密希尔城堡走游戏原本的首次过场。阿尔诺伊、骷髅角和失落军团城堡通过游戏地图重播。智慧岛、返回国王面前、贝尔库恩湖和黑山旧钢矿使用内存测试入口调用原版场景切换，仍待按剧情顺序验证其前置流程。

开场的「呈献」、厂牌副标、制作人员职务、版权与致谢已汉化。封面大标题为金字「邪恶末日」，上方的英文副标、OLYMPIA 厂牌与制作人员姓名沿用原版。开场旁白使用适合隔行显示的笔画，版权与致谢页采用选定的细字版式。

结局开头的叙事卡与末页均已汉化。通过测试入口启动了游戏自己的结局流程，在 WinUAE 播放开头叙事、三段动画和中文末页。

战败画面的原版标题已替换为「你们败了」，沿用原图的位平面格式与蓝色色阶。

诺亚岛地图的 9 个图形地名已汉化，原包 D 存档已实测打开和退出地图。

城镇和地城的存档列表会显示原包存档名及自动生成的默认名的中文译名。列表中的「旧游戏网」对应原包的 www.oldgames.sk。打开存读档列表时，磁盘上的存档目录内容保持原样。
在独立测试盘中实际输入英文档名并保存、读回，确认电脑记录的档名、队伍朝向、楼层和坐标都正确。

原包存档中的 46 种角色名称已纳入城镇显示词表，包括阿尔诺伊守卫斯蒂尔加、卢埃亚神父科万特和商人陈鲁。

已修复从地城读取城镇存档时的黑屏。在 WinUAE 中从原包 H 档「地城第2层」读取 P 档「最终存档」，确认正常进入阿尔诺伊村道并显示中文。

原包附带的施法图 Runecasting 和水下层提示图 Secret 已汉化，仍是 Amiga IFF 图像。补丁包另附《按键与符文.md》，译自原包的 GameKeys、GameKeys.readme 和 sorts.txt。

按原版方式使用英文口令和按键。WinUAE 已实测中文楼梯提示，N 取消，Y 进入上一层。存读档列表中的 Esc 对应原有取消键。角色面板等界面的剩余图形标签仍待处理。完整路线与硬件显示仍待验证。

## 安装

汉化所用原包 `EvilsDoom-AmigaHDD.zip` 的 SHA-256 为 `81bae80f22e96d561baf5e4686d9ac788c7d87e51dd65115764b28aeb4e26698`。

解压补丁后，在该目录运行以下命令。

```powershell
python apply_patch.py "path/to/EvilsDoom-AmigaHDD.zip" "EvilsDoom-ZH-文字汉化测试版.zip"
```

将生成的 ZIP 解压到新目录，按原 HDD 启动方式运行 StartSaga!。也可以将 patch_files/EvilsDoom 中的文件复制到原包的干净副本。运行时比原版多申请 {extra_kib} KiB 的程序内存和 {extra_chip_kib} KiB 的 Chip RAM。
'''
    with ZipFile(OUTPUT, 'w', compression=ZIP_DEFLATED) as release:
        release.writestr('README.md', readme.encode('utf8'))
        release.write(references/'按键与符文.md','按键与符文.md')
        release.writestr('apply_patch.py', installer.encode('utf8'))
        for name, data in sorted(files.items()):
            release.writestr('patch_files/'+name, data)
    print(OUTPUT.name, len(files), sha256(OUTPUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    create()
