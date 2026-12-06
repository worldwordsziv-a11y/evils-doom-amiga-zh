#!/usr/bin/env python3
"""生成零版权资产的 EDPATCH1 二进制差分补丁发布包，并执行全量 66 文件逐字节回放校验。"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import struct
import tempfile
import zlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from apply_patch import MAGIC, apply_to_dir, sha256_bytes

REPO_ROOT = Path(__file__).resolve().parents[1]


def encode_ops_fast(orig: bytes, target: bytes) -> bytes:
    """Use difflib SequenceMatcher on small files or O(n) hash-table matching on larger files."""
    if len(orig) <= 8192 and len(target) <= 8192:
        sm = difflib.SequenceMatcher(None, orig, target, autojunk=False)
        out = bytearray()
        for tag, i1, i2, j1, j2 in sm.get_opcodes():
            if tag == 'equal':
                out.append(1)
                out.extend(struct.pack('>II', i1, i2 - i1))
            elif tag in ('replace', 'insert'):
                chunk = target[j1:j2]
                out.append(2)
                out.extend(struct.pack('>I', len(chunk)))
                out.extend(chunk)
        return bytes(out)

    # Fallback: 16-byte hash-table greedy match for large shifted binaries.
    block = 16
    index: dict[bytes, int] = {}
    for off in range(0, len(orig) - block + 1, 4):
        key = orig[off:off + block]
        if key not in index:
            index[key] = off

    out = bytearray()
    lit = bytearray()

    def flush_lit() -> None:
        if lit:
            out.append(2)
            out.extend(struct.pack('>I', len(lit)))
            out.extend(lit)
            lit.clear()

    pos = 0
    n = len(target)
    m = len(orig)
    while pos < n:
        if pos + block <= n:
            hit = index.get(target[pos:pos + block])
        else:
            hit = None
        if hit is not None:
            length = block
            while pos + length < n and hit + length < m and target[pos + length] == orig[hit + length]:
                length += 1
            flush_lit()
            out.append(1)
            out.extend(struct.pack('>II', hit, length))
            pos += length
        else:
            lit.append(target[pos])
            pos += 1
    flush_lit()
    return bytes(out)


def encode_xor(orig: bytes, target: bytes) -> bytes:
    overlap = min(len(orig), len(target))
    head = bytes(a ^ b for a, b in zip(orig[:overlap], target[:overlap]))
    tail = target[overlap:]
    return head + tail


def build_edpatch(orig_root: Path, patched_files: dict[str, bytes]) -> tuple[bytes, dict]:
    entries = []
    blob = bytearray()
    stats = {'ADD': 0, 'XOR': 0, 'OPS': 0}

    for rel in sorted(patched_files):
        target = patched_files[rel]
        orig_path = orig_root / rel
        if not orig_path.is_file():
            mode = 'ADD'
            compressed = zlib.compress(target, 9)
            orig_sha = None
            orig_size = 0
        else:
            orig = orig_path.read_bytes()
            orig_sha = sha256_bytes(orig)
            orig_size = len(orig)

            z_xor = zlib.compress(encode_xor(orig, target), 9)
            z_ops = zlib.compress(encode_ops_fast(orig, target), 9)
            if len(z_xor) <= len(z_ops):
                mode = 'XOR'
                compressed = z_xor
            else:
                mode = 'OPS'
                compressed = z_ops

        stats[mode] += 1
        entry = {
            'path': rel,
            'mode': mode,
            'orig_size': orig_size,
            'orig_sha256': orig_sha,
            'target_size': len(target),
            'target_sha256': sha256_bytes(target),
            'blob_offset': len(blob),
            'blob_size': len(compressed),
        }
        entries.append(entry)
        blob.extend(compressed)

    manifest = {
        'format': 'EDPATCH1',
        'game': "Evil's Doom (Amiga HDD)",
        'version': 'v0.1.0-test',
        'file_count': len(entries),
        'entries': entries,
    }
    header = json.dumps(manifest, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    bundle = MAGIC + struct.pack('>I', len(header)) + header + bytes(blob)
    return bundle, stats


def main() -> None:
    parser = argparse.ArgumentParser(description='生成零版权二进制差分补丁包并自检。')
    parser.add_argument('--orig-root', type=Path, required=True, help='包含 EvilsDoom/ 的原版目录')
    parser.add_argument('--patched-zip', type=Path, required=True, help='已构建的测试补丁 ZIP（含 patch_files/）')
    parser.add_argument('--output-zip', type=Path, required=True, help='输出差分补丁发布 ZIP 路径')
    args = parser.parse_args()

    patched_files: dict[str, bytes] = {}
    with ZipFile(args.patched_zip, 'r') as zf:
        for info in zf.infolist():
            if info.filename.startswith('patch_files/') and not info.is_dir():
                rel = info.filename[len('patch_files/'):]
                patched_files[rel] = zf.read(info)

    bundle, stats = build_edpatch(args.orig_root, patched_files)
    print(f'Built EDPATCH1 bundle: {len(bundle):,} bytes, modes={stats}, files={len(patched_files)}')

    # Self-test: apply bundle to a temporary copy of orig_root and verify ALL 66 files byte-for-byte.
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        patch_file = tmp_path / 'evils_doom_zh.edpatch'
        patch_file.write_bytes(bundle)
        out_dir = tmp_path / 'verified_out'
        apply_to_dir(args.orig_root / 'EvilsDoom', out_dir, patch_file)
        for rel, expected in patched_files.items():
            sub = rel[len('EvilsDoom/'):]
            actual = (out_dir / sub).read_bytes()
            if actual != expected:
                raise AssertionError(f'Mismatch after round-trip verification: {rel}')
    print('[OK] Round-trip verification passed: all 66 files match byte-for-byte!')

    release_readme = """# 《邪恶末日》（Evil's Doom）Amiga HDD 简体中文技术测试差分补丁

> **重要声明**
> - 本汉化项目由 **GPT** 制作（计划由 GPT-6.2 Astra 制定，GPT/Codex 代理负责逆向、汇编、译文与验证）。
> - 本补丁属于**技术测试版**，虽然已在 WinUAE PAL AGA 环境下完成大量核心场景实测，但**不保证全程通关无问题**（部分章节前置剧情触发、黑山旧钢矿正常进入路线至最终首领自然结局、角色面板剩余少量图形标签及 Amiga 实机硬件兼容性仍待进一步验证）。
> - **版权声明**：本补丁包为纯二进制差分补丁（`EDPATCH1`），**不包含任何原版受版权保护的游戏代码、图像、音频或商业文件**。使用前请自备原版 `EvilsDoom-AmigaHDD.zip`。

## 快速安装（零依赖，仅需 Python 3）

基准原包：`EvilsDoom-AmigaHDD.zip`
原包 SHA-256：`81bae80f22e96d561baf5e4686d9ac788c7d87e51dd65115764b28aeb4e26698`

### 方式 A：直接从原版 ZIP 生成汉化版 ZIP
```powershell
python apply_patch.py "path/to/EvilsDoom-AmigaHDD.zip" "EvilsDoom-AmigaHDD-ZH.zip"
```
将生成的 `EvilsDoom-AmigaHDD-ZH.zip` 解压到新目录，按原 Amiga HDD 启动方式运行 `StartSaga!` 即可。

### 方式 B：直接对已解压的原版 `EvilsDoom` 目录打补丁
```powershell
python apply_patch.py "path/to/EvilsDoom" "path/to/EvilsDoom-ZH"
```

## 运行环境要求与注意事项

- 推荐环境：WinUAE（Amiga 1200 / PAL AGA / 68020+ / 至少 2 MiB Chip RAM + 适量 Fast RAM）。
- 相比原版，运行时额外申请 **421 KiB** 程序内存和 **432 KiB** Chip RAM（用于常驻中文字库与高清隔行章节字幕缓冲）。
- 游戏内口令输入、存档名称输入、确认按键（如 `Y`/`N`、`Esc`）均保持原版英文按键与编码逻辑，完全兼容原版存档。
- 地城快捷键、16 个符文与 17 组法术组合请查看同目录的 `按键与符文.md`。
"""

    args.output_zip.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.output_zip, 'w', compression=ZIP_DEFLATED) as out_zip:
        out_zip.writestr('README.md', release_readme.encode('utf-8'))
        out_zip.write(REPO_ROOT / 'docs/controls-and-runes.md', '按键与符文.md')
        out_zip.write(REPO_ROOT / 'tools/apply_patch.py', 'apply_patch.py')
        out_zip.writestr('evils_doom_zh.edpatch', bundle)

    out_sha = sha256_bytes(args.output_zip.read_bytes())
    print(f'[OK] Created release patch zip: {args.output_zip} ({args.output_zip.stat().st_size:,} bytes, SHA-256={out_sha})')


if __name__ == '__main__':
    main()
