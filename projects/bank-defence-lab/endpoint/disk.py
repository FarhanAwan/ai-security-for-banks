"""Lesson 31: a laptop's disk, and a thief who takes it out. The encryption is real, the disk is one small file.

    py -X utf8 disk.py new                 a new laptop with 20 invented customers, not encrypted
    py -X utf8 disk.py thief               the thief has only the disk: what can they read?
    py -X utf8 disk.py plant               the thief copies a program onto the disk and puts it back
    py -X utf8 disk.py start               the owner presses the power button: what is on the disk?
    py -X utf8 disk.py encrypt             locks the disk. The recovery password goes to the bank's safe
    py -X utf8 disk.py suspend | resume    what some updates do: protection off for a while
    py -X utf8 disk.py recover [PASSWORD]  opens the disk without the laptop's chip, as the bank does
    py -X utf8 disk.py states              the same theft in seven situations

Real:       the encryption (XTS-AES-128, 512 bytes at a time, by Windows), the keys, the thief's reading and writing.
Simulated:  the disk is a file, the chip (TPM) is a file that the thief of the disk does not get, and so is the memory.
Ours, not Microsoft's: how the disk key is locked into its slots. BitLocker does it in another way, with the same idea.
Standard library only, Windows only. Everything happens in run/, which git ignores.
"""
import csv
import hashlib
import hmac
import io
import json
import os
import random
import re
import shutil
import sys
import tarfile
from pathlib import Path

import xts

HERE = Path(__file__).resolve().parent
RUN = HERE / "run"
SIZE = 256 * 1024
CNIC = re.compile(rb"\b00000-\d{7}-\d\b")                  # no real region has the number 00000
ROUNDS = 100_000


class Locked(Exception):
    pass


# --- the disk: a tar archive has sectors of 512 bytes too, and Python can read and write it --------------------------------------
def customers():
    dice, rows = random.Random(31), io.StringIO()
    names = ["Sana Karimi", "Adeel Qazi", "Hina Baloch", "Omar Siddiq", "Nida Raza"]
    out = csv.writer(rows, lineterminator="\n")
    out.writerow(["name", "cnic", "balance"])
    for i in range(20):
        out.writerow([f"{names[i % 5]} {i + 1}", f"00000-{dice.randrange(10**7):07d}-{dice.randrange(10)}", dice.randrange(5_000, 900_000)])
    return rows.getvalue().encode()


def build(files):
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as tar:
        for name, content in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
    return raw.getvalue().ljust(SIZE, b"\0")


def files_on(raw):
    """The files of an open disk. None if this is no disk that anybody can read."""
    try:
        with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
            return {m.name: tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}
    except tarfile.TarError:
        return None


# --- the recovery password: 48 digits, as Windows writes it ----------------------------------------------------------------------
def password_from(secret):
    """16 bytes become 8 groups. Each group is a number times 11, so a wrong digit is noticed in its own group."""
    return "-".join(f"{int.from_bytes(secret[i:i + 2], 'little') * 11:06d}" for i in range(0, 16, 2))


def secret_from(password):
    groups = password.strip().split("-")
    if len(groups) != 8 or not all(re.fullmatch(r"[0-9]{6}", g) for g in groups):
        raise Locked("a recovery password has 8 groups of 6 digits")
    for n, g in enumerate(groups, 1):
        if int(g) % 11 or int(g) // 11 > 0xFFFF:
            raise Locked(f"group {n} ({g}) has a typing mistake")
    return b"".join((int(g) // 11).to_bytes(2, "little") for g in groups)


# --- slots: the same disk key, locked several times -------------------------------------------------------------------------------
def lock_key(key, secret):
    salt = os.urandom(16)
    pad = hashlib.pbkdf2_hmac("sha256", secret, salt, ROUNDS, 64)
    hidden = bytes(a ^ b for a, b in zip(key, pad))
    return {"salt": salt.hex(), "key": hidden.hex(), "check": hmac.new(pad[32:], hidden, "sha256").hexdigest()}


def open_key(slot, secret):
    pad, hidden = hashlib.pbkdf2_hmac("sha256", secret, bytes.fromhex(slot["salt"]), ROUNDS, 64), bytes.fromhex(slot["key"])
    if not hmac.compare_digest(hmac.new(pad[32:], hidden, "sha256").hexdigest(), slot["check"]):
        raise Locked("this secret does not fit")
    return bytes(a ^ b for a, b in zip(hidden, pad))


class Laptop:
    """disk.img and slots.json are on the disk. chip.json and memory.bin are in the laptop. safe.json is at the bank."""

    def __init__(self, folder=RUN):
        self.folder = Path(folder)
        self.disk, self.slots, self.chip, self.memory, self.safe = (self.folder / n for n in ("disk.img", "slots.json", "chip.json", "memory.bin", "safe.json"))

    def new(self):
        shutil.rmtree(self.folder, ignore_errors=True)
        self.folder.mkdir(parents=True)
        self.disk.write_bytes(build({"bank/customers.csv": customers(), "bank/teller.cmd": b"@echo Sitara teller program\r\n"}))

    @property
    def encrypted(self):
        return self.slots.exists()

    def _slots(self):
        return json.loads(self.slots.read_text())

    def encrypt(self, pin=None):
        if self.encrypted:
            raise Locked("the disk is encrypted already")
        if pin is not None and not re.fullmatch(r"[0-9]{4,20}", pin):
            raise Locked("a PIN has 4 to 20 digits")
        key, chip, recovery = os.urandom(32), os.urandom(32), os.urandom(16)
        self.safe.write_text(json.dumps({"recovery": password_from(recovery)}))         # first the safe, then the lock. Never the other way round
        self.chip.write_text(json.dumps({"secret": chip.hex(), "tries_left": 5}))
        self.slots.write_text(json.dumps({"pin": pin is not None, "chip": lock_key(key, chip + (pin or "").encode()), "recovery": lock_key(key, recovery)}))
        # the locked key is stored before the disk is changed: a power cut in between must not leave noise without a key
        self.disk.write_bytes(xts.crypt(self.disk.read_bytes(), key, True))
        return password_from(recovery)

    def key_from_chip(self, pin=None):
        """What happens at the power button. With a PIN, the chip counts wrong tries."""
        slots = self._slots()
        if "clear" in slots:
            return bytes.fromhex(slots["clear"])
        if not self.chip.exists():
            raise Locked("no chip with the right secret")
        chip = json.loads(self.chip.read_text())
        if slots["pin"]:
            if chip["tries_left"] == 0:
                raise Locked("the chip refuses after 5 wrong PINs. Only the recovery password opens the disk")
            if not pin:
                raise Locked("PIN, please")
            self.chip.write_text(json.dumps({**chip, "tries_left": chip["tries_left"] - 1}))    # count first, then try: no free try by pulling the plug
        try:
            key = open_key(slots["chip"], bytes.fromhex(chip["secret"]) + (pin or "").encode() * slots["pin"])
        except Locked:
            raise Locked("wrong PIN" if slots["pin"] else "no chip with the right secret") from None
        self.chip.write_text(json.dumps({**chip, "tries_left": 5}))
        return key

    def suspend(self, key):
        self.slots.write_text(json.dumps({**self._slots(), "clear": key.hex()}))

    def resume(self):
        self.slots.write_text(json.dumps({k: v for k, v in self._slots().items() if k != "clear"}))

    def read(self, key=None):
        raw = self.disk.read_bytes()
        return files_on(xts.crypt(raw, key, False) if key else raw)


def thief(laptop):
    """Only the disk, in another computer: disk.img and the slots that stand on it. Returns (files or None, CNICs seen, how)."""
    raw, how = laptop.disk.read_bytes(), "the disk is not encrypted"
    if laptop.encrypted:
        how = "only noise"
        slots = laptop._slots()
        if "clear" in slots:
            raw, how = xts.crypt(raw, bytes.fromhex(slots["clear"]), False), "the key lies open on the disk"
    return files_on(raw), len(set(CNIC.findall(raw))), how


def plant(laptop, name="bank/dispense.cmd", content=b"@echo A stranger's program ran on this machine\r\n"):
    """Writes a file onto the disk from outside. On an encrypted disk the thief writes blind, unless the key lies open beside it."""
    raw, files = laptop.disk.read_bytes(), thief(laptop)[0]
    if files is not None:
        clear = laptop._slots().get("clear") if laptop.encrypted else None
        new = build({**files, name: content})
        laptop.disk.write_bytes(xts.crypt(new, bytes.fromhex(clear), True) if clear else new)
        return True
    extra, at = build({name: content})[:1024], SIZE // 2
    laptop.disk.write_bytes(raw[:at] + extra + raw[at + len(extra):])
    return False


SITUATIONS = [("not encrypted, switched off", {}), ("encrypted, switched off", {"on": 1}), ("encrypted, but suspended", {"on": 1, "suspend": 1}),
              ("encrypted, hibernating", {"on": 1}), ("encrypted, asleep or screen locked", {"on": 1, "awake": 1}),
              ("encrypted with PIN, switched off", {"on": 1, "pin": "481516"}), ("encrypted with PIN, asleep", {"on": 1, "pin": "481516", "awake": 1})]


def states(folder):
    """The same theft again and again. First only the disk, then the whole laptop."""
    for name, how in SITUATIONS:
        laptop = Laptop(folder)
        laptop.new()
        pin = how.get("pin")
        if "on" in how:
            laptop.encrypt(pin)
            if "awake" in how:
                laptop.memory.write_bytes(laptop.key_from_chip(pin))       # asleep or locked: the key stays in memory
            if "suspend" in how:
                laptop.suspend(laptop.key_from_chip(pin))
        disk_only = "READS ALL" if thief(laptop)[1] else "noise"
        if laptop.memory.exists():
            laptop.read(laptop.memory.read_bytes())["bank/customers.csv"]  # the key is there, and it fits
            whole = "the key is in memory: only the lock screen is left"
        elif disk_only == "READS ALL":
            whole = "READS ALL"
        else:
            try:
                laptop.key_from_chip()
                whole = "the disk opens by itself: only the Windows password is left"
            except Locked as e:
                whole = f"stopped before Windows starts: {e}"
        yield name, disk_only, whole


def main(args):
    laptop, what = Laptop(), args[0] if args else ""
    pin = (args + [""])[args.index("--pin") + 1] if "--pin" in args else None        # "--pin" with nothing after it is an empty PIN, not "no PIN"
    if what == "states":
        print(f"{'the laptop is':<36}{'only the disk':<15}the whole laptop")
        for name, disk_only, whole in states(RUN / "states"):
            print(f"{name:<36}{disk_only:<15}{whole}")
        return
    if what == "new":
        laptop.new()
        print("a new laptop, not encrypted. On its disk:", ", ".join(laptop.read()))
        return
    if what not in ("thief", "plant", "start", "encrypt", "suspend", "resume", "recover"):
        sys.exit(__doc__)
    if not laptop.disk.exists():
        sys.exit("There is no laptop yet: py -X utf8 disk.py new")
    if what == "encrypt":
        print("encrypted. Recovery password, now in the bank's safe (run/safe.json):\n " + laptop.encrypt(pin))
    elif what == "thief":
        files, seen, how = thief(laptop)
        print(f"{how}. Files: {', '.join(files) if files else 'none to be seen'}. ID card numbers found: {seen}")
        if files:
            print("first lines of customers.csv:\n  " + "\n  ".join(files["bank/customers.csv"].decode().splitlines()[:3]))
        else:
            print("the first 32 bytes:", laptop.disk.read_bytes()[:32].hex(" "))
    elif what == "plant":
        print("the stranger's program is on the disk" if plant(laptop) else "written blind over 1,024 bytes of noise. Now start the laptop and look")
    elif what == "start":
        files = laptop.read(laptop.key_from_chip(pin) if laptop.encrypted else None)
        print("on the disk:", ", ".join(files) if files else "nothing that can be read")
    elif what in ("suspend", "resume"):
        if not laptop.encrypted:
            sys.exit("the disk is not encrypted")
        laptop.suspend(laptop.key_from_chip(pin)) if what == "suspend" else laptop.resume()
        print("suspended: still encrypted, but the key lies open beside it" if what == "suspend" else "protection is on again")
    elif what == "recover":
        if not laptop.encrypted:
            sys.exit("the disk is not encrypted")
        typed = args[1] if len(args) > 1 else json.loads(laptop.safe.read_text())["recovery"]
        files = laptop.read(open_key(laptop._slots()["recovery"], secret_from(typed)))
        print("opened with the recovery password. On the disk:", ", ".join(files))


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Locked as e:
        sys.exit(f"locked: {e}")
