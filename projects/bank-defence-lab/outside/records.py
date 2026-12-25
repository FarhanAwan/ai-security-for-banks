"""Lesson 11, part 1: read the public mail records of a domain, and say what they mean. Python only.

    py -X utf8 records.py python.org            two DNS questions: SPF, then DMARC
    py -X utf8 records.py --all                 the domains of the lesson
    py -X utf8 records.py --all --offline       the same from our dated copy, without internet
    py -X utf8 records.py --zone FILE NAME      read the records from your own zone file
    py -X utf8 records.py --dns 1.1.1.1 NAME    ask another name server

The records are public: every mail server in the world reads them before it accepts a mail.
The program says what a record asks for. It gives no marks to anybody.
"""
import argparse
import json
import re
import socket
import struct
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
COPY = HERE / "data" / "records-2026-12-25.json"
DOMAINS = ["python.org", "wikipedia.org", "github.com", "microsoft.com", "gmail.com", "example.com"]
TXT = 16


# ---------------------------------------------------------------- ask

def build_question(name, kind=TXT, number=0x1234):
    """The question of lesson 1. Only one number is new: type 16 (TXT) instead of type 1 (A)."""
    header = struct.pack(">HHHHHH", number, 0x0100, 1, 0, 0, 0)
    labels = b"".join(bytes([len(p)]) + p.encode() for p in name.split("."))
    return header + labels + b"\x00" + struct.pack(">HH", kind, 1)


def skip_name(data, pos):
    while data[pos] and data[pos] < 192:
        pos += data[pos] + 1
    return pos + (2 if data[pos] >= 192 else 1)


def read_texts(data, number=0x1234):
    """All TXT records of an answer. One record can hold several strings: they belong together, without a space."""
    got, flags, questions, answers = struct.unpack(">HHHH", data[:8])
    if got != number:
        raise ValueError("this answer belongs to another question")
    code = flags & 0x000F
    if code == 3:                                  # there is no such name, so there is no record
        return []
    if code:
        raise ValueError(f"the name server says no (code {code})")
    pos = 12
    for _ in range(questions):
        pos = skip_name(data, pos) + 4
    found = []
    for _ in range(answers):
        pos = skip_name(data, pos)
        kind, _, _, size = struct.unpack(">HHIH", data[pos:pos + 10])
        pos += 10
        if kind == TXT:
            text, p = b"", pos
            while p < pos + size:                  # length, letters, length, letters ...
                text += data[p + 1:p + 1 + data[p]]
                p += 1 + data[p]
            found.append(text.decode("utf-8", "replace"))
        pos += size
    return found


def receive(s, size):
    data = b""
    while len(data) < size:
        piece = s.recv(size - len(data))
        if not piece:
            raise ValueError("the name server closed the line too early")
        data += piece
    return data


def ask(name, server):
    """Return (texts, way). UDP first. If the answer was cut, the same question again over TCP."""
    question = build_question(name)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(5)
        s.sendto(question, (server, 53))
        answer, _ = s.recvfrom(4096)
    if not struct.unpack(">H", answer[2:4])[0] & 0x0200:          # the bit TC: "too long, I cut it"
        return read_texts(answer), f"UDP, {len(answer)} bytes"
    with socket.create_connection((server, 53), timeout=5) as s:
        s.sendall(struct.pack(">H", len(question)) + question)    # over TCP the length comes first
        answer = receive(s, struct.unpack(">H", receive(s, 2))[0])
    return read_texts(answer), f"cut on UDP, so TCP, {len(answer)} bytes"


def my_name_server():
    out = subprocess.run(["ipconfig", "/all"], capture_output=True, text=True, errors="replace").stdout
    found = re.search(r"DNS Servers[ .]*:\s*(\d+\.\d+\.\d+\.\d+)", out)
    return found.group(1) if found else "1.1.1.1"


def read_zone(path):
    """Our small zone file: NAME TXT "text", one record per line, # starts a comment line. Several "strings" are one record."""
    zone = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = re.fullmatch(r'\s*(\S+?)\.?\s+(?:IN\s+)?TXT((?:\s+"[^"]*")+)\s*', line, re.I)
        if not m:
            raise ValueError(f"I can't read this line: {line.strip()}")
        zone.setdefault(m.group(1).lower(), []).append("".join(re.findall(r'"([^"]*)"', m.group(2))))
    return zone


# ---------------------------------------------------------------- judge

LAST = {"-": "everybody else fails", "~": "everybody else is suspicious (soft fail)", "?": "no opinion about everybody else",
        "+": "EVERYBODY may send: the list protects nothing"}
WISH = {"none": "only watch and report", "quarantine": "put failures aside, for example into spam", "reject": "refuse failures"}


def read_spf(texts):
    """Return what the SPF record says, as a dict, or a problem."""
    mine = [t for t in texts if t.lower().split(" ")[0] == "v=spf1"]
    if not mine:
        return {"problem": "no SPF record: nobody wrote down who may send"}
    if len(mine) > 1:
        return {"problem": f"{len(mine)} SPF records: the standard allows one, receivers report an error"}
    parts = mine[0].split()[1:]
    names = [re.sub(r"^[+?~-]", "", p.lower()) for p in parts]
    end = next((p for p in parts if re.fullmatch(r"[+?~-]?all", p.lower())), None)
    onward = next((n.split("=", 1)[1] for n in names if n.startswith("redirect=")), None)
    lookups = sum(bool(re.match(r"(include:|a$|a[:/]|mx$|mx[:/]|ptr|exists:)", n)) for n in names) + bool(onward and not end)     # with "all", redirect= is ignored
    return {"record": mine[0], "senders": [n for n in names if n != "all" and not n.startswith(("redirect=", "exp="))],
            "all": (end[0] if end[0] in "+?~-" else "+") if end else None, "redirect": onward if not end else None, "lookups": lookups}


def read_dmarc(texts):
    mine = [t for t in texts if re.match(r"[vV]\s*=\s*DMARC1\s*(;|$)", t)]          # RFC 9989: capital letters in DMARC1, and first in the list
    if not mine:
        return {"problem": "no DMARC record: no wish, and no reports"}
    if len(mine) > 1:
        return {"problem": f"{len(mine)} DMARC records: receivers then ignore all of them"}
    tags = {}
    for part in mine[0].split(";"):
        if "=" in part:
            key, value = part.split("=", 1)
            tags[key.strip().lower()] = value.strip()
    warning = None
    reports = bool(re.search(r"(^|,)\s*[a-z][a-z0-9+.-]*:[^\s,]", tags.get("rua", ""), re.I))      # an address needs "mailto:"
    if "rua" in tags and not reports:
        warning = "the report address does not start with mailto:, so nobody sends a report"
    wrong = [t for t in ("p", "sp", "np") if tags.get(t, "" if t == "p" else "none").lower() not in WISH]
    if wrong:
        warning = f"the wish {wrong[0]}={tags[wrong[0]]} is not a word that the standard knows" if wrong[0] in tags else "there is no wish, p= is missing"
        if not reports:                            # RFC 9989, 4.10.1: with a report address it counts as p=none, without one as no record
            return {"problem": warning}
        warning += ", so it counts as p=none"
        tags.update(p="none", sp="none")
    return {"record": mine[0], "p": tags["p"].lower(), "sp": tags.get("sp", tags["p"]).lower(), "reports": reports, "warning": warning,
            "test": tags.get("t", "n").lower() == "y",                                  # t=y: please act one step softer than the wish
            "aspf": tags.get("aspf", "r").lower(), "adkim": tags.get("adkim", "r").lower()}


def explain(name, spf_texts, dmarc_texts, long=True):
    spf, dmarc = read_spf(spf_texts), read_dmarc(dmarc_texts)
    if not long:
        a = spf.get("problem", "").split(":")[0] or (f"{len(spf['senders'])} entries, " + (f"{spf['all']}all" if spf["all"] else f"see {spf['redirect']}"))
        b = dmarc.get("problem", "").split(":")[0] or f"p={dmarc['p']}, reports: {'yes' if dmarc['reports'] else 'no'}"
        print(f"  {name:<20} {a:<30} {b}")
        return
    print(f"\n  {name}")
    if "problem" in spf:
        print(f"    SPF    {spf['problem']}")
    else:
        print(f"    SPF    {spf['record']}")
        print(f"           {len(spf['senders'])} entries say who may send")
        if spf["all"]:
            print(f"           {spf['all']}all: {LAST[spf['all']]}")
        elif spf["redirect"]:
            print(f"           the real list stands at {spf['redirect']}: ask there")
        else:
            print("           no 'all' at the end: no opinion about everybody else")
        print(f"           {spf['lookups']} of these parts cost another DNS question (limit 10, and the includes inside count too)")
    if "problem" in dmarc:
        print(f"    DMARC  {dmarc['problem']}")
    else:
        print(f"    DMARC  {re.sub(r'mailto:[^,; ]+', 'mailto:...', dmarc['record'])}")
        if dmarc["warning"]:
            print(f"           CAREFUL: {dmarc['warning']}")
        print(f"           p={dmarc['p']}: {WISH[dmarc['p']]}" + ("  (t=y: only a test, act one step softer)" if dmarc["test"] else ""))
        print(f"           reports wanted: {'yes' if dmarc['reports'] else 'no'}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name", nargs="*")
    p.add_argument("--all", action="store_true")
    p.add_argument("--offline", action="store_true")
    p.add_argument("--zone")
    p.add_argument("--dns")
    p.add_argument("--save", help=argparse.SUPPRESS)              # how we made the dated copy
    a = p.parse_args()
    names = DOMAINS if a.all else a.name or ["python.org"]
    try:
        source = json.loads(COPY.read_text(encoding="utf-8"))["records"] if a.offline else read_zone(a.zone) if a.zone else None
        server = None if source is not None else a.dns or my_name_server()
        saved = {}
        for name in names:
            both = []
            for question in (name, f"_dmarc.{name}"):
                if source is not None:
                    if a.offline and question not in source:
                        raise ValueError(f"{name} is not in our copy, only: {', '.join(DOMAINS)}")
                    texts = source.get(question, [])
                else:
                    texts, way = ask(question, server)
                    if not a.all:
                        print(f"  TXT of {question}: {len(texts)} records ({way})")
                both.append(texts)
                saved[question] = [re.sub(r"mailto:[^,; ]+", "mailto:...", t) for t in texts if t.lower().startswith(("v=spf1", "v=dmarc1"))]
            explain(name, *both, long=not a.all)
        if a.save:
            Path(a.save).write_text(json.dumps({"asked": "2026-12-25", "note": "public DNS answers, only the SPF and DMARC records, report addresses cut out",
                                                "records": saved}, indent=1), encoding="utf-8")
    except (OSError, ValueError) as problem:
        raise SystemExit(f"\n  stopped: {type(problem).__name__}: {problem}\n  Without internet: add --all --offline")
