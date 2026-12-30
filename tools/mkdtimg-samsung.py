#!/usr/bin/env python3
"""Gera dtb.img/dtbo.img no formato exato usado pela Samsung no a01core.

uso: mkdtimg-samsung.py {dtb|dtbo} saida.img arquivo.dtb [arquivo.dtb ...]
"""
import struct
import sys

MAGIC = 0xD7B7AB1E
FDT_MAGIC = 0xD00DFEED


def prop_u32(fdt, name):
    """Le uma propriedade u32 do no raiz."""
    off_struct, off_strings = struct.unpack(">2I", fdt[8:16])
    pos, depth = off_struct, 0
    while True:
        token, = struct.unpack(">I", fdt[pos:pos + 4])
        pos += 4
        if token == 1:
            depth += 1
            pos = (fdt.index(b"\0", pos) + 4) & ~3
        elif token == 2:
            depth -= 1
        elif token == 3:
            size, nameoff = struct.unpack(">2I", fdt[pos:pos + 8])
            start = off_strings + nameoff
            key = fdt[start:fdt.index(b"\0", start)].decode()
            if depth == 1 and key == name:
                return struct.unpack(">I", fdt[pos + 8:pos + 12])[0]
            pos = (pos + 8 + size + 3) & ~3
        elif token == 9:
            raise SystemExit(f"propriedade {name} nao encontrada")


def main():
    if len(sys.argv) < 4 or sys.argv[1] not in ("dtb", "dtbo"):
        raise SystemExit(__doc__)
    kind, out, paths = sys.argv[1], sys.argv[2], sys.argv[3:]
    blobs = []
    for path in paths:
        with open(path, "rb") as f:
            blobs.append(f.read())
        if struct.unpack(">I", blobs[-1][:4])[0] != FDT_MAGIC:
            raise SystemExit(f"{path}: nao e um dtb")
    offset = 32 + 32 * len(blobs)
    table = b""
    for blob in blobs:
        custom = b"\0" * 8
        if kind == "dtbo":
            # A Samsung grava a revisao em little-endian, diferente do resto
            custom = struct.pack("<2I", prop_u32(blob, "dtbo-hw_rev"),
                                 prop_u32(blob, "dtbo-hw_rev_end"))
        table += struct.pack(">4I", len(blob), offset, 0, 0) + custom + b"\0" * 8
        offset += len(blob)
    header = struct.pack(">8I", MAGIC, offset, 32, 32, len(blobs), 32, 2048, 0)
    with open(out, "wb") as f:
        f.write(header + table + b"".join(blobs))


if __name__ == "__main__":
    main()
