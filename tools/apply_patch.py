#!/usr/bin/env python3
"""《邪恶末日》(Evil's Doom) Amiga HDD 简体中文技术测试补丁安装器 (EDPATCH1).

零第三方依赖，仅使用 Python 3 标准库。
支持两种使用方式：
  1. 原版 ZIP -> 汉化版 ZIP:
     python apply_patch.py EvilsDoom-AmigaHDD.zip EvilsDoom-AmigaHDD-ZH.zip
  2. 原版解压目录 -> 汉化版目录:
     python apply_patch.py path/to/EvilsDoom path/to/EvilsDoom-ZH
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import struct
import sys
import zlib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

MAGIC = b'EDPATCH1'
ORIGINAL_ZIP_SHA256 = '81bae80f22e96d561baf5e4686d9ac788c7d87e51dd65115764b28aeb4e26698'


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_patch_bundle(patch_path: Path) -> tuple[dict, bytes]:
    raw = patch_path.read_bytes()
    if len(raw) < 12 or raw[:8] != MAGIC:
        raise ValueError(f'无效的差分补丁文件格式：{patch_path}')
    header_len = struct.unpack_from('>I', raw, 8)[0]
    manifest = json.loads(raw[12:12 + header_len].decode('utf-8'))
    blob = raw[12 + header_len:]
    return manifest, blob


def apply_ops(orig: bytes, ops_stream: bytes) -> bytes:
    out = bytearray()
    pos = 0
    total = len(ops_stream)
    while pos < total:
        op = ops_stream[pos]
        pos += 1
        if op == 1:  # COPY from orig
            offset, length = struct.unpack_from('>II', ops_stream, pos)
            pos += 8
            out.extend(orig[offset:offset + length])
        elif op == 2:  # INSERT literal bytes
            length = struct.unpack_from('>I', ops_stream, pos)[0]
            pos += 4
            out.extend(ops_stream[pos:pos + length])
            pos += length
        else:
            raise ValueError(f'未知差分指令：{op:#x}')
    return bytes(out)


def reconstruct_file(entry: dict, orig_data: bytes | None, payload: bytes) -> bytes:
    mode = entry['mode']
    data = zlib.decompress(payload)
    if mode == 'ADD':
        result = data
    elif mode == 'XOR':
        if orig_data is None:
            raise ValueError(f'缺少原版文件：{entry["path"]}')
        if sha256_bytes(orig_data) != entry['orig_sha256']:
            raise ValueError(f'原版文件哈希不匹配：{entry["path"]}')
        target_len = entry['target_size']
        overlap = min(len(orig_data), target_len)
        head = bytes(a ^ b for a, b in zip(orig_data[:overlap], data[:overlap]))
        tail = data[overlap:target_len]
        result = head + tail
    elif mode == 'OPS':
        if orig_data is None:
            raise ValueError(f'缺少原版文件：{entry["path"]}')
        if sha256_bytes(orig_data) != entry['orig_sha256']:
            raise ValueError(f'原版文件哈希不匹配：{entry["path"]}')
        result = apply_ops(orig_data, data)
    else:
        raise ValueError(f'未知补丁模式：{mode}')

    if len(result) != entry['target_size'] or sha256_bytes(result) != entry['target_sha256']:
        raise ValueError(f'重建文件校验失败：{entry["path"]}')
    return result


def build_patched_files(manifest: dict, blob: bytes, read_orig) -> dict[str, bytes]:
    reconstructed: dict[str, bytes] = {}
    for entry in manifest['entries']:
        rel = entry['path']
        offset = entry['blob_offset']
        size = entry['blob_size']
        payload = blob[offset:offset + size]
        orig_data = None if entry['mode'] == 'ADD' else read_orig(rel)
        reconstructed[rel] = reconstruct_file(entry, orig_data, payload)
    return reconstructed


def apply_to_zip(source_zip: Path, dest_zip: Path, patch_file: Path, skip_zip_hash: bool = False) -> None:
    if dest_zip.exists():
        raise FileExistsError(f'输出文件已存在，请先删除或更换路径：{dest_zip}')

    if not skip_zip_hash:
        actual_hash = sha256_bytes(source_zip.read_bytes())
        if actual_hash != ORIGINAL_ZIP_SHA256:
            print(
                f'[提示] 原包 ZIP 整体 SHA-256 ({actual_hash}) 与基准值不同，'
                '将继续逐文件校验全部 65 个待修改原版文件……',
                file=sys.stderr,
            )

    manifest, blob = load_patch_bundle(patch_file)
    with ZipFile(source_zip, 'r') as original:
        if original.testzip() is not None:
            raise ValueError('原版 ZIP 内部 CRC 校验失败，请检查原包完整性。')
        names = set(original.namelist())

        def read_orig(rel: str) -> bytes:
            if rel not in names:
                raise FileNotFoundError(f'原版 ZIP 中缺少文件：{rel}')
            return original.read(rel)

        patched_map = build_patched_files(manifest, blob, read_orig)
        added_names = [e['path'] for e in manifest['entries'] if e['mode'] == 'ADD']

        with ZipFile(dest_zip, 'w', compression=ZIP_DEFLATED) as out_zip:
            out_zip.comment = original.comment
            for member in original.infolist():
                if member.filename in patched_map:
                    out_zip.writestr(member, patched_map[member.filename])
                else:
                    out_zip.writestr(member, original.read(member))
            for added in added_names:
                if added in names:
                    raise ValueError(f'原包中已存在待新增文件：{added}')
                out_zip.writestr(added, patched_map[added])


def apply_to_dir(source_dir: Path, dest_dir: Path, patch_file: Path) -> None:
    if dest_dir.exists():
        raise FileExistsError(f'输出目录已存在，请先删除或更换路径：{dest_dir}')

    # Support passing either the EvilsDoom/ folder itself or its parent folder.
    if (source_dir / 'PRG/OUT.DAT').is_file():
        game_root = source_dir
        strip_prefix = 'EvilsDoom/'
    elif (source_dir / 'EvilsDoom/PRG/OUT.DAT').is_file():
        game_root = source_dir / 'EvilsDoom'
        strip_prefix = 'EvilsDoom/'
    else:
        raise FileNotFoundError(
            f'未在 {source_dir} 找到 EvilsDoom 游戏目录（缺少 PRG/OUT.DAT）。'
        )

    manifest, blob = load_patch_bundle(patch_file)

    def read_orig(rel: str) -> bytes:
        sub = rel[len(strip_prefix):] if rel.startswith(strip_prefix) else rel
        target = game_root / sub
        if not target.is_file():
            raise FileNotFoundError(f'原版目录缺少文件：{target}')
        return target.read_bytes()

    patched_map = build_patched_files(manifest, blob, read_orig)
    shutil.copytree(source_dir, dest_dir)
    out_game_root = dest_dir if game_root == source_dir else dest_dir / 'EvilsDoom'

    for rel, content in patched_map.items():
        sub = rel[len(strip_prefix):] if rel.startswith(strip_prefix) else rel
        out_path = out_game_root / sub
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_bytes(content)


def main() -> None:
    parser = argparse.ArgumentParser(
        description='应用《邪恶末日》(Evil\'s Doom) Amiga HDD 简体中文技术测试差分补丁 (EDPATCH1)。'
    )
    parser.add_argument('source', type=Path, help='原版 EvilsDoom-AmigaHDD.zip 或解压后的 EvilsDoom 目录')
    parser.add_argument('destination', type=Path, help='输出汉化版 ZIP 文件或目标目录（不能已存在）')
    parser.add_argument(
        '--patch',
        type=Path,
        default=Path(__file__).resolve().parent / 'evils_doom_zh.edpatch',
        help='差分补丁文件路径（默认同目录 evils_doom_zh.edpatch）',
    )
    parser.add_argument('--skip-zip-hash', action='store_true', help='跳过原版 ZIP 整体哈希提示（仍会逐文件校验）')
    args = parser.parse_args()

    if not args.patch.is_file():
        raise FileNotFoundError(f'未找到差分补丁文件：{args.patch}')

    if args.source.is_dir():
        apply_to_dir(args.source, args.destination, args.patch)
    elif args.source.is_file():
        apply_to_zip(args.source, args.destination, args.patch, skip_zip_hash=args.skip_zip_hash)
    else:
        raise FileNotFoundError(f'源路径不存在：{args.source}')

    print(f'[OK] 汉化补丁应用成功，全部 66 个文件校验通过：{args.destination.resolve()}')


if __name__ == '__main__':
    main()
