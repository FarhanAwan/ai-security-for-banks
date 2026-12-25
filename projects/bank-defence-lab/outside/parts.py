"""Lesson 11, part 5: what is my own project built from? A small parts list (SBOM). It only reads.

    py -X utf8 parts.py                       your rag-bank-docs project: every package, version, licence, and who wants it
    py -X utf8 parts.py --who mpmath          why is this package here?
    py -X utf8 parts.py --check click         are its files still the ones that were installed?
    py -X utf8 parts.py --sbom sbom.json      write the list in the CycloneDX format
    py -X utf8 parts.py --file OTHER.txt      another requirements file

It reads what is installed on this computer. Nothing is downloaded, nothing is sent.
"""
import argparse
import base64
import hashlib
import json
import re
from collections import Counter, deque
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement

HERE = Path(__file__).resolve().parent
MINE = HERE.parents[1] / "rag-bank-docs" / "requirements.txt"


def plain(name):
    """Package names are the same with - _ and . and in any case."""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_requirements(path):
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#")[0].split(" --hash")[0].strip()
        if line and not line.startswith("-"):
            out.append(Requirement(line))
    return out


def licence(info):
    text = info.get("License-Expression") or info.get("License") or ""
    if text and len(text) < 60 and "\n" not in text and not text.lower().startswith("copyright"):
        return text
    marks = [c.split(" :: ")[-1] for c in info.get_all("Classifier") or [] if c.startswith("License ::")]
    return ", ".join(marks) or "not said: ask a person"


def collect(requirements):
    """Walk from my own lines to everything that they pull in."""
    found, missing, todo = {}, {}, deque((r, "you") for r in requirements)
    while todo:
        req, wanted_by = todo.popleft()
        if req.marker and not any(req.marker.evaluate({"extra": e}) for e in (req.extras or {""}) | {""}):
            continue
        name = plain(req.name)
        try:
            dist = metadata.distribution(req.name)
        except metadata.PackageNotFoundError:
            missing.setdefault(name, set()).add(wanted_by)
            continue
        new = name not in found
        part = found.setdefault(name, {"name": dist.metadata["Name"], "version": dist.version, "licence": licence(dist.metadata), "by": set(), "needs": set(), "fits": True})
        part["by"].add(wanted_by)
        part["fits"] &= req.specifier.contains(dist.version, prereleases=True)
        if wanted_by != "you":
            found[wanted_by]["needs"].add(name)
        if new or req.extras:
            for text in dist.requires or []:
                child = Requirement(text)
                if child.marker is None or any(child.marker.evaluate({"extra": e}) for e in (req.extras or set()) | {""}):
                    child.marker = None                       # already decided here
                    todo.append((child, name))
    return found, missing


def way_to(found, name):
    """The shortest way from me to this package."""
    todo, seen = deque([[name]]), {name}
    while todo:
        way = todo.popleft()
        for by in sorted(found[way[0]]["by"]):
            if by == "you":
                return ["you"] + way
            if by not in seen:
                seen.add(by)
                todo.append([by] + way)


def check_files(name):
    """pip wrote a hash for every file when it installed the package. Calculate them again and compare."""
    good, bad, without = 0, [], 0
    for f in metadata.distribution(name).files or []:
        if not f.hash:
            without += 1                                      # the list itself, and files that Python makes later
            continue
        path = Path(f.locate())
        real = base64.urlsafe_b64encode(hashlib.new(f.hash.mode, path.read_bytes()).digest()).decode().rstrip("=") if path.exists() else "gone"
        if real == f.hash.value:
            good += 1
        else:
            bad.append(str(f))
    return good, bad, without


def sbom(found):
    ref = {n: f"pkg:pypi/{n}@{p['version']}" for n, p in found.items()}
    return {"bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
            "metadata": {"component": {"type": "application", "bom-ref": "my-project", "name": "my-project"}},
            "components": [{"type": "library", "bom-ref": ref[n], "name": p["name"], "version": p["version"], "purl": ref[n],
                            "licenses": [{"license": {"name": p["licence"]}}]} for n, p in sorted(found.items())],
            "dependencies": [{"ref": "my-project", "dependsOn": sorted(ref[n] for n, p in found.items() if "you" in p["by"])}] +
                            [{"ref": ref[n], "dependsOn": sorted(ref[x] for x in p["needs"])} for n, p in sorted(found.items())]}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--file", default=MINE)
    p.add_argument("--who")
    p.add_argument("--check")
    p.add_argument("--sbom")
    a = p.parse_args()
    if a.check:
        good, bad, without = check_files(a.check)
        print(f"  {a.check}: {good} files are unchanged, {len(bad)} changed, {without} have no hash")
        print("".join(f"    CHANGED {b}\n" for b in bad), end="")
        raise SystemExit(1 if bad else 0)
    mine = read_requirements(a.file)
    found, missing = collect(mine)
    if a.who:
        if plain(a.who) not in found:
            raise SystemExit(f"  {a.who} is not in this project")
        part = found[plain(a.who)]
        print(f"  {part['name']} {part['version']}: " + " -> ".join(way_to(found, plain(a.who))))
        raise SystemExit
    if a.sbom:
        Path(a.sbom).write_text(json.dumps(sbom(found), indent=1), encoding="utf-8")
        print(f"  {len(found)} parts written to {a.sbom}")
        raise SystemExit
    for n, x in sorted(found.items(), key=lambda kv: ("you" not in kv[1]["by"], kv[0])):
        by = sorted(x["by"])
        print(f"  {x['name']:<26}{x['version']:<14}{x['licence'][:34]:<36}{'you wrote it down' if 'you' in by else 'for ' + ', '.join(by[:2]) + (f' and {len(by) - 2} more' if len(by) > 2 else '')}{'' if x['fits'] else '   (version does not fit!)'}")
    print(f"\n  You wrote {len(mine)} lines. Your project is built from {len(found)} packages.")
    if missing:
        print(f"  Not installed here: {', '.join(sorted(missing))}")
    exact = sum(any(s.operator == "==" for s in r.specifier) for r in mine)
    print(f"  Lines with an exact version: {exact} of {len(mine)}")
    print("  Licences: " + ", ".join(f"{k} ({v})" for k, v in Counter(x["licence"] for x in found.values()).most_common(4)) + ", ...")
