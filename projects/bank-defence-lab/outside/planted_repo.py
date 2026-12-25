"""Lesson 11, part 3: make a small git repository in which somebody "deleted" a key. Everything in it is invented.

    py -X utf8 planted_repo.py            make it new (in your temp folder, never in this project)
    py -X utf8 planted_repo.py --clean    do what people do next: throw the old history away

The dates and names are fixed, so your commits have the same numbers as ours.
"""
import argparse
import os
import shutil
import stat
import subprocess
import tempfile
import zlib
from pathlib import Path

PLACE = Path(tempfile.gettempdir()) / "sitara-planted"
MARK = "made by the lab, may be deleted"

LETTERS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def check_part(body):
    """The last six letters are calculated from the others, so a tool can tell a real key from an example."""
    n, out = zlib.crc32(body.encode()), ""
    for _ in range(6):
        n, r = divmod(n, 62)
        out = LETTERS[r] + out
    return out


def make_key(body):
    return f"kcl_{body}{check_part(body)}"


# The cloud company "Kahkashan Cloud" is invented. So are its keys: they open nothing outside this folder.
NIGHT_KEY = make_key("7Qm2xVb9TzR4wLc8HsKe3NyPd6Ua")
TEST_KEY = make_key("Zt5fGk1JrWq8MvXo2BnYc7ShEa4L")

README = "# Nightly statement export\n\nWrites the statements of the day into the cloud store.\n"
EXPORT = '''import config


def upload(name, data):
    print("PUT", config.STORE + name, len(data), "bytes")
'''
CONFIG_OPEN = f'''STORE = "https://store.kahkashan-cloud.example/statements/"
CLOUD_KEY = "{NIGHT_KEY}"
'''
CONFIG_SAFE = '''import os

STORE = "https://store.kahkashan-cloud.example/statements/"
CLOUD_KEY = os.environ["CLOUD_KEY"]
'''
TESTS = '''# An example key from the manual, and a password that a person made up.
EXAMPLE_KEY = "kcl_EXAMPLEEXAMPLEEXAMPLEEXAMPLE000000"
DB_PASSWORD = "Karachi12345"
BUILD = "9f2c4b7e1a6d8035c4f7b2e9d1a8063f5b7c2e4d"


def test_name():
    assert "statements" in "statements/2026-12-01.csv"
'''


def git(*args, when=None):
    """Run git only in our folder, without your own settings."""
    env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_CEILING_DIRECTORIES=str(PLACE.parent))
    for k in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        env.pop(k, None)
    if when:
        env.update(GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when, GIT_AUTHOR_NAME="Bilal", GIT_COMMITTER_NAME="Bilal",
                   GIT_AUTHOR_EMAIL="bilal@sitarabank.example", GIT_COMMITTER_EMAIL="bilal@sitarabank.example")
    r = subprocess.run(["git", "-C", str(PLACE), "-c", "core.autocrlf=false", *args], env=env, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"  git {args[0]} says: {r.stderr.strip()}")
    return r.stdout


def write(name, text):
    path = PLACE / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def commit(message, when):
    git("add", "-A")
    git("commit", "-q", "-m", message, when=when + "+0500")


def ours():
    return (PLACE / ".git" / "lab-mark").exists() and (PLACE / ".git" / "lab-mark").read_text() == MARK


def make():
    if PLACE.exists():
        if not ours():
            raise SystemExit(f"  {PLACE} exists and is not from this lab. I don't touch it.")

        def unlock(do, path, _):                    # git makes its files read-only, and Windows then refuses to delete them
            os.chmod(path, stat.S_IWRITE)
            do(path)
        shutil.rmtree(PLACE, onexc=unlock) if os.sys.version_info >= (3, 12) else shutil.rmtree(PLACE, onerror=unlock)
    PLACE.mkdir()
    git("init", "-q", "-b", "main")
    (PLACE / ".git" / "lab-mark").write_text(MARK)
    write("README.md", README); write("export.py", EXPORT); write("config.py", 'STORE = "local/"\n')
    commit("First version of the nightly export", "2026-10-05T10:12:00")
    write("config.py", CONFIG_OPEN)
    commit("Connect to the cloud store", "2026-10-06T18:47:00")
    git("checkout", "-q", "-b", "bilal-test")
    write(".env", f"CLOUD_KEY={TEST_KEY}\n")
    commit("my own test, do not merge", "2026-10-07T09:05:00")
    git("checkout", "-q", "main")
    write("config.py", CONFIG_SAFE)
    commit("Remove the key from the code", "2026-10-09T11:30:00")
    write("tests/test_export.py", TESTS)
    commit("Add a first test", "2026-10-12T15:20:00")


def clean():
    if not ours():
        raise SystemExit("  First make the repository: py -X utf8 planted_repo.py")
    git("checkout", "-q", "--orphan", "fresh")      # a new history with only the files of today
    commit("Nightly export", "2026-10-13T09:00:00")
    for branch in ("main", "bilal-test"):
        git("branch", "-q", "-D", branch)
    git("branch", "-m", "main")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--clean", action="store_true")
    a = p.parse_args()
    clean() if a.clean else make()
    print(f"  {PLACE}\n")
    print("\n".join("  " + line for line in git("log", "--all", "--graph", "--format=%h %ad %s", "--date=short").splitlines()))
