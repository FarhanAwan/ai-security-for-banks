"""XTS-AES, the way a disk is encrypted, done by Windows itself (bcrypt.dll). No extra package. Windows only.

A disk is read and written in sectors. Each sector is encrypted for itself, and its number goes into the calculation.
So two sectors with the same content look different, and sector 7 can be opened without opening sectors 0 to 6.
"""
import ctypes

SECTOR = 512
BYTES, LONG = ctypes.c_char_p, ctypes.c_ulong


def _ok(status, what):
    if status & 0xFFFFFFFF:
        raise OSError(f"Windows refused {what}: 0x{status & 0xFFFFFFFF:08x}")


def crypt(data, key, encrypt, first=0):
    """Encrypts or opens whole sectors. `first` is the number of the first one. The key has 32 bytes: two AES keys of 128 bits."""
    if len(data) % SECTOR or len(key) != 32:
        raise ValueError("whole sectors and a key of 32 bytes, please")
    dll, alg, handle = ctypes.WinDLL("bcrypt"), ctypes.c_void_p(), ctypes.c_void_p()
    _ok(dll.BCryptOpenAlgorithmProvider(ctypes.byref(alg), ctypes.c_wchar_p("XTS-AES"), None, 0), "XTS-AES")
    try:
        _ok(dll.BCryptGenerateSymmetricKey(alg, ctypes.byref(handle), None, 0, BYTES(key), LONG(len(key)), 0), "the key")
        size = LONG(SECTOR)
        _ok(dll.BCryptSetProperty(handle, ctypes.c_wchar_p("MessageBlockLength"), ctypes.byref(size), LONG(4), 0), "the sector size")
        work, out, done, result = dll.BCryptEncrypt if encrypt else dll.BCryptDecrypt, ctypes.create_string_buffer(SECTOR), LONG(), []
        for at in range(0, len(data), SECTOR):
            number = ctypes.create_string_buffer((first + at // SECTOR).to_bytes(8, "little"), 8)
            _ok(work(handle, BYTES(data[at:at + SECTOR]), LONG(SECTOR), None, number, LONG(8), out, LONG(SECTOR), ctypes.byref(done), LONG(0)), "a sector")
            result.append(out.raw)
        return b"".join(result)
    finally:
        if handle:
            dll.BCryptDestroyKey(handle)
        dll.BCryptCloseAlgorithmProvider(alg, 0)
