# Third-Party Licenses & Attributions

## 1. Original Game Copyright Disclaimer
- *Evil's Doom* (Amiga AGA, 1993–1996) is © Olympia Entertainment / Olympia Software.
- **No copyrighted retail game code, graphics, animations, audio, Kickstart ROMs, or WinUAE binaries are distributed in this repository or its GitHub Releases.**
- The GitHub Release archive distributes only original authored scripts/documentation, the newly authored `IXZH.DAT` Chinese item-description table, and a compact `EDPATCH1` binary delta patch applied locally to the user's own copy of `EvilsDoom-AmigaHDD.zip` (SHA-256: `81bae80f22e96d561baf5e4686d9ac788c7d87e51dd65115764b28aeb4e26698`).

## 2. Fonts Used During Offline Bitmap Generation
- Bitmap font atlases and localized title/card graphics were rasterized offline during build using standard Windows system fonts (`SimHei` / `STKaiti`), which are **not** bundled or redistributed in this repository.
- Developers rebuilding from source can point `SIMHEI_FONT` and `STKAITI_FONT` environment variables to any compatible CJK TrueType font on their system.

## 3. Build, Emulation & Verification Toolchain
- **vasm** (`vasmm68k_mot`, Motorola 68020 assembler): http://sun.hasenbraten.de/vasm/
- **WinUAE** (Amiga emulator, GPLv2): https://www.winuae.net/
- **Unicorn Engine** (m68k CPU emulator, GPLv2): https://www.unicorn-engine.org/
- **Pillow** (HPND/MIT-CMU), **NumPy** (BSD), **OpenCV** (Apache 2.0): used strictly as offline Python build and verification tools.

## 4. AI-Assisted Authorship Notice
- This localization project (plan, reverse engineering, 68020 assembly hooks, translation scripts, and verification pipeline) was created using **GPT** (plan authored by GPT-6.2 Astra; implementation and verification carried out by GPT/Codex agents).
- Offered strictly as a **technical test release** with no guarantee of a bug-free full playthrough.
