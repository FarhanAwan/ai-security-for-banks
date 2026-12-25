"""Lesson 1: watch one web page travel. No admin rights, nothing to install, Python only.

    py -X utf8 wire.py                     the whole trip to https://www.python.org
    py -X utf8 wire.py --plain             the same page without encryption
    py -X utf8 wire.py --dns 1.1.1.1       ask another name server
    py -X utf8 wire.py --expect NAME       go to the same address, but accept only a certificate for NAME

It makes ordinary requests, like a browser does. Use it only with sites that you may visit.
"""
import argparse
import re
import socket
import ssl
import struct
import subprocess


def show(title, data, limit=48):
    """Print bytes the way tools do: hex on the left, readable text on the right."""
    print(f"\n  {title} ({len(data)} bytes)")
    for i in range(0, min(len(data), limit), 16):
        part = data[i:i + 16]
        text = "".join(chr(b) if 32 <= b < 127 else "." for b in part)
        print(f"    {i:04x}  {part.hex(' '):<47}  {text}")
    if len(data) > limit:
        print(f"    ...   {len(data) - limit} more bytes")


def my_name_server():
    """The name server that this computer uses (Windows: read from ipconfig)."""
    try:
        out = subprocess.run(["ipconfig", "/all"], capture_output=True, text=True, errors="replace").stdout
    except OSError:
        out = open("/etc/resolv.conf", encoding="utf-8").read().replace("nameserver", "DNS Servers :")
    found = re.search(r"DNS Servers[ .]*:\s*(\d+\.\d+\.\d+\.\d+)", out)
    return found.group(1) if found else "1.1.1.1"


def build_question(name, number=0x1234):
    """A DNS question, byte by byte."""
    header = struct.pack(">HHHHHH", number, 0x0100, 1, 0, 0, 0)  # number, "please look it up", 1 question
    labels = b"".join(bytes([len(p)]) + p.encode() for p in name.split("."))
    return header + labels + b"\x00" + struct.pack(">HH", 1, 1)  # type 1 = A (IPv4 address), class 1 = internet


def read_answer(data, number=0x1234):
    """Return the IPv4 addresses in a DNS answer."""
    got, flags, questions, answers = struct.unpack(">HHHH", data[:8])
    if got != number:
        raise ValueError("this answer belongs to another question")
    if flags & 0x000F:
        raise ValueError(f"the name server says no (code {flags & 0x000F})")
    pos = 12
    for _ in range(questions):
        while data[pos]:
            pos += data[pos] + 1
        pos += 5
    found = []
    for _ in range(answers):
        while data[pos] and data[pos] < 192:      # a name, or a pointer to a name
            pos += data[pos] + 1
        pos += 2 if data[pos] >= 192 else 1
        kind, _, seconds, size = struct.unpack(">HHIH", data[pos:pos + 10])
        pos += 10
        if kind == 1:
            found.append((socket.inet_ntoa(data[pos:pos + 4]), seconds))
        pos += size
    return found


def look_up(name, server):
    question = build_question(name)
    show(f"1. DNS question, sent by UDP to {server} port 53", question)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(4)
        s.connect((server, 53))                                # sends nothing yet. It means: take answers only from this address
        s.send(question)
        answer = s.recv(4096)
    show("2. DNS answer", answer, 64)
    found = read_answer(answer)
    for address, seconds in found:
        print(f"    -> {name} is {address}  (you may remember this for {seconds} seconds)")
    if not found:
        raise SystemExit("no IPv4 address in the answer")
    return found[0][0]


def name_in_hello(hello):
    """The server name that stands readable in a TLS ClientHello, or None."""
    pos = 5 + 4 + 2 + 32                                       # record, message, version, random
    pos += 1 + hello[pos]                                      # session id
    pos += 2 + struct.unpack(">H", hello[pos:pos + 2])[0]      # ciphers
    pos += 1 + hello[pos]                                      # compression
    end = pos + 2 + struct.unpack(">H", hello[pos:pos + 2])[0]
    pos += 2
    while pos < end:
        kind, size = struct.unpack(">HH", hello[pos:pos + 4])
        if kind == 0:                                          # 0 = server name
            return hello[pos + 9:pos + 4 + size].decode()
        pos += 4 + size
    return None


def open_connection(address, port):
    s = socket.create_connection((address, port), timeout=6)
    mine, theirs = s.getsockname(), s.getpeername()
    print("\n  3. TCP connection open (Windows did SYN, SYN-ACK, ACK for us)")
    print(f"    my side: port {mine[1]}   their side: {theirs[0]} port {theirs[1]}")
    return s


def request(name):
    return f"GET / HTTP/1.1\r\nHost: {name}\r\nX-Note: account 0042\r\nConnection: close\r\n\r\n".encode()


def plain(name, address):
    s = open_connection(address, 80)
    show("4. My request, exactly as it crosses the wire", request(name), 96)
    s.sendall(request(name))
    show("5. The first bytes of the answer", s.recv(4096), 64)
    print("\n  Everybody on the way can read all of this, also 'account 0042'.")


def encrypted(name, address):
    s = open_connection(address, 443)
    to_us, from_us = ssl.MemoryBIO(), ssl.MemoryBIO()          # we carry the bytes ourselves, so we can look at them
    tls = ssl.create_default_context().wrap_bio(to_us, from_us, server_hostname=name)
    first = True
    while True:
        try:
            tls.do_handshake()
            break
        except ssl.SSLWantReadError:
            out = from_us.read()
            if out:
                if first:
                    show("4. TLS ClientHello, the first thing we say", out)
                    print(f"    -> readable for everybody on the way: \"{name_in_hello(out)}\"")
                    first = False
                s.sendall(out)
            data = s.recv(16384)
            if not data:
                raise SystemExit("the server closed the connection")
            to_us.write(data)
        except ssl.SSLCertVerificationError as problem:
            raise SystemExit(f"\n  5. STOP: the certificate check says no: {problem.verify_message}"
                             "\n     We have sent no request, only a hello. Don't switch the check off. Find out why.")
    print(f"\n  5. Agreed: {tls.version()}, {tls.cipher()[0]}")
    names = [v for k, v in tls.getpeercert()["subjectAltName"] if k == "DNS"]
    print(f"    certificate is valid for: {', '.join(names[:3])}")
    tls.write(request(name))
    wire = from_us.read()
    show("6. What leaves now: the last piece of the greeting, then my request", wire)
    print(f"    can you read 'account 0042' in there? {'yes' if b'0042' in wire else 'no'}")
    s.sendall(wire)
    page = b""
    while b"</title>" not in page:
        data = s.recv(16384)
        if not data:
            break
        to_us.write(data)
        try:
            while True:
                piece = tls.read(16384)
                if not piece:
                    break
                page += piece
        except (ssl.SSLWantReadError, ssl.SSLZeroReturnError):
            pass
    title = re.search(rb"<title>(.*?)</title>", page, re.S)
    print(f"\n  7. After decryption on my side: {page.split(chr(13).encode())[0].decode()}, title: "
          f"{title.group(1).decode() if title else 'none'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name", nargs="?", default="www.python.org")
    p.add_argument("--plain", action="store_true")
    p.add_argument("--dns")
    p.add_argument("--expect")
    a = p.parse_args()
    server = a.dns or my_name_server()
    try:
        address = look_up(a.name, server)
        (plain if a.plain else encrypted)(a.expect or a.name, address)
    except (OSError, ValueError) as problem:                   # an error is an answer too: say which part failed
        raise SystemExit(f"\n  stopped: {type(problem).__name__}: {problem}")
