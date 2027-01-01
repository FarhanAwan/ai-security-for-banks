"""Lesson 28: one letter in the three states of data. Where can somebody else read it?

    py -X utf8 states.py            the letter on the disk, on the wire, and in use
    py -X utf8 states.py open       another program of the same Windows user opens the locked file

At rest:    Windows locks the file (DPAPI, the same function that stands at the root of the keys of SQL Server).
In transit: real TLS, but inside this program: both ends are here, and no byte touches a network.
In use:     the program opens the letter, asks a model that does not answer, and a crash report is written.
Everybody in the letter is invented. Windows only.
"""
import ctypes
import ssl
import sys
import traceback
from pathlib import Path

LOCKED = Path(__file__).with_name("letter.locked")
CNIC = "05825-9706008-5"
LETTER = f"I am Sana Karimi, CNIC {CNIC}. Why was my loan refused?"


class Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.POINTER(ctypes.c_char))]


def _dpapi(name, data):
    """Windows holds the key and ties it to the signed-in user. This program never sees the key."""
    given, got = Blob(len(data), ctypes.create_string_buffer(data, len(data))), Blob()
    if not getattr(ctypes.WinDLL("crypt32", use_last_error=True), name)(ctypes.byref(given), None, None, None, None, 1, ctypes.byref(got)):
        raise OSError(f"Windows refused: error {ctypes.get_last_error()}")
    try:
        return ctypes.string_at(got.data, got.size)
    finally:
        free = ctypes.WinDLL("kernel32").LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(got.data)


def lock(text):
    return _dpapi("CryptProtectData", text.encode())


def unlock(data):
    return _dpapi("CryptUnprotectData", data).decode()


def send(text, key=b"invented key of this lab, 32 byt"):
    """Sends the text through TLS in memory. Returns (every byte that a listener would see, the text that arrived)."""
    sides = []
    for server in (False, True):
        c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
        c.maximum_version = ssl.TLSVersion.TLSv1_2
        c.check_hostname, c.verify_mode = False, ssl.CERT_NONE      # no certificate here: both ends prove themselves with one shared key
        c.set_ciphers("PSK")
        if server: c.set_psk_server_callback(lambda name: key)
        else: c.set_psk_client_callback(lambda hint: ("gateway", key))
        inbox, outbox = ssl.MemoryBIO(), ssl.MemoryBIO()
        sides.append((c.wrap_bio(inbox, outbox, server_side=server), inbox, outbox))
    (client, client_in, client_out), (server, server_in, server_out) = sides
    wire, ready = b"", set()

    def carry():
        nonlocal wire
        for out, into in ((client_out, server_in), (server_out, client_in)):
            part = out.read()
            wire += part
            into.write(part)
    while len(ready) < 2:
        for who, side in (("client", client), ("server", server)):
            try:
                side.do_handshake()
                ready.add(who)
            except ssl.SSLWantReadError:
                pass
            carry()
    client.write(text.encode())
    carry()
    return wire, server.read(65536).decode()


def busy_model(prompt):
    raise TimeoutError("no answer in 30 seconds")           # a clean error text: the letter is not in it


def work(ask=busy_model):
    """The worker opens the letter, because it has work to do, and asks the model."""
    text = unlock(LOCKED.read_bytes())
    return ask(text)


def crash_report(with_values=True):
    """What many monitoring tools collect when a program fails: the lines of code, and the values that they held."""
    try:
        work()
    except TimeoutError as problem:
        return "".join(traceback.TracebackException.from_exception(problem, capture_locals=with_values).format())


def readable(data):
    data = data.encode() if isinstance(data, str) else data
    return CNIC.encode() in data or CNIC.encode("utf-16-le") in data


def main():
    if sys.argv[1:] == ["open"]:
        if not LOCKED.exists(): sys.exit("no letter yet: start states.py without a word behind it first")
        print("no password was asked. The letter says:\n  " + unlock(LOCKED.read_bytes()))
        return
    LOCKED.write_bytes(lock(LETTER))
    disk, (wire, arrived), report = LOCKED.read_bytes(), send(LETTER), crash_report()
    print("state       where we searched                        can we read the CNIC?")
    for state, where, data in (("at rest", f"letter.locked, {len(disk)} bytes", disk), ("in transit", f"the wire, {len(wire)} bytes of TLS", wire),
                               ("in use", f"the crash report, {len(report.splitlines())} lines", report)):
        print(f"{state:<12}{where:<41}{'YES' if readable(data) else 'no'}")
    for line in report.splitlines():
        if readable(line):
            print("   " + line.strip())


if __name__ == "__main__":
    main()
