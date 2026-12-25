"""Takes out one protection at a time and looks whether the tests notice. The files on disk are not touched: it works in a copy.

    py -X utf8 break_it.py          about half a minute
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# what we take out, file, old text, new text, the tests to run
BREAKS = [
    ("the seed", "stories.py", 'random.Random(f"sitara-{seed}")', "random.Random()", "TheGame"),
    ("the end of the clock", "game.py", "left = None if fast else limit - (clock() - begin)", "left = 10 ** 6", "TheClock"),
    ("old answers are forgotten", "game.py", "while not self.q.empty():", "while False:", "TheClock"),
    ("the amount of the line", "stories.py", 'harm["stolen"] = k ', 'harm["stolen"] = 500 ', "TheGame"),
    ("a half line is thrown away", "game.py", "half = keys.ask(10)", "half = \"\"", "TheClock"),
    ("a late half line without Enter", "game.py", "elif not self.stale:", "elif True:", "TheClock"),
    ("answers from a file stay", "game.py", "if keys and keys.person:\n            keys.forget()", "if keys:\n            keys.forget()", "TheClock"),
    ("a yes for the server of the netbank", "game.py", 'yes = yes or (p["name"], key) in self.info.get("needs_yes", ())', "pass", "TheGame"),
    ("thinking costs minutes", "game.py", 'works = p["minute"] + think + wait', 'works = p["minute"] + 1 + wait', "TheGame"),
    ("waiting for a yes", "game.py", "YES_FAST if self._active", "YES_SLOW if self._active", "TheGame"),
    ("the innocent victims of holding", "stories.py", 'needs=("hold",), honest=57)', 'needs=("hold",))', "TheGame"),
    ("the price of a false alarm to the regulator", "stories.py", '("regulator", "first"): {"words": 1}, ', "", "TheNights"),
    ("the hash of the file", "evidence.py", 'elif file_hash(path) != r["sha256"]:', "elif False:", "TheEvidence"),
    ("the hash of the line", "evidence.py", 'if r.get("hash") != row_hash(r):', "if False:", "TheEvidence"),
    ("the link to the line before", "evidence.py", 'if r.get("before") != before:', "if False:", "TheEvidence"),
    ("only the holder hands over", "evidence.py", "if who.casefold() != holder.casefold():", "if False:", "TheEvidence"),
    ("the text of a register line", "evidence.py", "return row if text in (json.dumps(row, ensure_ascii=False), json.dumps(row)) else", "return row if True else", "TheEvidence"),
    ("the kept hash", "evidence.py", "elif not now.startswith(h.lower()):", "elif False:", "TheEvidence"),
    ("the time zone", "message.py", "    if not m[3]:", "    if False:", "TheMessage"),
    ("the guess words", "message.py", "(GUESS, ", '("^$x", ', "TheMessage"),
    ("the time of the source line", "message.py", "if at != real.replace(second=0):", "if False:", "TheMessage"),
    ("a time inside the sentence", "message.py", 'if name in ("KNOWN", "NOT KNOWN", "DONE") and re.search', 'if False and re.search', "TheMessage"),
    ("full-width letters", "message.py", 'text = unicodedata.normalize("NFKC", text)', "pass", "TheMessage"),
    ("two people for a message", "message.py", "if who and who == ok:", "if False:", "TheMessage"),
    ("the deputy", "phones.py", "if len(set(names)) < 2:", "if False:", "ThePhones"),
]


def main():
    missed = 0
    for what, name, old, new, tests in BREAKS:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
            work = shutil.copytree(HERE, os.path.join(d, "incident"), ignore=shutil.ignore_patterns("nights", "store", "__pycache__", "my_*"))
            path = os.path.join(work, name)
            with open(path, encoding="utf-8") as f:
                text = f.read()
            if text.count(old) != 1:
                raise SystemExit(f"{name}: the place for \"{what}\" was not found once. Has the file changed?")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(text.replace(old, new))
            try:
                r = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "unittest", f"test_incident.{tests}"], cwd=work, capture_output=True, text=True, encoding="utf-8", timeout=60)
                red = re.findall(r"^(?:FAIL|ERROR): (\w+)", r.stderr, re.M)
            except subprocess.TimeoutExpired:
                red = ["the tests hang"]
        missed += not red
        print(f"{'seen  ' if red else 'MISSED'}  without {what:<45} {', '.join(dict.fromkeys(red))[:90]}", flush=True)
    print(f"{len(BREAKS) - missed} of {len(BREAKS)} seen")
    raise SystemExit(1 if missed else 0)


if __name__ == "__main__":
    main()
