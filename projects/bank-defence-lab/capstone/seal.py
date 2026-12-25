#!/usr/bin/env python3
"""The envelope with the key, the model solution and our own answers for day 5.

It is packed so that nobody reads it by accident. It is not encrypted, and this file shows how to open it. On your own computer
no envelope can be stronger than you. Opening it early costs you the only honest test of the whole course.

    py -X utf8 seal.py unpack FOLDER        for the person who changes the lab
    py -X utf8 seal.py pack FOLDER
"""
import base64
import os
import sys
import zlib

SEALED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sealed.bin")
MARK = b"\n=====FILE===== "


def pack(folder):
    data = b"".join(MARK + n.encode() + b"\n" + open(os.path.join(folder, n), "rb").read() for n in sorted(os.listdir(folder)) if os.path.isfile(os.path.join(folder, n)))
    with open(SEALED, "wb") as f:
        f.write(base64.encodebytes(zlib.compress(data, 9)[::-1]))


def files():
    """-> {name: bytes}"""
    with open(SEALED, "rb") as f:
        data = zlib.decompress(base64.decodebytes(f.read())[::-1])
    out = {}
    for part in data.split(MARK)[1:]:
        name, _, body = part.partition(b"\n")
        out[name.decode()] = body
    return out


def unpack(folder):
    os.makedirs(folder, exist_ok=True)
    for name, body in files().items():
        with open(os.path.join(folder, name), "wb") as f:
            f.write(body)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("pack", "unpack"):
        sys.exit(__doc__)
    {"pack": pack, "unpack": unpack}[sys.argv[1]](sys.argv[2])
    note = os.path.join(os.path.dirname(SEALED), "my", "key-opened.txt")
    if os.path.isdir(os.path.dirname(note)) and not os.path.exists(note):
        with open(note, "w", encoding="utf-8") as f:
            f.write(f"seal.py {sys.argv[1]}\n")                  # a hand-in after this is an exercise
