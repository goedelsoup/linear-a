"""Are the Linear A words that are counted as 1 the ones that match people at Knossos?

Some Linear A lists set 1 beside every word, and such words are easily taken for single people. Davis and Valerio
(2020) set words of these lists beside names in Linear B. Their paper could not be opened here; only what a search
said of it is known. knossos-words.py found that listed words which recur at Knossos are mostly people there. If
that is because lists name people, words counted as 1 should match people at Knossos more often than words that have
only other amounts, which can also be places or groups.
The rules, fixed before the words counted as 1 were numbered or matched as a group:
  words      the entries of knossos-words.py: whole, of three signs or more, before a number on a tablet
  ones       the entries that have the number 1, with no fraction after it, at least once. `rest` is all the others
  matches    with the kinds and the spelling of knossos-words.py: once whole, and once with the last vowel left free
  main       the share of ones that match a person less the share of the rest that do, and the chance of so many
             among the ones if the matches were dealt out over all entries (Fisher's exact test). There are two tests,
             whole and with the vowel free, so each passes at p < 0.025
  each       the ones and the rest by themselves, against chance as in knossos-words.py: their signs dealt out again
  power      how often each main test would pass if the matches beyond chance all fell among the ones, or three in
             four of them, and the matches by chance fell anywhere
Two checks are fixed with the rules:
  runs       only entries that stand in a list of the kind meant, three or more neighbouring items with 1 each, are
             ones; the other entries counted as 1 are left out. An item may be a single sign
  fullest_out  the entries that stand only on the tablet with the most ones are left out
What was known before: the lines of the eleven words that match people had been read, and five of them have 1. How many
other entries have 1 was not known, and neither were the amounts of most words that match with the vowel free.
Run with `yidam run one-lists`. The seeds are fixed, so the same sources give the same figures.
"""
import collections
import functools
import importlib
import json
import math
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from anatolian import known, value
from printed_words import on_tablet, signs

FRACTION = r"[¹²³⁴⁵⁶⁷⁸⁹]"


def amounts():
    """word -> {"on": tablets, "one": tablets where it has 1, "run": tablets where it has 1 in a run of three}."""
    found = collections.defaultdict(lambda: {"on": set(), "one": set(), "run": set()})
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if not on_tablet(record):
            continue
        line, tablet = record["words"], re.sub("[a-z]$", "", record["name"])
        items = []  # one for each number: the word before it, or None, and whether it is a plain 1
        for i, token in enumerate(line):
            if not re.match(r"\d", token) and not (re.match(FRACTION, token) and not (i and re.match(r"\d", line[i - 1]))):
                continue
            plain = token == "1" and not (i + 1 < len(line) and re.match(FRACTION, line[i + 1]))
            before = line[i - 1] if i else ""
            items.append((signs(before) if re.match(r"[A-Z*]", before) else None, plain))
        for j, (w, plain) in enumerate(items):
            if not w:
                continue
            found[w]["on"].add(tablet)
            if plain:
                found[w]["one"].add(tablet)
                a = b = j
                while a > 0 and items[a - 1][0] and items[a - 1][1]:
                    a -= 1
                while b + 1 < len(items) and items[b + 1][0] and items[b + 1][1]:
                    b += 1
                if b - a >= 2:
                    found[w]["run"].add(tablet)
    return found


@functools.lru_cache(maxsize=None)
def fisher(a, n, b, m):
    """The chance of `a` or more of the a + b hits among the first n of n + m words."""
    return sum(math.comb(n, k) * math.comb(m, a + b - k) for k in range(a, min(n, a + b) + 1)) / math.comb(n + m, a + b)


def split(ones, rest, kind_of):
    """The main test on two groups of words."""
    hit = lambda ws, k: sorted(w for w in ws if kind_of(w) == k)
    a, b = hit(ones, "people"), hit(rest, "people")
    p = fisher(len(a), len(ones), len(b), len(rest))
    return {"ones": len(ones), "ones_people": len(a), "rest": len(rest), "rest_people": len(b),
            "in_100_ones": round(100 * len(a) / len(ones), 1), "in_100_rest": round(100 * len(b) / len(rest), 1), "p": round(p, 4), "passes": p < 0.025,
            "ones_places": len(hit(ones, "places")), "rest_places": len(hit(rest, "places")),
            "people_among_ones": ", ".join("-".join(w) for w in a), "people_among_rest": ", ".join("-".join(w) for w in b)}


def power(ones, rest, people, by_chance, rnd, runs=4000):
    real = max(0, people - round(by_chance))
    report = {"matches_with_people": people, "beyond_chance": real}
    for label, share in (("all_among_ones", 1.0), ("three_in_four_among_ones", 0.75)):
        passed = 0
        for _ in range(runs):
            a = sum(rnd.random() < share for _ in range(real)) + sum(rnd.random() < ones / (ones + rest) for _ in range(people - real))
            passed += fisher(a, ones, people - a, rest) < 0.025
        report[label] = round(passed / runs, 3)
    return report


def main():
    kw = importlib.import_module("knossos-words")
    knossos = {tuple(s.upper() for s in w): k for w, k in kw.kinds_of(wl.linear_b(), kw.positions()).items()}
    tablets = importlib.import_module("name-slot").tablet_words()
    fit = lambda w: len(w) > 2 and w != ("PO", "TO", "KU", "RO") and all(known(value(s)) for s in w)
    entries = sorted(w for w, x in tablets.items() if x["entry"] and fit(w))
    found = amounts()
    loose = lambda w: tuple(value(s) for s in w)
    spellings = {"whole": loose, "last_vowel_free": lambda w: (*loose(w)[:-1], loose(w)[-1][:-1])}
    ones, rest = [w for w in entries if found[w]["one"]], [w for w in entries if not found[w]["one"]]
    runs = [w for w in ones if found[w]["run"]]
    count = collections.Counter(t for w in ones for t in found[w]["one"])
    fullest = min(count, key=lambda t: (-count[t], t))
    out = lambda ws: [w for w in ws if found[w]["on"] != {fullest}]
    report = {"entries": len(entries), "without_an_amount_found": sum(not found[w]["on"] for w in entries), "ones": len(ones), "ones_in_runs": len(runs),
              "tablets_with_most_ones": ", ".join(f"{t} {n}" for t, n in sorted(count.items(), key=lambda x: (-x[1], x[0]))[:6])}
    for i, (label, spell) in enumerate(spellings.items()):
        by = {}
        for w, k in knossos.items():
            if spell(w) not in by or kw.KINDS.index(k) < kw.KINDS.index(by[spell(w)]):
                by[spell(w)] = k
        kind_of = lambda w: by.get(spell(w))
        each = {name: kw.sort_matches(ws, knossos, spell, random.Random(10 * i + j))["matches"] for j, (name, ws) in enumerate((("ones", ones), ("rest", rest)))}
        main_test = split(ones, rest, kind_of)
        report[label] = {"main": main_test,
                         "each": {name: {k: m[k] for k in ("all", "people")} for name, m in each.items()},
                         "power": power(len(ones), len(rest), main_test["ones_people"] + main_test["rest_people"], sum(m["people"]["chance_mean"] for m in each.values()), random.Random(50 + i)),
                         "runs": split(runs, rest, kind_of),
                         "fullest_out": {"tablet": fullest, **split(out(ones), out(rest), kind_of)}}
    wl.write(".yidam/computed/one-lists.yml", ["Written by .yidam/capabilities/one-lists.py, which states the rules. Do not edit."], report)


if __name__ == "__main__":
    main()
