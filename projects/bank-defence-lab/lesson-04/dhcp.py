#!/usr/bin/env python3
"""Lesson 4: ask for an address, as a laptop does when you plug it in. Python only. Run it inside a computer of the practice bank:

    python3 bank.py in staff1 python3 ../lesson-04/dhcp.py ask          the four messages, and what stands in them
    python3 bank.py in staff1 python3 ../lesson-04/dhcp.py ask --use    the same, and then really use the address
    python3 bank.py in staff1 python3 ../lesson-04/dhcp.py who          who gives out addresses here? (takes nothing)
"""
import argparse
import os
import random
import socket
import struct
import subprocess
import sys
import time

CARD = "eth0"
COOKIE = bytes([99, 130, 83, 99])                    # "after this come the options"
KINDS = {1: "DISCOVER", 2: "OFFER", 3: "REQUEST", 4: "DECLINE", 5: "ACK", 6: "NAK"}
MASK, GATEWAY, NAMES, HOSTNAME, WANTED, LEASE, KIND, SERVER, END = 1, 3, 6, 12, 50, 51, 53, 54, 255


def ip(b): return socket.inet_ntoa(b)
def raw(text): return socket.inet_aton(text)


def build(op, number, mac, options, yours="0.0.0.0"):
    """One DHCP message. op 1 = from a computer, 2 = from a server. number ties question and answer together."""
    head = struct.pack(">BBBBIHH", op, 1, 6, 0, number, 0, 0x8000)      # 0x8000: "answer to everybody, I have no address yet"
    head += raw("0.0.0.0") + raw(yours) + raw("0.0.0.0") + raw("0.0.0.0")   # my address, your address, next server, relay
    head += mac + bytes(10) + bytes(192)                                 # my hardware address, then two old fields, empty
    body = b"".join(bytes([k, len(v)]) + v for k, v in options)
    return head + COOKIE + body + bytes([END])


def read(data):
    """The fields that we need, as a dictionary. ValueError if it isn't DHCP."""
    if len(data) < 240 or data[236:240] != COOKIE:
        raise ValueError("not a DHCP message")
    m = {"op": data[0], "number": struct.unpack(">I", data[4:8])[0], "yours": ip(data[16:20]), "relay": ip(data[24:28]), "mac": data[28:34], "options": {}}
    pos = 240
    while pos < len(data) and data[pos] != END:
        if data[pos] == 0: pos += 1; continue                            # padding
        if pos + 2 > len(data) or pos + 2 + data[pos + 1] > len(data): raise ValueError("an option is cut off")
        m["options"][data[pos]] = data[pos + 2:pos + 2 + data[pos + 1]]
        pos += 2 + data[pos + 1]
    for k in (MASK, GATEWAY, NAMES, LEASE, SERVER):                      # these hold addresses or a number of 4 bytes
        if k in m["options"] and len(m["options"][k]) < 4: raise ValueError("an option is too short")
    m["kind"] = KINDS.get((m["options"].get(KIND) or b"\0")[0], "?")
    m["server"] = ip(m["options"][SERVER]) if SERVER in m["options"] else "?"
    return m


def mac_of(card):
    return bytes.fromhex(open(f"/sys/class/net/{card}/address").read().strip().replace(":", ""))


def open_socket(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_BINDTODEVICE, CARD.encode())
    s.bind(("", port))
    return s


def open_ear():
    """Hear every IP packet at the card. A card without an address drops normal packets, so an ordinary socket would stay silent here."""
    s = socket.socket(socket.AF_PACKET, socket.SOCK_DGRAM, socket.htons(0x0800))
    s.bind((CARD, 0x0800))
    return s


def udp_content(packet, port):
    """The content of a UDP packet to this port, or None. The first number says how long the IP header is."""
    size = (packet[0] & 15) * 4 if packet else 0
    if len(packet) < size + 8 or size < 20 or packet[9] != 17 or packet[size + 2:size + 4] != struct.pack(">H", port): return None
    return packet[size + 8:]


def answers(ear, number, seconds):
    """Every answer to our question, with the time it took and the card that it came from."""
    start = time.time()
    while (left := start + seconds - time.time()) > 0:
        ear.settimeout(left)
        try: packet, sender = ear.recvfrom(4096)
        except socket.timeout: return
        data = udp_content(packet, 68)
        if data is None: continue
        try: m = read(data)
        except ValueError: continue
        if m["op"] == 2 and m["number"] == number:
            m["card"] = sender[4].hex(":")
            yield m, time.time() - start


def describe(m):
    o = m["options"]
    print(f"       address {m['yours']}   gateway {ip(o[GATEWAY][:4]) if GATEWAY in o else '-'}   names {ip(o[NAMES][:4]) if NAMES in o else '-'}"
          f"   lent for {struct.unpack('>I', o[LEASE])[0] // 60 if LEASE in o else '-'} minutes")


def discover(s, number, mac, name):
    s.sendto(build(1, number, mac, [(KIND, b"\x01"), (HOSTNAME, name.encode()), (55, bytes([MASK, GATEWAY, NAMES, LEASE]))]), ("255.255.255.255", 67))


def ask(use):
    name = subprocess.run(["ip", "netns", "identify"], capture_output=True, text=True).stdout.strip() or "laptop"
    mac, number, s, ear = mac_of(CARD), random.getrandbits(32), open_socket(68), open_ear()
    print(f"I am {name}, my card is {mac.hex(':')}. Question number {number:08x}\n")
    print("  1. DISCOVER  ->  to everybody: does somebody give out addresses?")
    discover(s, number, mac, name)
    offer = None
    for m, took in answers(ear, number, 6):
        if m["kind"] == "OFFER":
            offer = m
            print(f"\n  2. OFFER     <-  from {m['server']}, after {took * 1000:.0f} ms")
            describe(m)
            break
    if not offer: sys.exit("\n  nobody answered in 6 seconds. Without DHCP this laptop has no address.")
    print(f"\n  3. REQUEST   ->  to everybody: I take {offer['yours']} from {offer['server']}")
    s.sendto(build(1, number, mac, [(KIND, b"\x03"), (WANTED, raw(offer["yours"])), (SERVER, raw(offer["server"])), (HOSTNAME, name.encode())]), ("255.255.255.255", 67))
    for m, took in answers(ear, number, 6):
        if m["server"] != offer["server"] or m["kind"] not in ("ACK", "NAK"): continue
        print(f"\n  4. {m['kind']:<9} <-  from {m['server']}, after {took * 1000:.0f} ms")
        if m["kind"] == "NAK": sys.exit("       the server says no. A real laptop starts again at step 1.")
        describe(m)
        if use: take(name, m)
        return
    sys.exit("\n  the server did not confirm")


def take(name, m):
    """Use the address: this is all that 'getting an address' means."""
    o = m["options"]
    prefix = bin(int.from_bytes(o[MASK], "big")).count("1")
    gateway, names = ip(o[GATEWAY][:4]), ip(o[NAMES][:4])
    for c in (f"ip addr flush dev {CARD}", f"ip addr add {m['yours']}/{prefix} dev {CARD}", f"ip route add default via {gateway}"):
        subprocess.run(c.split(), check=True)
    resolv = f"/etc/netns/{name}/resolv.conf"                             # only the file of this practice computer
    if os.path.exists(resolv):
        with open(resolv, "w") as f: f.write(f"search sitara.lab\nnameserver {names}\n")
    print(f"\n  in use now: {m['yours']}/{prefix}, everything else goes to {gateway}, names from {names}")


def judge(server, card, found, trusted):
    """found: the servers and cards that answered before this one. The name in an offer is only a claim, so one name from two cards is an alarm too."""
    if any(s == server and c != card for s, c in found): return "THE SAME NAME FROM ANOTHER CARD, one of them lies"
    return "" if not trusted else "ok, known" if server in trusted else "NOT KNOWN"


def who(seconds, trusted):
    """One question, and every answer counts. More than one server in a network is a mistake or an attack."""
    mac, number, s, ear = mac_of(CARD), random.getrandbits(32), open_socket(68), open_ear()
    discover(s, number, mac, "who-is-here")
    found, alarm = set(), False
    for m, took in answers(ear, number, seconds):
        if m["kind"] == "OFFER" and (m["server"], m["card"]) not in found:
            verdict = judge(m["server"], m["card"], found, trusted)
            alarm |= verdict not in ("", "ok, known")
            found.add((m["server"], m["card"]))
            print(f"offer from {m['server']:<14} after {took * 1000:5.0f} ms  {verdict}")
            describe(m)
    print(f"{len(found)} server(s) give out addresses here")
    return 1 if alarm or not found else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["ask", "who"])
    p.add_argument("--use", action="store_true", help="take the address, the gateway and the name server")
    p.add_argument("--seconds", type=float, default=5)
    p.add_argument("--trusted", action="append", default=[], help="with who: a server that is allowed here")
    a = p.parse_args()
    if a.what == "who": sys.exit(who(a.seconds, a.trusted))
    ask(a.use)
