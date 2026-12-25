"""Gets the recording of a security exercise, checks it, and unpacks one JSON file. Nothing from it is ever run.

    py -X utf8 -I fetch.py            download (1.3 MB), check, unpack (38 MB)
    py -X utf8 -I fetch.py --look     only show size and address, download nothing

Source: OTRF "Security-Datasets", MIT licence, data set SDWIN-201022042947, "PurpleSharp Active Directory Playbook I".
The folder data/ is not in git (.gitignore). Standard library only.
"""
import argparse
import hashlib
import os
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
# The address names one commit, not "the newest version". So the file behind it can't change without us noticing.
URL = ("https://raw.githubusercontent.com/OTRF/Security-Datasets/d9d40ef123d2c87d5d3df28c96bcab4f0faccc87/"
       "datasets/atomic/windows/lateral_movement/host/purplesharp_ad_playbook_I.zip")
# Our fingerprint of the file. Before we wrote it down, we compared the bytes with the number that git itself has for this file
# (blob 325fded2694b6bddfce658119d5681b90cf93c42, from the GitHub API). A hash that you copy from your own download proves nothing.
SHA256 = "2a2d80e7b8d8ee6821a1754118f3ab908b4bac84cf4ed3d018e281f631bd2870"
MAX_ZIP = 5_000_000          # more than this is not our file
MAX_JSON = 60_000_000        # a small zip can hold a giant file: refuse it before unpacking


def check_hash(blob, expected=SHA256):
    """SHA-256 is the fingerprint of the bytes. One changed byte gives another one."""
    found = hashlib.sha256(blob).hexdigest()
    if found != expected:
        raise ValueError(f"wrong SHA-256\n  expected {expected}\n  found    {found}")
    return found


def the_json(archive, limit=MAX_JSON):
    """The archive must hold exactly one file, a .json without folders in its name. Anything else is refused."""
    files = [i for i in archive.infolist() if not i.is_dir()]
    if len(files) != 1:
        raise ValueError(f"expected 1 file in the archive, found {len(files)}")
    info = files[0]
    if not info.filename.endswith(".json") or any(c in info.filename for c in "/\\:"):
        raise ValueError(f"unexpected name in the archive: {info.filename!r}")
    if info.file_size > limit:
        raise ValueError(f"too large after unpacking: {info.file_size:,} bytes")
    return info


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--look", action="store_true")
    a = p.parse_args()
    print("from:", URL.split("/datasets/")[0])
    with urllib.request.urlopen(urllib.request.Request(URL, method="HEAD"), timeout=30) as r:
        size = int(r.headers["Content-Length"])
    print(f"file: {URL.rsplit('/', 1)[1]}, {size:,} bytes")
    if size > MAX_ZIP:
        sys.exit("stopped: larger than expected")
    if a.look:
        return
    zip_path = os.path.join(DATA, "recording.zip")
    if os.path.exists(zip_path):
        print("already here, I check it again")
        blob = open(zip_path, "rb").read()
    else:
        with urllib.request.urlopen(URL, timeout=60) as r:
            blob = r.read(MAX_ZIP + 1)
    try:
        print("SHA-256 ok:", check_hash(blob))
        os.makedirs(DATA, exist_ok=True)
        with open(zip_path, "wb") as f:
            f.write(blob)
        with zipfile.ZipFile(zip_path) as z:
            info = the_json(z)
            with z.open(info) as src, open(os.path.join(DATA, "recording.json"), "wb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
        print(f"unpacked: data/recording.json, {info.file_size:,} bytes (it was called {info.filename})")
    except ValueError as e:
        sys.exit(f"STOP: {e}\n  Nothing was unpacked. Don't switch the check off.")


if __name__ == "__main__":
    main()
