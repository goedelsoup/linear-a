"""Do the words that vary in the libation formula recur on the tablets, as names should?

The slot is the stretch between the opening word on the root I-*301 and the next fixed word of the
formula. Davis takes the word directly after the opening word as the name of the one who dedicates.
The rules, fixed before any match was looked at:
  - a slot word has three or more signs and none lost; a doubtful sign is allowed;
  - a tablet word is on a tablet or bar, and Younger prints it whole at least once;
  - a list entry is a tablet word that stands directly before a number;
  - an exact match has the same signs; a near match has one sign changed, added or dropped, and at
    least three signs the same.
Chance is measured with made-up words of the same lengths, whose first, middle and last signs are
drawn as often as Linear A words have them there. What names would give is measured with the
tablets: how often a word on one site's tablets is also on another site's.
Run with `yidam run name-slot`. The seed is fixed, so the same sources give the same figures.
"""
import collections
import glob
import json
import random
import re
import sys

sys.dont_write_bytecode = True  # a calculator may write only what it declares
import word_lists as wl
from formula_words import FORMS, words

SIGN = r"(?:[A-Z]{1,3}\d?|\*\d+)"
TABLETS = {"Tablet", "Lames (short thin tablet)", "3-sided bar", "4-sided bar"}
SAME = {"*56": "PA3", "*79": "ZU", "*29": "PU2", "*314": "PU3"}  # older and newer names for one sign


def signs(word):
    return tuple(SAME.get(s, s) for s in word.translate(wl.SUBSCRIPTS).split("-"))


def printed_whole():
    """Every word Younger prints at least once with no break, doubtful signs allowed."""
    cells, prose = wl._younger_texts()
    whole = set()
    for text in cells + prose:
        for token in re.split(r"[\s,;•()]+", re.sub(r"\{/?u\}", "", text)):
            if re.fullmatch(rf"{SIGN}(?:-{SIGN})+[.:=]?", token):
                whole.add(signs(token.rstrip(".:=")))
    return whole


def tablet_words():
    """word -> {"sites", "entry"} for whole words on tablets and bars."""
    whole, found = printed_whole(), {}
    for record in json.loads(wl.source("pyaegean-linear-a-inscriptions")):
        if record["support"] not in TABLETS:
            continue
        line = record["words"]
        for i, token in enumerate(line):
            w = signs(token)
            if len(w) < 2 or w not in whole:
                continue
            f = found.setdefault(w, {"sites": set(), "entry": False, "on": set()})
            f["sites"].add(record["site"])
            f["on"].add(record["name"])
            f["entry"] |= bool(i + 1 < len(line) and re.match(r"[\d¹²³⁴⁵⁶⁷⁸⁹]", line[i + 1]))
    return found


def slot_words():
    """The words of the slot as [(text, place after the opening word, word, doubtful)], and the fixed words."""
    slot, fixed = [], set()
    for path in sorted(glob.glob(".yidam/corpus/inscription/*.yml")):
        with open(path, encoding="utf-8") as f:
            node = f.read()
        label = re.search(r"^label: (.*)$", node, re.M)[1]
        content = re.search(r'^  content: "(.*)"$', node, re.M)
        if not content or not re.search(r" Z[abcf] ", label) or label == "ZA Zb 3":
            continue
        line, place = words(re.sub(r"\.? \[verified\]$", "", content[1])), None
        for w, lost, doubtful, _ in line:
            form = next((k for k, p in FORMS.items() if re.fullmatch(p, w)), None)
            if form and not lost:
                fixed.add(signs(w))
            if form == "I-*301 word" or (lost and "*301" in w):
                place = 0
            elif form or w.startswith(("JA-SA-SA", "U-NA-", "I-PI")):
                place = None  # the slot ends at the next fixed word, whole or not
            elif place is not None and "-" in w:
                place += 1
                if not lost and len(signs(w)) > 2:
                    slot.append((label, place, signs(w), doubtful))
    return slot, fixed


def near(w):
    """Every word one sign away from w that keeps at least three of its signs, as patterns."""
    n = len(w)
    out = {("add", w[:i], w[i:]) for i in range(n + 1)} if n > 2 else set()
    if n > 3:
        out |= {("change", w[:i], w[i + 1:]) for i in range(n)}
    return out


class Index:
    """Finds exact and near matches of a word in a set of words."""

    def __init__(self, stock):
        self.stock = set(stock)
        self.gaps = collections.defaultdict(set)
        for w in self.stock:
            for i in range(len(w)):
                self.gaps[w[:i], w[i + 1:]].add(w)

    def exact(self, w):
        return [w] if w in self.stock else []

    def near(self, w):
        hits = set(self.exact(w))
        for _, head, tail in near(w):
            hits |= self.gaps.get((head, tail), set())  # one sign changed here, or added in the tablet word
        if len(w) > 3:
            hits |= {w[:i] + w[i + 1:] for i in range(len(w))} & self.stock  # one sign dropped
        return sorted(hits)


def made_up(lengths, stock, rnd):
    """Words of these lengths from the signs Linear A words begin with, hold inside and end with."""
    first, last = [w[0] for w in stock], [w[-1] for w in stock]
    inner = [s for w in stock for s in w[1:-1]]
    return [(rnd.choice(first), *(rnd.choice(inner) for _ in range(n - 2)), rnd.choice(last)) for n in lengths]


def between_sites(tablets, lengths, stock):
    """How many of so many names would be matched, going by tablet words of the same lengths."""
    index = {}
    rates = {"exact": collections.defaultdict(list), "near": collections.defaultdict(list)}
    for w in stock:
        for site in tablets[w]["sites"] - {"Haghia Triada"}:  # the other sites, like the libation texts, look to it
            if site not in index:
                index[site] = Index(x for x in stock if tablets[x]["sites"] - {site})
            rates["exact"][min(len(w), 5)].append(bool(index[site].exact(w)))
            rates["near"][min(len(w), 5)].append(bool(index[site].near(w)))
    out = {"words_tried": {f"{n}{'_or_more' if n == 5 else ''}_signs": len(rates["exact"][n]) for n in (3, 4, 5)}}
    for kind, by_length in rates.items():
        share = {n: sum(v) / len(v) for n, v in by_length.items()}
        miss = 1.0
        for n in lengths:
            miss *= 1 - share[min(n, 5)]
        out[kind] = {
            **{f"share_with_{n}{'_or_more' if n == 5 else ''}_signs": round(share[n], 3) for n in (3, 4, 5)},
            "expected_matches": round(sum(share[min(n, 5)] for n in lengths), 2),
            "chance_of_no_match_at_all": round(miss, 3),
        }
    return out


def test(group, tablets, trials=10000):
    group = sorted(set(group))
    lengths = [len(w) for w in group]
    long_words = [w for w in tablets if len(w) > 2]
    out = {"words": len(group)}
    for name, stock in (("tablet_words", long_words), ("list_entries", [w for w in long_words if tablets[w]["entry"]])):
        index, rnd = Index(stock), random.Random(7)
        shuffles = [made_up(lengths, long_words, rnd) for _ in range(trials)]
        out[name] = {"stock": len(stock)}
        for kind in ("exact", "near"):
            find = getattr(index, kind)
            out[name][kind] = wl.summary(sum(bool(find(w)) for w in group), [sum(bool(find(w)) for w in s) for s in shuffles])
        out[name]["if_they_were_names"] = between_sites(tablets, lengths, stock)
    return out


def shown(w):
    return "-".join(w)


tablets = tablet_words()
slot, fixed = slot_words()
index = Index(w for w in tablets if len(w) > 2)


def lines(group):
    out = []
    for where, w in group:
        hits = [f"{shown(h)} ({', '.join(sorted(tablets[h]['on']))}{'; entry' if tablets[h]['entry'] else ''})" for h in index.near(w)]
        out.append(f"{where}: {shown(w)} — " + ("; ".join(hits) or "no match"))
    return out


wl.write(".yidam/computed/name-slot.yml", [
    "The words that vary in the libation formula against the tablets. Written by `yidam run name-slot`.",
    "The rules are in .yidam/capabilities/name-slot.py.",
], {
    "first_word_after_the_opening": lines((t, w) for t, place, w, _ in slot if place == 1),
    "later_words_of_the_slot": lines((t, w) for t, place, w, _ in slot if place > 1),
    "fixed_words_of_the_formula": lines(("formula", w) for w in sorted(fixed)),
    "tests": {
        "first_word": test([w for _, place, w, _ in slot if place == 1], tablets),
        "whole_slot": test([w for _, _, w, _ in slot], tablets),
        "fixed_words": test(fixed, tablets),
    },
})
