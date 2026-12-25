"""Lesson 11, part 3: look for keys in everything that a git repository still remembers. It only reads.

    py -X utf8 find_keys.py                  the planted repository: files of today, then the whole history
    py -X utf8 find_keys.py --every-object   also what no branch shows any more
    py -X utf8 find_keys.py --repo FOLDER    your own repository

A found key is never printed in full: a report is read by many people.
It knows only the three patterns below. "0 keys" in your own repository does not mean that it is clean.
"""
import argparse
import math
import re
import subprocess
from collections import Counter

from planted_repo import PLACE, check_part

RULES = [
    ("Kahkashan Cloud key", re.compile(r"\bkcl_([0-9A-Za-z]{28})([0-9A-Za-z]{6})\b")),
    ("private key file", re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----")),
    ("password or key in a line", re.compile(r"(?i)(?:password|passwd|pwd|secret|token|api_?key|cloud_?key)[\"']?\s*[=:]\s*[\"']?([^\s\"',;]{12,})")),
]


def randomness(text):
    """Bits per letter: 'aaaa' has 0, a password from a generator has 4 and more. (Shannon's entropy.)"""
    return -sum(n / len(text) * math.log2(n / len(text)) for n in Counter(text).values())


def judge(rule, match):
    """Why do we believe that this is real? Return (really?, reason)."""
    if rule.startswith("Kahkashan"):
        ok = check_part(match.group(1)) == match.group(2)
        return ok, "its check letters are right" if ok else "check letters are wrong: an example"
    if rule.startswith("private"):
        return True, "the first line of a private key"
    bits = randomness(match.group(1))
    if re.match(r"(os\.|\$|%|<|\{)", match.group(1)):
        return False, "only the name of a variable"
    return bits >= 3.5, f"{bits:.1f} bits per letter"


def search(text):
    """Yield (line number, rule, hidden key, really?, reason)."""
    for number, line in enumerate(text.splitlines(), 1):
        taken = []
        for rule, pattern in RULES:
            for m in pattern.finditer(line):
                if any(a < m.end() and m.start() < b for a, b in taken):
                    continue                                        # one key, one finding
                taken.append(m.span())
                key = m.group(0) if rule.startswith(("Kah", "priv")) else m.group(1)
                yield number, rule, key[:8] + "..." + key[-2:], *judge(rule, m)


def git(repo, *args, stdin=None):
    r = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True)
    if r.returncode:
        raise SystemExit(f"  git says: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout


def texts(repo, ids):
    """Read many objects with one git process."""
    data, pos = git(repo, "cat-file", "--batch", stdin="\n".join(ids).encode() + b"\n") if ids else b"", 0
    while pos < len(data):
        end = data.index(b"\n", pos)
        number, kind, size = data[pos:end].decode().split()
        body = data[end + 1:end + 1 + int(size)]
        pos = end + 2 + int(size)
        if kind == "blob":
            yield number, readable(body)


def readable(body):
    """PowerShell 5.1 writes UTF-16 when you use >, so a key can hide behind zero bytes. In other binary files take the parts that are text."""
    if body[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return body.decode("utf-16", "replace")
    if b"\0" in body:
        return "\n".join(m.decode() for m in re.findall(rb"[ -~]{12,}", body))
    return body.decode("utf-8", "replace")


def messages(repo):
    """A key can also stand in the message of a commit or of a tag. Yield (where, text)."""
    for part in git(repo, "log", "--all", "--format=%h%x00%B%x01").decode("utf-8", "replace").split("\x01"):
        if "\0" in part:
            yield "message of commit " + part.split("\0")[0].strip(), part.split("\0", 1)[1]
    for part in git(repo, "for-each-ref", "refs/tags", "--format=%(refname:short)%00%(contents)%01").decode("utf-8", "replace").split("\x01"):
        if "\0" in part:
            yield "message of tag " + part.split("\0")[0].strip(), part.split("\0", 1)[1]


def today(repo):
    lines = git(repo, "ls-tree", "-r", "HEAD").decode("utf-8", "replace").splitlines()
    return {line.split()[2]: line.split("\t")[1] for line in lines if line.split()[1] == "blob"}


def history(repo):
    """Every version of every file that any branch or tag can still reach, with its name."""
    lines = git(repo, "rev-list", "--objects", "--all").decode("utf-8", "replace").splitlines()
    named = dict(line.split(" ", 1) for line in lines if " " in line)
    kinds = git(repo, "cat-file", "--batch-check", stdin="\n".join(named).encode() + b"\n").decode().splitlines()
    return {k.split()[0]: named[k.split()[0]] for k in kinds if k.split()[1] == "blob"}      # folders are objects too: leave them out


def everything(repo):
    lines = git(repo, "cat-file", "--batch-all-objects", "--batch-check").decode().splitlines()
    known = history(repo)
    return {l.split()[0]: known.get(l.split()[0], "(no branch shows it)") for l in lines if l.split()[1] == "blob"}


def report(title, repo, files, extra=()):
    print(f"\n  {title}: {len(files)} versions of files")
    real = 0
    for number, text in texts(repo, list(files)):
        for line, rule, key, ok, reason in search(text):
            real += ok
            print(f"    {'KEY ' if ok else 'no  '} {files[number]}:{line}  {key}  {rule}, {reason}")
            if ok:
                where = git(repo, "log", "--all", "-m", "--format=%h %ad %an: %s", "--date=short", f"--find-object={number}").decode("utf-8", "replace").strip().splitlines()
                print("".join(f"           {w}\n" for w in reversed(list(dict.fromkeys(where)))), end="")
    for place, text in extra:
        for line, rule, key, ok, reason in search(text):
            real += ok
            print(f"    {'KEY ' if ok else 'no  '} {place}:{line}  {key}  {rule}, {reason}")
    print(f"    -> {real} keys")
    return real


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--repo", default=PLACE)
    p.add_argument("--every-object", action="store_true")
    a = p.parse_args()
    found = report("Files of today", a.repo, today(a.repo))
    found += report("Whole history, all branches", a.repo, history(a.repo), messages(a.repo))
    if a.every_object:
        found += report("Every object in the .git folder", a.repo, everything(a.repo))
    raise SystemExit(1 if found else 0)                             # not zero = stop the build
