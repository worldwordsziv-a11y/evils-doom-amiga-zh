# 《邪恶末日》（Evil's Doom）Amiga HDD 简体中文技术测试补丁 v0.1.0-test

> **重要提示**
> - 本项目由 **GPT** 制作（计划由 GPT-6.2 Astra 制定，GPT/Codex 代理负责逆向、汇编、译文与验证）。
> - 当前为**技术测试版，不保证全程通关无问题**。部分后期章节前置剧情流程、黑山旧钢矿正常进入路线至最终首领自然结局、角色面板剩余少量图形标签以及 Amiga 实机硬件显示兼容性仍待进一步验证。
> - **版权声明**：本 Release 附件为纯二进制差分补丁（`EDPATCH1`），**不包含任何原版商业游戏文件、ROM 或模拟器**，使用前请自备原版 `EvilsDoom-AmigaHDD.zip`。

## 附件校验信息

- 文件名：`EvilsDoom-AmigaHDD-ZH-Patch-v0.1.0-test.zip`
- 文件大小：546,473 字节（约 534 KB）
- SHA-256：`995c425db45d73f7cea57e55c1221d991da04c6e08d5d910ff5cdcea9e8c902b`
- 基准原包：`EvilsDoom-AmigaHDD.zip`（SHA-256：`81bae80f22e96d561baf5e4686d9ac788c7d87e51dd65115764b28aeb4e26698`）

## 使用方法（仅需 Python 3，零第三方依赖）

解压 `EvilsDoom-AmigaHDD-ZH-Patch-v0.1.0-test.zip` 后，在补丁目录中执行：

```powershell
# 方式 A：从原版 ZIP 生成汉化版 ZIP
python apply_patch.py "path/to/EvilsDoom-AmigaHDD.zip" "EvilsDoom-AmigaHDD-ZH.zip"

# 方式 B：直接对已解压的原版 EvilsDoom 目录打补丁
python apply_patch.py "path/to/EvilsDoom" "path/to/EvilsDoom-ZH"
```

将输出文件解压到干净目录后，在 WinUAE（PAL AGA / 68020+ / 2 MiB Chip RAM + Fast RAM）按原 HDD 方式启动 `StartSaga!`。

## 主要变更摘要

- 覆盖 66 个目标文件：17 段开场字幕、14 段 AGA 隔行高清章节字幕、44 个城镇对话（1,249 条对白）、470 条城镇固定菜单/场景文本、120 条物品说明、地城五模块 535 条文本、46 种角色/队伍译名、22 种职业称号。
- 汉化封面金字大标题「邪恶末日」、诺亚岛地图、随身装备页「腰带」「背部」标签、结局开场叙事与末页、战败画面标题、施法图 `Runecasting` 与水下层提示图 `Secret`，附带中文《按键与符文.md》。
- 修复从地城读取城镇存档时的黑屏问题；存读档列表显示中文译名，同时保持磁盘原版 ASCII 存档兼容。
- 运行时比原版多申请 421 KiB 程序内存与 432 KiB Chip RAM。
