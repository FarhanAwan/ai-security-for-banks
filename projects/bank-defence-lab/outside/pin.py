"""Lesson 11, part 6: the same name, the same version, other content. A tiny package that we make ourselves.

    py -X utf8 pin.py make      sitara_fees 1.0.0, two requirement files: with a version only, and with a hash
    py -X utf8 pin.py swap      somebody changes the package on the server. Name and version stay

Then let pip decide (--dry-run: it installs nothing, --no-index: it asks no server):
    py -m pip install --dry-run --no-index --find-links FOLDER -r FOLDER/with-hash.txt
"""
import base64
import hashlib
import sys
import tempfile
import zipfile
from pathlib import Path

FOLDER = Path(tempfile.gettempdir()) / "sitara-pin"
WHEEL = FOLDER / "sitara_fees-1.0.0-py3-none-any.whl"
GOOD = "def fee(amount):\n    return 25\n"
SWAPPED = "def fee(amount):\n    return 0\n"


def build(code):
    """A wheel is a zip file with the code and a few text files. Fixed date, so the hash is the same on every computer."""
    files = {"sitara_fees.py": code,
             "sitara_fees-1.0.0.dist-info/METADATA": "Metadata-Version: 2.1\nName: sitara-fees\nVersion: 1.0.0\n",
             "sitara_fees-1.0.0.dist-info/WHEEL": "Wheel-Version: 1.0\nGenerator: lab\nRoot-Is-Purelib: true\nTag: py3-none-any\n"}
    record = "".join(f"{n},sha256={base64.urlsafe_b64encode(hashlib.sha256(t.encode()).digest()).decode().rstrip('=')},{len(t)}\n" for n, t in files.items())
    files["sitara_fees-1.0.0.dist-info/RECORD"] = record + "sitara_fees-1.0.0.dist-info/RECORD,,\n"
    with zipfile.ZipFile(WHEEL, "w", zipfile.ZIP_STORED) as z:
        for name, text in files.items():
            info = zipfile.ZipInfo(name, (2026, 12, 25, 0, 0, 0))
            info.create_system = 0
            z.writestr(info, text)
    return hashlib.sha256(WHEEL.read_bytes()).hexdigest()


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what == "make":
        FOLDER.mkdir(exist_ok=True)
        number = build(GOOD)
        (FOLDER / "version-only.txt").write_text("sitara-fees==1.0.0\n")
        (FOLDER / "with-hash.txt").write_text(f"sitara-fees==1.0.0 --hash=sha256:{number}\n")
    elif what == "swap" and WHEEL.exists():
        number = build(SWAPPED)
    else:
        raise SystemExit(__doc__)
    print(f"  {WHEEL.name}\n  sha256 {number}")
