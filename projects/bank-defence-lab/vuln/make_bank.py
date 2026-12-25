#!/usr/bin/env python3
"""Writes the invented side of the lab: which machines Sitara Bank has (assets.csv) and what a scanner found on them (findings.csv).

    py -X utf8 make_bank.py

The CVE numbers, products and scores are real (cvss.csv). The machines, their owners and which hole sits on which machine are invented.
Two lines are bad on purpose, as in every real bank: srv-old-17 is in the scan but in nobody's list, and nobody wrote down who can reach
report-02.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))
LINUX = ["CVE-2022-25235", "CVE-2022-40674", "CVE-2021-33574", "CVE-2022-23218", "CVE-2022-37434", "CVE-2021-3177",
         "CVE-2022-32221", "CVE-2023-38545", "CVE-2023-38408", "CVE-2018-15473", "CVE-2021-3156"]
# role, name pattern, how many, owner, reach, loss, holes
ROLES = [
    ("vpn", "vpn-{:02}", 1, "Rehan", "internet", "high", ["CVE-2018-13379", "CVE-2019-6693"]),
    ("netbank", "netbank-{:02}", 2, "web team", "internet", "high", ["CVE-2021-44790", "CVE-2022-31813", "CVE-2022-22720", "CVE-2019-0211", "CVE-2020-11023", "CVE-2020-11022"]),
    ("mail", "mail-{:02}", 1, "IT operations", "internet", "high", ["CVE-2021-26855", "CVE-2021-34473", "CVE-2020-0688"]),
    ("campaign", "campaign-{:02}", 1, "marketing", "internet", "low", ["CVE-2017-5638"]),
    ("payments", "pay-{:02}", 1, "payments team", "inside", "high", ["CVE-2021-44228", "CVE-2021-45105", "CVE-2021-44832"]),
    ("core-db", "core-db-{:02}", 2, "database team", "inside", "high", ["CVE-2019-1068"]),
    ("directory", "dc-{:02}", 2, "IT operations", "inside", "high", ["CVE-2020-1472", "CVE-2022-26925", "CVE-2021-42278"]),
    ("backup", "backup-{:02}", 1, "IT operations", "inside", "high", ["CVE-2022-26500", "CVE-2022-26501"]),
    ("vcenter", "vcenter-{:02}", 1, "IT operations", "inside", "high", ["CVE-2021-21972"]),
    ("files", "files-{:02}", 1, "IT operations", "inside", "medium", ["CVE-2017-7494", "CVE-2021-44142"]),
    ("reports", "report-{:02}", 1, "database team", "", "medium", ["CVE-2020-0618"]),
    ("training", "training-{:02}", 3, "HR", "none", "low", ["CVE-2017-0144", "CVE-2019-0708"]),
    ("branch", "branch-{:03}", 60, "Junaid", "inside", "medium", ["CVE-2021-34527", "CVE-2022-24521", "CVE-2019-1388"]),
    ("linux", "linux-{:02}", 20, "IT operations", "inside", "medium", LINUX),
    ("atm", "atm-{:03}", 15, "Junaid", "inside", "high", ["CVE-2017-0144", "CVE-2019-0708"]),
    ("camera", "cam-{:02}", 30, "Rehan", "inside", "low", ["CVE-2021-36260"]),
]
NUMBER = {"report-{:02}": 2}                                   # this one is called report-02


def rows():
    assets, findings = [], [("srv-old-17", "CVE-2021-41773"), ("srv-old-17", "CVE-2021-40438")]
    for role, pattern, count, owner, reach, loss, holes in ROLES:
        first = NUMBER.get(pattern, 1)
        for i in range(first, first + count):
            name = pattern.format(i)
            assets.append((name, role, owner, reach, loss))
            findings += [(name, cve) for cve in holes]
    return assets, findings


def write(file, header, lines):
    with open(os.path.join(HERE, file), "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(header)
        out.writerows(lines)


if __name__ == "__main__":
    assets, findings = rows()
    write("assets.csv", ["asset", "role", "owner", "reach", "loss"], assets)
    write("findings.csv", ["asset", "cve"], findings)
    print(f"{len(assets)} machines in the list, {len(findings)} findings, {len({c for _, c in findings})} different CVE numbers")
