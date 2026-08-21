#!/usr/bin/env python3
"""
Pre-application probe for the AI Builders Fellowship (Internet Archive Canada x BC + AI).
Collection: archive.org/details/governmentpublications

Run:  python3 probe_undated.py            (both halves, a few minutes)
      python3 probe_undated.py undated    (just the undated half)
      python3 probe_undated.py dated      (just the dated-baseline half)
Needs only the Python standard library and network access. Takes a minute or two.

What it measures:
  1. Collection size and the number of items with no `date` field (live API count).
  2. Of 30 randomly sampled undated items, how many carry a plausible publication year
     in the first ~6,000 characters of OCR once the Internet Archive digitization
     boilerplate ("Digitized by the Internet Archive in 20xx") is stripped.
  3. Of ~35 randomly sampled *dated* items (ground truth), how often a naive
     "most frequent year on the first pages" rule matches the catalogued year
     exactly and within one year. This is the baseline the real pipeline has to beat.

Samples are random (seeded), and the live API can reorder results, so your numbers
may differ by an item or two from any earlier run. Use the numbers this prints.
"""
import json, re, random, urllib.request
from collections import Counter

API = "https://archive.org/advancedsearch.php"
Q_ALL = "collection%3Agovernmentpublications"
Q_UND = Q_ALL + "+AND+NOT+date%3A%5B*+TO+*%5D"
Q_DAT = Q_ALL + "+AND+date%3A%5B*+TO+*%5D"
YEAR = re.compile(r"\b(1[89]\d{2}|20[012]\d)\b")
BOILER = re.compile(r"Digitized by the Internet Archive\s+in\s+20\d\d", re.I)

def get(url, timeout=40, byte_range=None):
    req = urllib.request.Request(url)
    if byte_range:
        req.add_header("Range", f"bytes=0-{byte_range}")
    return urllib.request.urlopen(req, timeout=timeout).read()

def count(q):
    d = json.loads(get(f"{API}?q={q}&fl%5B%5D=identifier&rows=0&output=json"))
    return d["response"]["numFound"]

def pool(q, fields, sorts):
    seen, out = set(), []
    for s in sorts:
        fl = "".join(f"&fl%5B%5D={f}" for f in fields)
        d = json.loads(get(f"{API}?q={q}{fl}&rows=200&output=json&sort%5B%5D={s}"))
        for x in d["response"]["docs"]:
            if x["identifier"] not in seen:
                seen.add(x["identifier"]); out.append(x)
    return out

def first_pages(ident, n=6000):
    try:
        t = get(f"https://archive.org/download/{ident}/{ident}_djvu.txt", byte_range=n).decode("utf-8", "ignore")[:n]
    except Exception:
        return None
    return BOILER.sub("", t)

def main():
    import sys
    stage = sys.argv[1] if len(sys.argv) > 1 else "all"   # all | undated | dated
    hits = tested = 0
    random.seed(7)
    if stage in ("all", "undated"):
        total, undated = count(Q_ALL), count(Q_UND)
        print(f"[1] collection items: {total:,}; items with no date field: {undated:,} ({100*undated/total:.1f}%)")

        und = pool(Q_UND, ["identifier", "title"],
                   ["publicdate+asc", "publicdate+desc", "titleSorter+asc", "titleSorter+desc"])
        sample = random.sample(und, 30)
        for x in sample:
            t = first_pages(x["identifier"])
            if t is None: continue
            tested += 1
            if any(int(y) <= 2022 for y in YEAR.findall(t)): hits += 1
        print(f"[2] undated sample tested: {tested}; carry a plausible year in first pages (boilerplate stripped): {hits}")
    if stage == "undated":
        return

    random.seed(11)
    dat = pool(Q_DAT, ["identifier", "date"],
               ["publicdate+asc", "publicdate+desc", "titleSorter+asc", "date+asc", "date+desc"])
    sample = random.sample([x for x in dat if x.get("date")], 40)
    n = exact = within1 = 0
    for x in sample:
        m = re.search(r"(1[89]\d{2}|20\d{2})", str(x["date"]))
        if not m: continue
        cat = int(m.group(1))
        t = first_pages(x["identifier"])
        if t is None: continue
        yrs = [int(y) for y in YEAR.findall(t) if int(y) <= 2022]
        if not yrs: n += 1; continue
        c = Counter(yrs); top = max(c.items(), key=lambda kv: (kv[1], kv[0]))[0]
        n += 1; exact += (top == cat); within1 += (abs(top - cat) <= 1)
    print(f"[3] dated sample tested: {n}; naive most-frequent-year == catalogued year: {exact}; within +/-1 year: {within1}")
    print("\nPaste-ready:")
    if stage == "all":
        print(f"  {hits} of {tested} undated items carried a plausible year in their first pages;")
    print(f"  a naive extractor matched the catalogued year on {exact} of {n} dated items ({within1} within one year).")

if __name__ == "__main__":
    main()
