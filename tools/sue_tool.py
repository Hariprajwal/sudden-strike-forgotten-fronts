#!/usr/bin/env python3
"""
sue_tool.py — Pack, unpack, and inspect Sudden Strike FZFS archives (.sue / .ssx).
Implements the exact binary specification verified against WarToolKit (sue/unsue).
"""

import argparse
import struct
import zlib
from pathlib import Path
from typing import Dict, List, Tuple

FZFS_MAGIC = b"FZFS"
TYPE_PACKED = 2
TYPE_COMPRESSED = 8
DEFAULT_CHUNK_SIZE = 16384


def read_toc(path: Path) -> Tuple[bytes, Tuple[int, ...], List[Tuple[str, int, int, int, int]]]:
    data = path.read_bytes()
    if len(data) < 8 or data[:4] != FZFS_MAGIC:
        raise ValueError(f"{path} is not a valid FZFS archive")
    magic, offset = struct.unpack_from("<4sI", data, 0)
    pos = 8 + offset

    def read_desc() -> Tuple[int, int, bytes]:
        nonlocal pos
        size, count, length = struct.unpack_from("<III", data, pos)
        pos += 12
        dec = zlib.decompress(data[pos : pos + size])
        pos += size
        if len(dec) != count * length and length != 1:
            raise ValueError(f"Descriptor size mismatch in {path}: {len(dec)} != {count} * {length}")
        return count, length, dec

    fcount, _flen, fdata = read_desc()
    _ncount, _nlen, ndata = read_desc()
    ocount, _olen, odata = read_desc()

    offsets = struct.unpack_from(f"<{ocount}I", odata, 0) if ocount else ()
    items: List[Tuple[str, int, int, int, int]] = []
    for i in range(fcount):
        name_off, itype, ioff, isize, ichunk = struct.unpack_from("<5I", fdata, i * 20)
        end = ndata.find(b"\x00", name_off)
        if end == -1:
            end = len(ndata)
        name = ndata[name_off:end].decode("cp1252", errors="replace")
        items.append((name, itype, ioff, isize, ichunk))
    return data, offsets, items


def extract_all(path: Path) -> Dict[str, bytes]:
    data, offsets, items = read_toc(path)
    out: Dict[str, bytes] = {}
    for name, itype, ioff, isize, ichunk in items:
        if itype == TYPE_PACKED:
            out[name] = data[ioff : ioff + isize]
        elif itype == TYPE_COMPRESSED:
            if isize == 0:
                out[name] = b""
            else:
                buf = bytearray()
                num_chunks = (isize + ichunk - 1) // ichunk
                for c in range(num_chunks):
                    start = offsets[ioff + c]
                    end = offsets[ioff + c + 1]
                    buf.extend(zlib.decompress(data[start:end]))
                out[name] = bytes(buf[:isize])
        else:
            raise ValueError(f"Unsupported FZFS item type {itype} for {name}")
    return out


def pack_dict(files: Dict[str, bytes], out_path: Path, chunk_size: int = DEFAULT_CHUNK_SIZE, level: int = 6) -> None:
    """Write a mapping of {archive_relative_path: raw_bytes} as an FZFS .sue/.ssx archive."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    body = bytearray()
    item_records: List[Tuple[int, int, int, int, int]] = []
    names_blob = bytearray()
    offsets: List[int] = []

    base_offset = 8  # FZFS header is 8 bytes
    for raw_name in sorted(files.keys()):
        norm_name = raw_name.replace("/", "\\")
        content = files[raw_name]
        name_off = len(names_blob)
        names_blob.extend(norm_name.encode("cp1252", errors="replace") + b"\x00")

        if len(content) == 0:
            # 0-byte files stored as TYPE_COMPRESSED with 0 chunks (or TYPE_PACKED at current offset)
            item_records.append((name_off, TYPE_COMPRESSED, len(offsets), 0, chunk_size))
            offsets.append(base_offset + len(body))
            continue

        start_chunk_idx = len(offsets)
        for pos in range(0, len(content), chunk_size):
            chunk = content[pos : pos + chunk_size]
            comp = zlib.compress(chunk, level)
            offsets.append(base_offset + len(body))
            body.extend(comp)
        offsets.append(base_offset + len(body))
        item_records.append((name_off, TYPE_COMPRESSED, start_chunk_idx, len(content), chunk_size))

    # Build descriptors
    def make_desc(raw_bytes: bytes, count: int, item_len: int) -> bytes:
        comp = zlib.compress(raw_bytes, level)
        return struct.pack("<III", len(comp), count, item_len) + comp

    items_raw = b"".join(struct.pack("<5I", *rec) for rec in item_records)
    offsets_raw = struct.pack(f"<{len(offsets)}I", *offsets) if offsets else b""

    desc_items = make_desc(items_raw, len(item_records), 20)
    desc_names = make_desc(bytes(names_blob), len(names_blob), 1)
    desc_offsets = make_desc(offsets_raw, len(offsets), 4)

    header = struct.pack("<4sI", FZFS_MAGIC, len(body))
    out_path.write_bytes(header + body + desc_items + desc_names + desc_offsets)


def pack_dir(src_dir: Path, out_path: Path, chunk_size: int = DEFAULT_CHUNK_SIZE) -> int:
    files: Dict[str, bytes] = {}
    for p in sorted(src_dir.rglob("*")):
        if p.is_file():
            rel = str(p.relative_to(src_dir)).replace("/", "\\")
            files[rel] = p.read_bytes()
    pack_dict(files, out_path, chunk_size=chunk_size)
    return len(files)


def unpack_to_dir(archive_path: Path, out_dir: Path) -> int:
    files = extract_all(archive_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    for rel, data in files.items():
        dst = out_dir / rel.replace("\\", "/")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
    return len(files)


def main() -> None:
    parser = argparse.ArgumentParser(description="FZFS (.sue / .ssx) archive tool")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list")
    p_list.add_argument("archive", type=Path)

    p_unpack = sub.add_parser("unpack")
    p_unpack.add_argument("archive", type=Path)
    p_unpack.add_argument("out_dir", type=Path)

    p_pack = sub.add_parser("pack")
    p_pack.add_argument("src_dir", type=Path)
    p_pack.add_argument("archive", type=Path)

    args = parser.parse_args()
    if args.cmd == "list":
        _, _, items = read_toc(args.archive)
        for name, itype, _ioff, isize, _ichunk in items:
            print(f"{name:45s} type={itype} size={isize}")
        print(f"Total: {len(items)} files")
    elif args.cmd == "unpack":
        cnt = unpack_to_dir(args.archive, args.out_dir)
        print(f"Unpacked {cnt} files to {args.out_dir}")
    elif args.cmd == "pack":
        cnt = pack_dir(args.src_dir, args.archive)
        print(f"Packed {cnt} files into {args.archive}")


if __name__ == "__main__":
    main()
