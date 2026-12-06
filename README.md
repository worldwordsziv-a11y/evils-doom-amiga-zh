# 《邪恶末日》（Evil's Doom）Amiga HDD 简体中文技术测试汉化

[![Release](https://img.shields.io/github/v/release/worldwordsziv-a11y/evils-doom-amiga-zh?include_prereleases&style=flat-square)](https://github.com/worldwordsziv-a11y/evils-doom-amiga-zh/releases)
[![Status](https://img.shields.io/badge/Status-技术测试版%20(Tech%20Test)-orange?style=flat-square)](#重要声明与已知限制)
[![MadeBy](https://img.shields.io/badge/Made%20By-GPT%20(GPT--6.2%20Astra%20%2F%20Codex)-74AA9C?style=flat-square)](#重要声明与已知限制)
[![Target](https://img.shields.io/badge/Target-Evil's%20Doom%20Amiga%20AGA%20HDD-8A2BE2?style=flat-square)](#安装与使用普通玩家)
[![Engine](https://img.shields.io/badge/Engine-Motorola%2068020%20ASM%20%2B%20AGA%20Copper-0078D6?style=flat-square)](#技术架构)
[![License](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

> 经典 Amiga AGA 第一人称奇幻 RPG **《邪恶末日》（*Evil's Doom*, 1993–1996, Olympia Software）** 的简体中文汉化源码、译文与二进制差分补丁工程（*Simplified Chinese Localization & Motorola 68020 / AGA Interlaced Font Hook for Evil's Doom Amiga HDD*）。

> [!WARNING]
> **重要声明（请先阅读）**
> 1. **GPT 制作说明**：本项目由 **GPT** 制作（汉化计划由 **GPT-6.2 Astra** 制定，逆向分析、68020 汇编钩子、字库/位平面构建脚本、全量中文译文及 WinUAE 自动化验证由 **GPT / Codex 代理**实施完成）。
> 2. **技术测试版免责声明**：本版本为**技术测试版，不保证全程通关无问题**。虽然已在 WinUAE（PAL AGA / 68020）环境中完成开场、城镇、地城、存读档、跨场景读档、全部 14 段章节字幕及结局播放链等大量实测，但仍有部分后期流程与边角场景未经过自然顺序完整通关验证（详见下方[已知限制与待验证项](#重要声明与已知限制)）。
> 3. **版权声明**：本仓库及 GitHub Releases **不包含任何原版受版权保护的游戏代码、图像、动画、音频、Kickstart ROM 或 WinUAE 模拟器文件**。Release 仅分发原创安装脚本、中文速查文档、新增词表及零版权资产的 `EDPATCH1` 二进制差分补丁（约 534 KB），使用前请自备原版 `EvilsDoom-AmigaHDD.zip`。

---

## 📸 WinUAE PAL AGA 实机预览

| 开场中文主标题与版权致谢（`TITLEPIC.BIN`） | 开场动画航船隔行字幕（`INT.DAT`） |
| :---: | :---: |
| ![开场中文标题](docs/screenshots/01_title_screen.png) | ![开场航船字幕](docs/screenshots/02_intro_voyage.png) |

| AGA 高清隔行章节过场字幕（`chapter_hires.s`） | 诺亚岛中文地图与出行菜单（`PIC/NOYA`） |
| :---: | :---: |
| ![高清章节字幕](docs/screenshots/03_chapter_subtitles.png) | ![诺亚岛地图](docs/screenshots/04_noya_map.png) |

| 城镇酒馆对白与人物译名（`OUT.DAT` + `CT*`） | 城镇物品属性面板（重量/伤害/食物水量换算） |
| :---: | :---: |
| ![酒馆对白](docs/screenshots/05_tavern_dialogue.png) | ![城镇物品属性](docs/screenshots/06_town_item_stats.png) |

| 地城队伍中文名牌与施法发言（`dungeon_font.s`） | 地城武器详情与「击/掷/射」伤害缩写 |
| :---: | :---: |
| ![地城施法发言](docs/screenshots/07_dungeon_hud_spell.png) | ![地城武器详情](docs/screenshots/08_dungeon_item_inspect.png) |

| 地城随身装备页（「腰带」「背部」与角色详情） | 地城中文存读档列表（保持原版磁盘存档格式） |
| :---: | :---: |
| ![地城随身装备](docs/screenshots/09_dungeon_equipment.png) | ![地城读档列表](docs/screenshots/10_dungeon_load_list.png) |

| 结局末页中文画面（`THEEND/ENDPIC.BIN`） | 战败画面中文标题（`X/FAILED.BIN`） |
| :---: | :---: |
| ![结局末页](docs/screenshots/11_ending_card.png) | ![战败画面](docs/screenshots/12_game_over.png) |

---

## ✨ 当前汉化覆盖范围

本项目共覆盖 **66 个目标文件**（65 个原版文件差分修改 + 1 个新增中文字表 `OMD/IXZH.DAT`），主要覆盖内容如下：

| 模块 | 覆盖内容 | 实测状态 |
| :--- | :--- | :--- |
| **开场与封面** | 17 段开场逐字字幕（`PRG/INT.DAT`）、金字封面大标题「邪恶末日」（`INT/TITLEPIC.BIN`）、呈献/厂牌副标/制作人员职务/版权致谢页 | WinUAE 冷启动完整自然播放实测 |
| **章节过场** | 14 段章节过场字幕（通过 AGA 隔行高分辨率 Copper 列表复用开场原尺寸字模，同步叙事者头像刷新） | 14 段均在 PAL AGA 逐字播放并核对边界（其中 4 段后期章节为内存入口触发） |
| **城镇系统** | 44 个城镇 CT 对话文件（**1,249 条对白**）、**61 条**固定菜单与存档提示、**409 条**城镇菜单与场景正文、**120 条**物品说明、物品/角色属性面板、诺亚岛地图 **9 处**图形地名 | WinUAE 实测码头、酒馆、商店、城主府、地图、背包、角色选择与物品属性 |
| **地城五模块** | `BEL` / `CLL` / `IOW` / `MIN` / `MYT` 共 **291 条**共用文本 + **244 条**独有文本、**46 种**角色/队伍译名、**22 种**职业称号、随身装备页「腰带」「背部」标签、伤害「击/掷/射」与重量「千克」单位 | WinUAE 实测名牌、详情页、法术书、手动组合施法、高低分辨率切换、楼梯确认（Y/N） |
| **存读档与兼容** | 城镇与地城中文存读档列表（显示原包存档名与默认存档名译文，磁盘存档保持原版 ASCII 格式）、修复从地城读取城镇存档时的黑屏问题 | WinUAE 实测原包 H 档→P 档跨场景返回城镇、独立测试盘英文档名保存并读回 |
| **结局与战败** | 结局开场叙事卡（`THEEND/TX1.MOD`）、结局末页（`THEEND/ENDPIC.BIN`）、战败画面标题「你们败了」（`X/FAILED.BIN`） | WinUAE 内存入口触发原版结局完整播放链实测、战败位平面实测 |
| **附带参考资料** | 汉化原包 Amiga IFF 施法图 `Runecasting` 与水下层提示图 `Secret`，附带中文《[按键与符文](docs/controls-and-runes.md)》速查表 | FFmpeg IFF 独立解码核对通过 |

详细术语对照见 [translation/glossary.md](translation/glossary.md)，逐阶段实测与 68020 指令仿真记录见 [docs/verification.md](docs/verification.md)。

---

## ⚠️ 重要声明与已知限制

本项目作为 **GPT 制作的技术测试工程**，明确记录以下尚未完整验证或保留原样的部分，请玩家与开发者知悉：

1. **未做全程顺序通关测试**：
   - 智慧岛、返回国王面前、贝尔库恩湖、黑山旧钢矿 4 段后期章节过场通过内存测试入口调用原版场景切换验证，按剧情顺序游玩的前置触发流程尚未完整跑通。
   - 黑山旧钢矿（`MIN.dat`）正常进入路线、从 `MIN` 读取城镇存档返回，以及击败最终首领后自然触发结局的路线仍待完整通关验证。
   - 城镇对话中个别冷门分支（如 `CT28` 错误赠礼支线）尚未在实机游玩中逐一跑通。
2. **保留原版按键与英文输入**：
   - 游戏内口令输入、存档命名（如 `QA STAIR`）以及交互按键（如楼梯确认 `Y`/`N`、取消 `Esc`、魔法地图 `M` 等）均维持原版英文字符与按键逻辑，以保证与原版存档及攻略完全兼容。
3. **少量剩余图形标签**：
   - 封面顶部英文副标、`OLYMPIA` 厂牌及制作人员姓名保留原样；角色面板等界面的少量剩余图形标签仍待后续处理。
4. **运行环境与内存要求**：
   - 所有实机验证均基于 **WinUAE（PAL AGA / 68020 / 2 MiB Chip RAM）**，尚未在真实 Amiga 1200/4000 硬件上实测。
   - 相比原版，运行汉化版需额外申请 **421 KiB** 程序内存和 **432 KiB** Chip RAM，请确保模拟器配置有足够的内存空间。

---

## 🚀 安装与使用（普通玩家）

### 1. 准备原版游戏包与差分补丁
- 自备原版 `EvilsDoom-AmigaHDD.zip`（基准 SHA-256：`81bae80f22e96d561baf5e4686d9ac788c7d87e51dd65115764b28aeb4e26698`）。
- 前往本仓库 [Releases 页面](https://github.com/worldwordsziv-a11y/evils-doom-amiga-zh/releases) 下载最新技术测试补丁包 `EvilsDoom-AmigaHDD-ZH-Patch-v0.1.0-test.zip` 并解压。
- 确保本机已安装 Python 3（**无需安装任何第三方 Python 库**）。

### 2. 一键应用差分补丁
在解压后的补丁目录中运行以下任一命令：

```powershell
# 方式 A：直接从原版 ZIP 生成汉化版 ZIP
python apply_patch.py "path/to/EvilsDoom-AmigaHDD.zip" "EvilsDoom-AmigaHDD-ZH.zip"

# 方式 B：直接对已解压的原版 EvilsDoom 目录打补丁
python apply_patch.py "path/to/EvilsDoom" "path/to/EvilsDoom-ZH"
```

安装脚本会自动对全部 65 个原版源文件及 66 个重建目标文件执行 SHA-256 完整性校验。

### 3. 在 WinUAE 中启动
1. 将生成的 `EvilsDoom-AmigaHDD-ZH.zip` 解压至干净目录（或使用方式 B 生成的目录）。
2. 在 WinUAE 中配置 **Amiga 1200（PAL AGA / 68020+ / 2 MiB Chip RAM + Fast RAM）**，按原 HDD 启动方式挂载目录并运行 `StartSaga!`。
3. 地城操作按键、16 个符文及 17 组法术组合可随时查阅补丁内附带的 [docs/controls-and-runes.md](docs/controls-and-runes.md)。

---

## 🧩 技术架构

- **Motorola 68020 原生中文渲染钩子**：
  - `src/m68k/town_font.s`：扩展 `OUT.DAT` 文本路由与双字节中文字库渲染，保留原版 Blitter 错位阴影合成通道，统一接管城镇对话、菜单、人物标题、物品与角色面板及存读档名转换。
  - `src/m68k/chapter_hires.s`：在原版低分辨率章节流程中通过动态分配 432 KiB Chip RAM 与双场 Copper 列表，切换到 AGA 隔行高分辨率显示，使 14 段章节过场复用开场原尺寸 24×48 字模并保持叙事者头像实时同步。
  - `src/m68k/dungeon_font.s`：为五大地城模块（`BEL` / `CLL` / `IOW` / `MIN` / `MYT`）提供共享的双字节中文大/小字库渲染、18 行队伍名牌表、22 种职业称号表、存读档列表译名，并修复从地城读取城镇存档时覆盖汉化扩展区的黑屏缺陷。
- **位平面与 IFF 无损重编码**：
  - 对 7/8 位平面裸图（`TITLEPIC.BIN`、`ENDPIC.BIN`、`FAILED.BIN`、`OLYMPIA.BIN`、`UPINV.DAT`、`TX1.MOD` 等）与 Amiga IFF ILBM 压缩图像（`PIC/NOYA`、`Runecasting`、`Secret`）分别编写位平面编解码与局部重绘脚本，严格复用原调色板与压缩结构。
- **零版权二进制差分格式（`EDPATCH1`）**：
  - `tools/pack_delta_release.py` 与 `tools/apply_patch.py` 实现纯 Python 标准库的 XOR / 块匹配差分编码与全文件 SHA-256 校验，将 66 个变更文件压缩为约 534 KB 的零版权资产差分补丁。

---

## 📂 仓库目录结构

```text
evils-doom-amiga-zh/
├── README.md                          # 项目说明与免责声明
├── CHANGELOG.md                       # 更新日志
├── LICENSE                            # 本项目原创代码与译文许可（MIT）
├── THIRD_PARTY_LICENSES.md            # 第三方工具、字体与原版版权声明
├── docs/
│   ├── plan.md                        # 汉化计划（GPT-6.2 Astra 制定）
│   ├── verification.md                # 全阶段 WinUAE 实机与 68020 仿真验证记录
│   ├── controls-and-runes.md          # 地城按键、16 符文与 17 组法术中文速查表
│   └── screenshots/                   # 12 张 WinUAE PAL AGA 实机验证截图
├── src/
│   └── m68k/
│       ├── town_font.s                # 城镇 68020 字库与文本/菜单钩子（vasm 语法）
│       ├── chapter_hires.s            # 章节 AGA 隔行高清字幕与 Copper 钩子
│       └── dungeon_font.s             # 地城五模块 68020 字库、名牌与读档钩子
├── translation/
│   ├── glossary.md                    # 全作统一中文术语表
│   ├── intro.zh.json                  # 17 段开场字幕译文
│   ├── ending-card.zh.json            # 结局末页译文
│   ├── interactive-sample.zh.json     # 44 个城镇 CT 对话与 120 条物品说明译文
│   ├── town/                          # 城镇固定菜单、14 段章节字幕与分模块对白译稿
│   └── dungeon/                       # 地城共用文本、五模块独有文本与文本表译稿
├── tools/
│   ├── apply_patch.py                 # 零依赖 Python 3 差分补丁安装器（EDPATCH1）
│   ├── pack_delta_release.py          # 零版权二进制差分补丁包生成器与自检脚本
│   ├── bitmap_standard.py             # 中文字形光栅化与隔行笔画保持标准
│   ├── character_names.py             # 46 种角色/队伍译名表
│   ├── save_labels.py                 # 城镇/地城存档名译表
│   ├── build_*.py / ending.py         # 开场、标题、地图、装备页、战败、结局与参考图构建脚本
│   ├── town/                          # 城镇构建脚本与 68020 仿真/完整性校验脚本
│   └── dungeon/                       # 地城提取、构建、汇编编译与 Unicorn 68020 回归测试
└── releases/
    └── RELEASE_NOTES_v0.1.0-test.md   # Release 说明文档（zip 附件通过 GitHub Releases 分发）
```

---

## 🛠️ 开发者说明

如需自行研究源码或重新编译汇编/验证脚本，可参考以下工具链依赖：
- **Python 3.10+**：核心依赖 `Pillow`；标题与位平面合成脚本需 `numpy`、`opencv-python`；68020 指令级单元测试需 `unicorn`。
- **vasm（`vasmm68k_mot`）**：用于汇编 `src/m68k/*.s`，可通过环境变量 `VASM_M68K` 指定可执行文件路径。
- **系统字体**：字形光栅化默认读取 Windows 系统字体 `simhei.ttf` 与 `STKAITI.TTF`，可通过 `SIMHEI_FONT` / `STKAITI_FONT` 环境变量覆盖。
- **原版素材目录**：构建与校验脚本需指向您自备的原版解压目录 `EvilsDoom/`（通过 `EVILSDOOM_ORIG_DIR` 环境变量指定）。

---

## 🙏 致谢与许可

- **原版游戏**：*Evil's Doom*（1993–1996, Amiga AGA）© Olympia Entertainment / Olympia Software。
- **AI 制作说明**：本项目计划、逆向工程、68020 汇编实现、译文及自动化测试由 **GPT**（GPT-6.2 Astra / Codex）完成。
- **工具链致谢**：vasm、WinUAE、Unicorn Engine、Pillow、NumPy、OpenCV。
- 完整版权与许可详情请参见 [LICENSE](LICENSE) 与 [THIRD_PARTY_LICENSES.md](THIRD_PARTY_LICENSES.md)。
