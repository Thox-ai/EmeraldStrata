#!/usr/bin/env python3
"""Keep only the metadata of a GGUF, so a tokenizer can be compared without its weights.

Copyright (c) 2026 THOX.ai LLC. Distributed under the RustingStrata License 1.0.

    python3 tools/gguf_header.py SOURCE OUT.gguf

SOURCE is a file or an https address. Only as much of an address is downloaded
as the metadata needs. The result holds the same metadata, byte for byte, and
no tensors: `tools/parity.py --tokens-only` reads it, and nothing can run it.
"""
import pathlib
import struct
import sys
import urllib.request

FIXED = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
STEP = 16 << 20
LIMIT = 512 << 20


class Source:
    def __init__(self, name):
        self.name, self.data, self.done = name, b"", False
        self.file = None if name.startswith("https://") else open(name, "rb")

    def need(self, end):
        """Make data[:end] available."""
        while len(self.data) < end and not self.done:
            if len(self.data) >= LIMIT:
                sys.exit("gguf_header: no end of metadata in the first 512 MiB")
            if self.file:
                part = self.file.read(STEP)
            else:
                at = len(self.data)
                req = urllib.request.Request(self.name, headers={"Range": f"bytes={at}-{at + STEP - 1}"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    if r.status != 206:
                        sys.exit("gguf_header: the server does not send parts of a file")
                    part = r.read()
            self.done = len(part) < STEP
            self.data += part
        if len(self.data) < end:
            sys.exit("gguf_header: the file ends inside its metadata")


def metadata_end(src):
    src.need(24)
    if src.data[:4] != b"GGUF":
        sys.exit("gguf_header: not a GGUF")
    at = 24

    def u(fmt, size):
        nonlocal at
        src.need(at + size)
        v = struct.unpack_from(fmt, src.data, at)[0]
        at += size
        return v

    def skip(n):
        nonlocal at
        src.need(at + n)
        at += n

    def value(ty):
        if ty == 8:
            skip(u("<Q", 8))
        elif ty == 9:
            inner, n = u("<I", 4), u("<Q", 8)
            if inner in FIXED:
                skip(FIXED[inner] * n)
            else:
                for _ in range(n):
                    value(inner)
        elif ty in FIXED:
            skip(FIXED[ty])
        else:
            sys.exit(f"gguf_header: unknown value type {ty}")

    for _ in range(struct.unpack_from("<Q", src.data, 16)[0]):
        skip(u("<Q", 8))
        value(u("<I", 4))
    return at


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src = Source(sys.argv[1])
    end = metadata_end(src)
    head = src.data[:8] + struct.pack("<Q", 0) + src.data[16:end]
    # Room past the largest alignment in use, so the empty data section is in range.
    pathlib.Path(sys.argv[2]).write_bytes(head + b"\0" * 4096)
    print(f"{sys.argv[2]}: {end} bytes of metadata, no tensors")


if __name__ == "__main__":
    main()
