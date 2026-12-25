"""Shared by report.py and retest.py: read the findings strictly, and find secrets in any text."""
import math
import os
import re
import unicodedata

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))


class Refused(Exception):
    """The file is not in a shape that we can judge."""


class Strict(yaml.SafeLoader):
    """Ordinary YAML keeps the last of two equal names and says nothing. A second "owner" must not silently replace the first."""


def _mapping(loader, node, deep=False):
    seen = set()
    for k, _ in node.value:
        if k.value in seen:
            raise Refused(f'line {k.start_mark.line + 1}: "{k.value}" stands there twice')
        seen.add(k.value)
    return yaml.SafeLoader.construct_mapping(loader, node, deep)


Strict.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, lambda l, n: _mapping(l, n, True))


def read_yaml(path):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return yaml.load(f, Strict)
    except FileNotFoundError:
        raise Refused(f"there is no file {os.path.basename(path)}") from None
    except yaml.YAMLError as e:
        raise Refused(f"{os.path.basename(path)} is not readable: {str(e).splitlines()[0]} {getattr(e, 'problem_mark', '') or ''}".strip()) from None


def texts(x):
    """Every text in the file, also the names of the fields: a secret can hide anywhere."""
    if isinstance(x, dict):
        for k, v in x.items():
            yield str(k)
            yield from texts(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from texts(v)
    elif x is not None:
        yield str(x)


# ---------------------------------------------------------------- secrets and customer data
PATTERNS = [
    ("a cloud key or token", r"\bkc[lt]_[0-9A-Za-z_.\-]{12,}|\bAKIA[0-9A-Z]{16}|\bgh[pousr]_\w{20,}|-----BEGIN [A-Z ]*PRIVATE KEY"),
    ("a password", r"(?i)pass(?:word|wd|wort)?\w*\s*[=:]\s*(?!\[removed\])[^\s,;]+|(?:password|passwd|pwd)\s+(?:is|was)\s+(?=\S*\d)\S+"
                   r"|\b(?:password|passwd|pwd)\b[^.\n]{0,25}?\b(?![0-9a-f]{7,12}\b)(?=\w*\d)(?=\w*[a-z])\w{6,}"),
    ("a PIN or a one-time code", r"(?i)\b(?:pin|otp|cvv|one-time code)\b\s*(?:[:=]|is|was)?\s*\d{3,8}\b"),
    ("a long code, like a hash or a key", r"\b[0-9a-fA-F]{32,}\b"),
    ("a national identity number (CNIC)", r"(?<!\d)\d{5}[-. /]?\d{7}[-. /]?\d(?!\d)"),
    ("an IBAN", r"(?i)\bPK\d\d ?[A-Z]{4}(?: ?\d){16}"),
    ("a phone number", r"(?<!\d)(?:\+92|0092|0)[-. ]?\(?3\d\d\)?[-. ]?\d{3}[-. ]?\d{4}(?!\d)"),
    ("a full account number", r"(?<![\d.])\d{10,}(?!\d)|(?i:\b(?:a/c|acct|account)(?: ?(?:no\.?|number))?[\s:#]+\d{6,})"),
    ("a full customer number", r"(?i)\b(?:customers?|cust)(?:[-_ ]?(?:id|no\.?|number))?[\s:=#]+(?:\d+)\b(?!\s*(?:of|customers|people))"),
    ("a customer's balance", r"(?<!\d)(?:\d{1,3}(?:,\d{2,3})+|\d{4,})\.\d\d(?!\d)|(?i:\bbalance)\W+(?:\w+\W+){0,3}?(?:(?:PKR|Rs\.?)\s*\d|\d{1,3}(?:,\d{2,3})+)"),
    ("an e-mail address", r"\b[\w.+-]+@(?![\w-]+\.example\b)[\w-]+\.[A-Za-z]{2,}|\w\s*[\[(]\s*at\s*[\])]\s*\w"),
]


def luhn(digits):
    total = 0
    for i, d in enumerate(reversed(digits)):
        n = int(d) * (2 if i % 2 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def bits(word):
    return -sum(word.count(c) / len(word) * math.log2(word.count(c) / len(word)) for c in set(word))


def secrets_in(text):
    """What must not stand in a report. Returns a list of kinds, never the secret itself."""
    text = "".join(c for c in unicodedata.normalize("NFKC", str(text)) if unicodedata.category(c) != "Cf")      # no invisible signs inside a key
    found = [kind for kind, pattern in PATTERNS if re.search(pattern, text)]
    spaced = re.findall(r"\bkc[lt][\s_.\-]*((?:[0-9A-Za-z][\s_.\-]*){30})", text)                                # "kcl 7Qm2 xVb9 ...": cut by spaces or by a line break
    if "a cloud key or token" not in found and (re.search(PATTERNS[0][1], re.sub(r"\s+", "", text)) or any(len(re.findall(r"\d", s)) > 3 for s in spaced)):
        found.append("a cloud key or token")
    without_dates = re.sub(r"\d{4}-\d\d-\d\d([ T]\d\d:\d\d(:\d\d)?)?", " ", text)
    if any(luhn(re.sub(r"\D", "", m)) for m in re.findall(r"(?<!\d)(?:\d[ -]?){12,18}\d(?!\d)|(?<!\d)\d{4}(?:\.\d{4}){3}(?!\d)", without_dates)):
        found.append("a card number")
    if any(re.search(r"\d", w) and re.search(r"[a-z]", w) and re.search(r"[A-Z]", w) and bits(w) >= 3.5 for w in re.findall(r"[0-9A-Za-z+/]{20,}", text)):
        found.append("a random text that looks like a key")
    return found
