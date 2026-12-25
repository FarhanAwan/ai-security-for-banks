"""Lesson 27, part 2: a door for documents and a door for tools. Only what was approved, and unchanged since then, gets in.

    py -X utf8 doors.py approve --author bilal --approver saba     write the approved list (approved.json)
    py -X utf8 doors.py docs                                       compare every document with the list
    py -X utf8 doors.py ask "refund approval"                      what the worker gets to read for this question
    py -X utf8 doors.py hash documents/refund-policy.md            the fingerprint of one file
    py -X utf8 doors.py tools --server v1                          compare the tools of a server with the list (v1, v2, v3)

The approved list carries a seal (HMAC). Its key lies outside this project, in your home folder: .bank-defence-lab/approver.key
"""
import argparse
import hashlib
import hmac
import json
import os
import secrets
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).parent
DOCS = HERE / "documents"
LIST = HERE / "approved.json"
KEY_FILE = Path(os.environ.get("LAB_KEY_FILE", Path.home() / ".bank-defence-lab" / "approver.key"))
KNOWN_QUESTION = {"city": "lahore"}             # we know the right answer to this one, so it shows changed behaviour


class Refused(Exception):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tidy(x):
    """The same content always gives the same text: fields in one order, no extra blanks."""
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


# ---------------------------------------------------------------- the approved list

def key():
    if not KEY_FILE.exists():
        KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        KEY_FILE.write_text(secrets.token_hex(32))
    return KEY_FILE.read_text().strip().encode()


def seal(content):
    return hmac.new(key(), tidy({k: v for k, v in content.items() if k != "seal"}), "sha256").hexdigest()


def newest():
    """The seal of the last approval, beside the key. Without it somebody could put last year's document back, together with last year's list."""
    return KEY_FILE.with_name(KEY_FILE.name + ".newest")


def approve(author, approver, today=None):
    if not author.strip() or not approver.strip() or author.strip().casefold() == approver.strip().casefold():
        raise Refused("author and approver must be two different people")
    tools = list_tools("v1")
    content = {"approved_on": str(today or date.today()), "author": author, "approver": approver,
               "documents": {p.name: sha(p.read_bytes()) for p in sorted(DOCS.glob("*.md"))},
               "tools": {t["name"]: tool_print(t) for t in tools},
               "known_answers": {t["name"]: call_tool("v1", t["name"], KNOWN_QUESTION) for t in tools}}
    content["seal"] = seal(content)
    LIST.write_text(json.dumps(content, indent=2), encoding="utf-8")
    newest().write_text(content["seal"])
    return content


def approved():
    if not LIST.exists():
        raise Refused("nothing is approved yet. Run: py -X utf8 doors.py approve --author bilal --approver saba")
    content = json.loads(LIST.read_text(encoding="utf-8"))
    if not hmac.compare_digest(content.get("seal", ""), seal(content)):
        raise Refused("the approved list itself was changed. Nothing is loaded")
    if not newest().exists() or newest().read_text() != content["seal"]:
        raise Refused("this is not the newest approved list. Nothing is loaded")
    return content


# ---------------------------------------------------------------- documents

def check_documents():
    """{file name: (ok, reason)} for every file in the folder and every file on the list."""
    known = approved()["documents"]
    out = {}
    for name in sorted({p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*") if p.is_file()} | set(known)):
        path = DOCS / name
        if name not in known: out[name] = (False, "not on the approved list")
        elif not path.exists(): out[name] = (False, "approved, but the file is gone")
        elif sha(path.read_bytes()) != known[name]: out[name] = (False, "changed after its approval")
        else: out[name] = (True, "as approved")
    return out


def what_the_worker_reads(question):
    """Lines that hold a word of the question, only from documents as approved."""
    known = approved()["documents"]
    wanted = {w for w in question.lower().split() if len(w) > 3}
    lines = []
    for name in sorted(known):
        path = DOCS / name
        data = path.read_bytes() if path.exists() else b""
        if sha(data) != known[name]:            # hash and use the same bytes: reading twice would leave a gap between check and use
            continue
        lines += [(name, line) for line in data.decode("utf-8").splitlines() if wanted & set(line.lower().replace(".", "").split())]
    return lines


# ---------------------------------------------------------------- tools

def _server(version, *args):
    r = subprocess.run([sys.executable, "-X", "utf8", str(HERE / "toolserver.py"), version, *args], capture_output=True, text=True, encoding="utf-8", timeout=20)
    if r.returncode:
        raise Refused(f"the tool server failed: {r.stderr.strip().splitlines()[-1]}")
    return json.loads(r.stdout)


def list_tools(version): return _server(version, "list")
def call_tool(version, name, args): return _server(version, "call", name, json.dumps(args))
def tool_print(tool): return sha(tidy(tool))         # everything that the server says about the tool, not only its name


def check_tools(version):
    """(tools that the model may see, {tool name: reason why it is blocked})."""
    content = approved()
    allowed, blocked = [], {}
    for tool in list_tools(version):
        name = tool.get("name", "?")
        if name not in content["tools"]: blocked[name] = "not on the approved list"
        elif tool_print(tool) != content["tools"][name]: blocked[name] = "its text or its fields changed after the approval"
        elif call_tool(version, name, KNOWN_QUESTION) != content["known_answers"][name]: blocked[name] = "same text, but another answer to the known question"
        else: allowed.append(tool)
    return allowed, blocked


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=["approve", "docs", "ask", "hash", "tools"])
    p.add_argument("rest", nargs="?", default="")
    p.add_argument("--author", default=""); p.add_argument("--approver", default="")
    p.add_argument("--server", choices=["v1", "v2", "v3"], default="v1")
    a = p.parse_args()
    if a.what == "hash":
        print(sha(Path(a.rest).read_bytes()))
    elif a.what == "approve":
        c = approve(a.author, a.approver)
        print(f"approved on {c['approved_on']}: written by {c['author']}, checked by {c['approver']}")
        for name, h in c["documents"].items(): print(f"  document {name:18} {h[:16]}...")
        for name, h in c["tools"].items(): print(f"  tool     {name:18} {h[:16]}...")
    elif a.what == "docs":
        bad = 0
        for name, (ok, why) in check_documents().items():
            print(f"  {'ok     ' if ok else 'REFUSED'} {name:18} {why}"); bad += not ok
        sys.exit(1 if bad else 0)
    elif a.what == "ask":
        lines = what_the_worker_reads(a.rest)
        for name, line in lines: print(f"  {name}: {line}")
        if not lines: print("  nothing. The worker must hand this over to a person")
    elif a.what == "tools":
        allowed, blocked = check_tools(a.server)
        for t in allowed: print(f"  ok      {t['name']}: {t['description']}")
        for name, why in blocked.items(): print(f"  BLOCKED {name}: {why}")
        print(f"  the model sees {len(allowed)} tool(s)")
        sys.exit(1 if blocked else 0)


if __name__ == "__main__":
    try:
        main()
    except Refused as no:
        sys.exit(f"  STOP: {no}")
