#!/usr/bin/env python3
"""Builds schema vuln in AIL_DEV_BANKDEF and fills it. It can run again at any time: everything is built new, in one transaction.

    py -X utf8 load.py               the complete public lists from data/ (fetch.py first)
    py -X utf8 load.py --extract     without the internet: only our own CVE numbers, from extract/
"""
import csv
import json
import os
import sys
import time
from decimal import Decimal

import db
import fetch


def rows(file):
    with open(os.path.join(db.HERE, file), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def fill(cur, table, lines):
    lines = list(lines)
    cur.fast_executemany = True
    cur.executemany(f"INSERT INTO vuln.{table} VALUES ({', '.join('?' * len(lines[0]))})", lines)
    print(f"  {table:<8} {len(lines):>7,} rows")


def fill_epss(cur, lines, size=50_000):
    """434,000 rows as single inserts did not end within two minutes. As a few JSON texts, SQL Server unpacks them itself."""
    for i in range(0, len(lines), size):
        cur.fast_executemany = False
        cur.execute("""INSERT INTO vuln.epss (cve, epss, percentile)
                       SELECT cve, epss, percentile FROM OPENJSON(CAST(? AS nvarchar(max)))
                       WITH (cve varchar(20) '$[0]', epss decimal(6, 5) '$[1]', percentile decimal(6, 5) '$[2]')""", json.dumps(lines[i:i + size]))
        print(f"\r  epss     {min(i + size, len(lines)):>7,} rows", end="", flush=True)
    print()


def main(small):
    if not small and not os.path.exists(os.path.join(fetch.DATA, "sources.json")):
        sys.exit("data/ is empty. Run fetch.py, or use: load.py --extract")
    if small:
        kev = [(r["cve"], r["date_added"], r["ransomware"], r["title"]) for r in rows("extract/kev.csv")]
        epss = [(r["cve"], r["epss"], r["percentile"]) for r in rows("extract/epss.csv")]
    else:
        kev = [(c, v["dateAdded"], v["knownRansomwareCampaignUse"], v["vulnerabilityName"]) for c, v in fetch.load("kev").items()]
        epss = [(c, f"{e:.5f}", f"{p:.5f}") for c, (e, p) in fetch.load("epss").items()]
    with open(os.path.join(fetch.EXTRACT if small else fetch.DATA, "sources.json"), encoding="utf-8") as f:
        notes = json.load(f)
    start = time.time()
    con = db.connect()                                   # no autocommit: if one step fails, the old tables stay
    cur = con.cursor()
    db.run_file(cur, "schema.sql")
    fill(cur, "asset", [(r["asset"], r["role"], r["owner"], r["reach"] or None, r["loss"] or None) for r in rows("assets.csv")])
    cur.fast_executemany = True
    lines = [(r["asset"], r["cve"]) for r in rows("findings.csv")]
    cur.executemany("INSERT INTO vuln.finding (asset, cve) VALUES (?, ?)", lines)
    print(f"  finding  {len(lines):>7,} rows")
    fill(cur, "cvss", [(r["cve"], r["product"], Decimal(r["cvss"]), r["vector"], r["scored_by"]) for r in rows("cvss.csv")])
    fill(cur, "kev", kev)
    fill_epss(cur, epss)
    fill(cur, "source", [(n, s["version"], s["released"], s["fetched"], s["bytes"], 0 if small else 1) for n, s in notes.items()])
    con.commit()
    print(f"loaded in {time.time() - start:.1f} seconds, {'only the extract' if small else 'the complete lists'}")


if __name__ == "__main__":
    main("--extract" in sys.argv)
