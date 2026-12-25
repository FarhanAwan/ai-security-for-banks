#!/usr/bin/env python3
"""Gets two public lists and notes where they came from, when, and how big they were.

    py -X utf8 fetch.py              download both lists into data/ (about 4 MB, not in git)
    py -X utf8 fetch.py --extract    no download: write the small extract for our own inventory from data/ into extract/ (in git)

KEV:  CISA's Known Exploited Vulnerabilities catalogue, weaknesses that were really used in attacks.
EPSS: FIRST's daily forecast for every published CVE: how likely is it that somebody uses it in the next 30 days?
Standard library only. One request per list, like a browser. A list that looks wrong is refused, and the old copy stays.
"""
import csv
import datetime
import gzip
import hashlib
import io
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DATA, EXTRACT = os.path.join(HERE, "data"), os.path.join(HERE, "extract")
KEV_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
EPSS_URL = "https://epss.empiricalsecurity.com/epss_scores-current.csv.gz"
LIMIT = 50_000_000                       # bytes. Nobody may fill our disk by accident


def get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (course lab, one download)"})
    with urllib.request.urlopen(request, timeout=60) as answer:
        body = answer.read(LIMIT + 1)
    if len(body) > LIMIT:
        raise ValueError(f"more than {LIMIT} bytes, refused")
    return body


def read_kev(body):
    """-> (information, {cve: row}). Refuses a file that isn't the catalogue."""
    doc = json.loads(body)
    rows = {v["cveID"]: v for v in doc["vulnerabilities"]}
    if len(rows) != doc["count"] or len(rows) < 1000:
        raise ValueError(f"the catalogue says {doc['count']} entries, we read {len(rows)}")
    return {"version": doc["catalogVersion"], "released": doc["dateReleased"], "entries": len(rows)}, rows


def read_epss(body):
    """-> (information, {cve: (epss, percentile)}). The first line is a comment with the version of the model."""
    text = gzip.decompress(body).decode("utf-8")
    first, rest = text.split("\n", 1)
    if not first.startswith("#model_version:"):
        raise ValueError("the first line doesn't name a model version: " + first[:80])
    info = dict(part.split(":", 1) for part in first[1:].strip().split(","))
    rows = {r["cve"]: (float(r["epss"]), float(r["percentile"])) for r in csv.DictReader(io.StringIO(rest))}
    if len(rows) < 200_000 or not all(0 <= e <= 1 for e, _ in rows.values()):
        raise ValueError(f"{len(rows)} rows, or a score outside 0 to 1")
    return {"version": info["model_version"], "released": info["score_date"], "entries": len(rows)}, rows


LISTS = {"kev": (KEV_URL, "kev.json", read_kev), "epss": (EPSS_URL, "epss.csv.gz", read_epss)}


def download():
    os.makedirs(DATA, exist_ok=True)
    notes = {}
    for name, (url, file, read) in LISTS.items():
        body = get(url)
        info, _ = read(body)             # check first, then save
        with open(os.path.join(DATA, file), "wb") as f:
            f.write(body)
        notes[name] = {"address": url, "fetched": datetime.date.today().isoformat(), "bytes": len(body),
                       "sha256": hashlib.sha256(body).hexdigest(), **info}
        print(f"{name:<5} {len(body):>10,} bytes  {info['entries']:>7,} entries  version {info['version']}, released {info['released']}")
    with open(os.path.join(DATA, "sources.json"), "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2)


def load(name):
    _, file, read = LISTS[name]
    with open(os.path.join(DATA, file), "rb") as f:
        return read(f.read())[1]


def extract():
    """Only the CVE numbers of our own inventory, so that the lab also works without the internet."""
    with open(os.path.join(HERE, "cvss.csv"), encoding="utf-8") as f:
        wanted = sorted({r["cve"] for r in csv.DictReader(f)})
    kev, epss = load("kev"), load("epss")
    os.makedirs(EXTRACT, exist_ok=True)
    with open(os.path.join(EXTRACT, "kev.csv"), "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["cve", "date_added", "ransomware", "title"])
        for c in wanted:
            if c in kev:
                out.writerow([c, kev[c]["dateAdded"], kev[c]["knownRansomwareCampaignUse"], kev[c]["vulnerabilityName"]])
    with open(os.path.join(EXTRACT, "epss.csv"), "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["cve", "epss", "percentile"])
        for c in wanted:
            if c in epss:
                out.writerow([c, *epss[c]])
    with open(os.path.join(DATA, "sources.json"), encoding="utf-8") as f:
        notes = json.load(f)
    with open(os.path.join(EXTRACT, "sources.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(notes, f, indent=2)
        f.write("\n")
    print(f"extract: {len(wanted)} CVE numbers, {sum(c in kev for c in wanted)} of them in KEV, {sum(c in epss for c in wanted)} with a forecast")


if __name__ == "__main__":
    if "--extract" in sys.argv:
        extract()
    else:
        download()
