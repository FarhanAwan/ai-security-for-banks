"""Why a plain hash of six digits hides nothing. The code and the key are invented here.   py -X utf8 guess_hash.py"""
import hashlib
import hmac
import json
import secrets
import time

payment = json.dumps([7, 501, "PK00SITA0000000000001500", "1500.00", "PKR"])   # everybody who reads the table knows this
code = f"{secrets.randbelow(1_000_000):06d}"
key = secrets.token_bytes(32)                                        # lives outside the database


def text(c):
    return (payment + c).encode()


def search(stolen):
    """Try all codes with the plain hash. Return (code or None, seconds)."""
    start = time.perf_counter()
    for i in range(1_000_000):
        if hashlib.sha256(text(f"{i:06d}")).hexdigest() == stolen:
            return f"{i:06d}", time.perf_counter() - start
    return None, time.perf_counter() - start


plain = hashlib.sha256(text(code)).hexdigest()
keyed = hmac.new(key, text(code), "sha256").hexdigest()

print("In the stolen table, plain hash:", plain[:24], "...")
found, sec = search(plain)
print(f"  found the code {found} after {sec:.1f} s. Right: {found == code}")
print("In the stolen table, keyed hash:", keyed[:24], "...")
found, sec = search(keyed)
print(f"  all 1,000,000 codes tried without the key, {sec:.1f} s. Found: {found}")
