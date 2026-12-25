"""Chain of custody: which file, taken when, by whom, why, and was anything changed since?

    py -X utf8 evidence.py take nights/night-11.jsonl --who "Asma" --why "log of the night, before anybody works on it"
    py -X utf8 evidence.py give E-001 --who "Asma" --to "Saba" --why "for the lawyer"
    py -X utf8 evidence.py check                          is each copy still the one that we took? is the register whole?
    py -X utf8 evidence.py check --kept 2:9f3a...         the same, and compare with a hash that somebody wrote down elsewhere

Copies go to store/, the register is store/register.jsonl. Each line of the register holds the hash of the line before (lesson 17).
What it can't prove: that the file was true when we took it, that "Asma" was Asma, or that the clock of this computer was right.
"""
import argparse
import hashlib
import json
import os
import stat
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.join(HERE, "store")
FIRST = "0" * 64


def row_hash(row):
    """Over the whole line except its own hash. JSON keeps the borders between the fields clear."""
    body = {k: v for k, v in row.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1 << 20):
            h.update(block)
    return h.hexdigest()


class Register:
    def __init__(self, store=STORE):
        self.store, self.path = store, os.path.join(store, "register.jsonl")

    def rows(self):
        if not os.path.exists(self.path):
            return []
        rows = []
        with open(self.path, encoding="utf-8-sig") as f:            # an editor may have put a mark at the start
            for x in f:
                if x.strip():
                    rows.append(self._row(x.strip()))
        return rows

    @staticmethod
    def _row(text):
        """One line as a dict. A line that we did not write like this has no hash that fits: check() names it."""
        try:
            row = json.loads(text)
        except ValueError:
            row = None
        if not isinstance(row, dict):
            return {"nr": None, "unreadable": True}
        # the same field twice: a person reads the first one, the program the last one. So the text itself must be ours, not only its meaning
        return row if text in (json.dumps(row, ensure_ascii=False), json.dumps(row)) else dict(row, hash="the text of this line was changed")

    def _locked(self, work):
        """One writer at a time: two people at the same moment must not both write number 3."""
        os.makedirs(self.store, exist_ok=True)
        lock = os.path.join(self.store, "lock")
        for _ in range(100):
            try:
                os.close(os.open(lock, os.O_CREAT | os.O_EXCL))
                break
            except (FileExistsError, PermissionError):
                time.sleep(0.05)
        else:
            raise SystemExit(f"Somebody else is writing. If you are sure that nobody is, delete {lock}")
        try:
            return work()
        finally:
            os.unlink(lock)

    def _add(self, **what):
        rows = self.rows()
        if rows and self.check() or not rows and self._strangers({}):
            raise SystemExit("The register is damaged. Nothing is added until somebody has looked at it: py -X utf8 evidence.py check")
        row = {"nr": len(rows) + 1, "at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **what, "before": rows[-1]["hash"] if rows else FIRST}
        row["hash"] = row_hash(row)
        with open(self.path, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    @staticmethod
    def _need(**fields):
        for name, value in fields.items():
            if not any(c.isalnum() for c in value or ""):              # a space, a dash or an invisible character is no name
                raise SystemExit(f"--{name} is missing. Without it the line proves little")

    def take(self, source, who, why):
        self._need(who=who, why=why)
        with open(source, "rb") as f:
            data = f.read()                      # read once: the hash and the copy come from the same bytes

        def work():
            item = f"E-{1 + sum(r['what'] == 'taken' for r in self.rows()):03d}"
            copy = f"{item}_{os.path.basename(source)}"
            target = os.path.join(self.store, copy)
            if os.path.exists(target):
                raise SystemExit(f"{copy} is in the store already, but not in the register. Look at that first")
            row = self._add(what="taken", item=item, file=copy, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), who=who.strip(), why=why.strip())
            with open(target, "xb") as f:
                f.write(data)
            os.chmod(target, stat.S_IREAD)       # against accidents. It stops nobody who wants to change it
            return row
        return self._locked(work)

    def give(self, item, who, to, why):
        self._need(who=who, to=to, why=why)
        who, to = who.strip(), to.strip()

        def work():
            holder = None
            for r in self.rows():
                if r.get("item") == item:
                    holder = r.get("to") or r.get("who")
            if holder is None:
                raise SystemExit(f"{item} is not in the register")
            if who.casefold() != holder.casefold():
                raise SystemExit(f"{item} is with {holder}, so {who} can't hand it over. The chain would have a hole")
            if to.casefold() == who.casefold():
                raise SystemExit("That is the same person. Nothing was handed over")
            return self._add(what="handed over", item=item, who=who, to=to, why=why.strip())
        return self._locked(work)

    def _strangers(self, files):
        return [x for x in sorted(os.listdir(self.store)) if x not in files and x not in ("register.jsonl", "lock")] if os.path.isdir(self.store) else []

    def check(self, kept=None):
        """A list of problems. Empty: nothing changed that we could see."""
        problems, before, files = [], FIRST, {}
        rows = self.rows()
        for n, r in enumerate(rows, 1):
            if r.get("unreadable"):
                problems.append(f"register: line {n} can't be read"); break
            if r.get("nr") != n:
                problems.append(f"register: line {n} is missing"); break
            if r.get("before") != before:
                problems.append(f"register: line {n} does not follow line {n - 1}"); break
            if r.get("hash") != row_hash(r):
                problems.append(f"register: line {n} was changed"); break
            before = r["hash"]
        for r in rows:
            if r.get("what") == "taken":
                files[str(r.get("file"))] = r
        for name, r in files.items():
            path = os.path.join(self.store, name)
            if not os.path.exists(path):
                problems.append(f"{r.get('item')}: the file is gone")
            elif file_hash(path) != r["sha256"]:
                problems.append(f"{r['item']}: the file is not the one we took ({os.path.getsize(path):,} bytes now, {r['bytes']:,} then)")
        problems += [f"{name} lies in the store, but nobody registered it" for name in self._strangers(files)]
        if not rows and kept is None:
            problems.append("there is no register here, or it is empty. That proves nothing")
        if kept is not None:
            nr, _, h = kept.partition(":")
            now = next((r.get("hash") for r in rows if str(r.get("nr")) == nr), None)
            if len(h) < 16:
                problems.append("the kept hash is too short to compare. Give at least 16 characters")
            elif now is None:
                problems.append(f"kept: line {nr} should be there, but the register has {len(rows)} lines")
            elif not now.startswith(h.lower()):
                problems.append(f"kept: line {nr} has another hash than the one that was written down: the register was written again")
        return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="do", required=True)
    t = sub.add_parser("take"); t.add_argument("file", nargs="+")
    g = sub.add_parser("give"); g.add_argument("item"); g.add_argument("--to", required=True)
    for p in (t, g):
        p.add_argument("--who", required=True); p.add_argument("--why", required=True)
    c = sub.add_parser("check"); c.add_argument("--kept")
    a = ap.parse_args()
    reg = Register()
    if a.do == "take":
        for f in a.file:
            if not os.path.isfile(f):
                raise SystemExit(f"There is no file {f}")
            r = reg.take(f, a.who, a.why)
            print(f"{r['item']}  {r['bytes']:,} bytes  sha256 {r['sha256'][:16]}...  taken {r['at_utc']} by {r['who']}")
    if a.do == "give":
        r = reg.give(a.item, a.who, a.to, a.why)
        print(f"{r['item']}  {r['who']} -> {r['to']}  {r['at_utc']}  ({r['why']})")
    if a.do == "check":
        bad = reg.check(a.kept)
        rows = reg.rows()
        print("\n".join(f"PROBLEM  {b}" for b in bad) if bad else f"lines in the register: {len(rows)}, files: {sum(r.get('what') == 'taken' for r in rows)}. Nothing changed that we can see")
        sys.exit(1 if bad else 0)
    last = reg.rows()[-1]
    print(f"write this down on paper, outside this computer:  {last['nr']}:{last['hash'][:16]}")


if __name__ == "__main__":
    main()
